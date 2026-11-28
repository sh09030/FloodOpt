"""Run the Bates (2010) Test 1 analytical comparison in PyTorch float64."""

import argparse
import json
import math
from pathlib import Path

import torch

from one_dimensional_solver import advance_depth, face_discharge
from two_cell_verification import G, write_csv

# Published 50 m baseline. The domain and run controls below are FloodOpt choices.
DX = 50.0
ROUGHNESS = 0.03
WAVE_SPEED = 1.0
END_TIME = 3600.0
LENGTH = 5000.0
WIDTH = 1.0
CFL_TARGET = 0.7
START_DT = 1.0
FRONT_DEPTH = 1e-3  # diagnostic threshold only
ROUNDOFF_DEPTH = 1e-12


def analytical_depth(x, time):
    """Hunter et al. (2005) profile with an initially dry plane and x_front = ut."""
    k = (7 / 3) * ROUGHNESS**2 * WAVE_SPEED**2
    return (k * (WAVE_SPEED * time - x)).clamp_min(0).pow(3 / 7)


def limit_outflow(depth, proposed_flow, dt):
    """Scale outgoing faces together so a donor cannot spend more water than it holds."""
    outgoing = proposed_flow[1:].clamp_min(0) + (-proposed_flow[:-1]).clamp_min(0)
    available = depth * DX / dt
    safe_outgoing = torch.where(outgoing > 0, outgoing, 1.0)
    factor = torch.where(outgoing > 0, (available / safe_outgoing).clamp(max=1.0), 1.0)
    exterior = depth.new_ones(1)
    donor = torch.where(
        proposed_flow >= 0, torch.cat((exterior, factor)), torch.cat((factor, exterior))
    )
    return proposed_flow * donor


@torch.no_grad()
def simulate():
    count = round(LENGTH / DX)
    x = (torch.arange(count, dtype=torch.float64) + 0.5) * DX
    depth, flow = x.new_zeros(count), x.new_zeros(count + 1)
    zero = x.new_zeros(1)
    spacing = x.new_full((count,), DX)
    spacing[0] = DX / 2  # x=0 boundary to first cell centre
    stage = 0.0
    time = 0.0
    budget = []
    while time < END_TIME:
        remaining = END_TIME - time
        h_max = max(depth.max().item(), stage)
        cfl_step = CFL_TARGET * DX / math.sqrt(G * h_max) if h_max else START_DT
        dt = min(cfl_step, remaining)
        # Stage grows monotonically. Its value at the tentative end bounds the
        # midpoint forcing and makes the dry-start CFL calculation finite.
        stage_bound = analytical_depth(zero, time + dt).item()
        h_bound = max(h_max, stage_bound)
        dt = min(dt, CFL_TARGET * DX / math.sqrt(G * h_bound))
        stage_mid = analytical_depth(zero, time + dt / 2)
        proposed = face_discharge(
            torch.cat((stage_mid, depth[:-1])), depth, flow[:-1], spacing, dt, ROUGHNESS
        )
        proposed = torch.cat((proposed, zero))
        flow = limit_outflow(depth, proposed, dt)
        depth_next = advance_depth(depth, flow, dt, DX, WIDTH)
        if not torch.isfinite(depth_next).all() or not torch.isfinite(flow).all():
            raise RuntimeError(f"Nonfinite state at t={time + dt:g} s")
        if depth_next.min() < -ROUNDOFF_DEPTH:
            raise RuntimeError(f"Negative depth at t={time + dt:g} s")
        # Any roundoff correction is recorded and included in the budget audit.
        correction = (-depth_next).clamp_min(0).sum().item() * DX
        depth = depth_next.clamp_min(0)
        time = END_TIME if dt == remaining else time + dt
        stage = analytical_depth(zero, time).item()
        cfl = dt * math.sqrt(G * h_bound) / DX
        if cfl > CFL_TARGET + 1e-12:
            raise RuntimeError(f"CFL exceeded at t={time:g} s")
        budget.append({
            "time_s": time, "dt_s": dt, "cfl_upper_bound": cfl,
            "inflow_m2_s": flow[0].item(), "outflow_m2_s": flow[-1].item(),
            "storage_m2": depth.sum().item() * DX,
            "roundoff_added_m2": correction,
            "limited_faces": (proposed != flow).sum().item(),
            "max_depth_m": depth.max().item(),
        })
    return x, depth, budget


def compare(x, depth, budget):
    exact = analytical_depth(x, END_TIME)
    error = depth - exact
    ref_front = WAVE_SPEED * END_TIME
    wet = (depth >= FRONT_DEPTH) | (exact >= FRONT_DEPTH)
    front = x[depth >= FRONT_DEPTH].max().item()
    # Integral of the continuous analytical profile across the entire wet reach.
    reference_storage = 0.7 * ref_front * analytical_depth(x.new_zeros(1), END_TIME).item()
    total_in, total_out, max_residual = 0.0, 0.0, 0.0
    for row in budget:
        total_in += row["dt_s"] * row["inflow_m2_s"]
        total_out += row["dt_s"] * row["outflow_m2_s"]
        residual = row["storage_m2"] - (total_in - total_out)
        row.update(cumulative_inflow_m2=total_in, cumulative_outflow_m2=total_out,
                   mass_balance_residual_m2=residual)
        max_residual = max(max_residual, abs(residual))
    if max_residual > 1e-10 * reference_storage:
        raise RuntimeError(f"Mass-balance residual exceeds tolerance: {max_residual:g} m²")
    if depth[-1] >= FRONT_DEPTH:
        raise RuntimeError("Boundary buffer exhausted: last cell is wet")
    return exact, wet, {
        "torch_version": torch.__version__, "dtype": str(depth.dtype),
        "dx_m": DX, "length_m": LENGTH, "width_m": WIDTH,
        "duration_s": END_TIME, "manning_n": ROUGHNESS, "gravity_m_s2": G,
        "reference_velocity_m_s": WAVE_SPEED, "cfl_target": CFL_TARGET,
        "front_depth_threshold_m": FRONT_DEPTH, "dry_start_step_s": START_DT,
        "all_cells": x.numel(), "wet_union_cells": wet.sum().item(),
        "rmse_all_m": error.square().mean().sqrt().item(),
        "rmse_wet_union_m": error[wet].square().mean().sqrt().item(),
        "max_abs_depth_error_m": error.abs().max().item(),
        "max_error_x_m": x[error.abs().argmax()].item(),
        "front_cell_center_m": front, "reference_front_m": ref_front,
        "front_offset_m": front - ref_front, "downstream_depth_m": depth[-1].item(),
        "numerical_storage_m2": budget[-1]["storage_m2"], "analytical_storage_m2": reference_storage,
        "storage_difference_pct": 100 * (budget[-1]["storage_m2"] / reference_storage - 1),
        "max_mass_balance_residual_m2": max_residual,
        "mass_balance_residual_relative_to_final_inflow": max_residual / total_in,
        "max_cfl_upper_bound": max(row["cfl_upper_bound"] for row in budget),
        "steps": len(budget),
        "min_dt_s": min(row["dt_s"] for row in budget),
        "min_dt_excluding_first_last_s": min(row["dt_s"] for row in budget[1:-1]),
        "max_dt_s": max(row["dt_s"] for row in budget),
        "limited_face_updates": sum(row["limited_faces"] for row in budget),
        "roundoff_added_m2": sum(row["roundoff_added_m2"] for row in budget),
    }


def plot(path, x, depth, exact, stats):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (profile, residual) = plt.subplots(
        2, 1, figsize=(9, 6.2), sharex=True, layout="constrained", height_ratios=[2, 1]
    )
    line_x = torch.linspace(0, LENGTH, 1001, dtype=x.dtype)
    profile.plot(line_x, analytical_depth(line_x, END_TIME), color="#16314a", label="Hunter analytical wave")
    profile.plot(x, depth, "--o", color="#08776e", markersize=3, label="FloodOpt local-inertial (50 m)")
    residual.plot(x, depth - exact, color="#b24e19", marker=".", markersize=4)
    residual.axhline(0, color="#536474", linewidth=0.8)
    for ax in (profile, residual):
        ax.axvline(stats["reference_front_m"], color="#536474", linestyle=":", linewidth=1)
        ax.grid(alpha=0.22)
        ax.set_xlim(0, LENGTH)
    profile.set(title="Bates Test 1 | Water-surface profile at 3,600 s", ylabel="Elevation above flat bed (m)")
    profile.legend()
    residual.set(xlabel="Distance from upstream boundary (m)", ylabel="FloodOpt − reference (m)")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "benchmarks" / "bates_test1_results")
    args = parser.parse_args()
    x, depth, budget = simulate()
    exact, wet, stats = compare(x, depth, budget)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "profile.csv", [
        {"x_m": position.item(), "numerical_stage_m": h.item(), "analytical_stage_m": href.item(),
         "error_m": (h - href).item(), "in_wet_union": included.item()}
        for position, h, href, included in zip(x, depth, exact, wet)
    ])
    write_csv(args.out / "water_budget.csv", budget)
    (args.out / "metrics.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    plot(args.out / "profile_comparison.png", x, depth, exact, stats)
    print(json.dumps(stats, indent=2))
    print(f"Results: {args.out.resolve()}")


if __name__ == "__main__":
    main()
