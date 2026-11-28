"""FloodOpt 1D local-inertial solver for a closed, flat, fully wet strip.

Run with .venv/bin/python one_dimensional_solver.py. The demonstration uses
CPU float64 and saves a regression table, water budget and depth plot.
"""

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

import torch

import two_cell_verification as reference


@dataclass
class History:
    time: torch.Tensor          # s, including the initial state
    depth: torch.Tensor         # m, shape (steps + 1, cells)
    discharge: torch.Tensor     # m²/s, shape (steps + 1, cells + 1)
    volume: torch.Tensor        # m³, total storage
    cfl: torch.Tensor           # dimensionless gravity-wave CFL


def face_discharge(left, right, old_flow, spacing, dt, roughness):
    """Bates-style unit-width flux on a flat bed, including dry faces."""
    face_depth = torch.maximum(left, right)
    wet = face_depth > 0
    slope = (right - left) / spacing
    friction = reference.G * roughness**2 * dt * old_flow.abs()
    # Zero friction contributes exactly zero, even if a tiny depth power underflows.
    depth_power = torch.where(wet & (friction != 0), face_depth.pow(7.0 / 3.0), 1.0)
    flow = (old_flow - reference.G * face_depth * dt * slope) / (
        1 + friction / depth_power
    )
    return torch.where(wet, flow, 0.0)


def advance_depth(depth, discharge, dt, spacing, width):
    """Conservative continuity update using the same flux on both sides of a face."""
    return depth - dt * (width * discharge.diff()) / (spacing * width)


def simulate(initial_depth, dt, duration):
    """Advance fixed steps on 5 m × 5 m cells. Positive face flow is to the right."""
    if not (math.isfinite(dt) and dt > 0 and math.isfinite(duration) and duration > 0):
        raise ValueError("Require finite, positive dt and duration")
    steps = round(duration / dt)
    if steps < 1 or not math.isclose(steps * dt, duration, rel_tol=0, abs_tol=1e-10):
        raise ValueError("Duration must be an integer multiple of dt")

    h = torch.as_tensor(initial_depth, dtype=torch.float64, device="cpu")
    if h.ndim != 1 or h.numel() < 1 or not torch.all(torch.isfinite(h) & (h > 0)):
        raise ValueError("Provide a 1D sequence of finite, strictly positive depths")
    boundary = h.new_zeros(1)
    q = h.new_zeros(h.numel() + 1)
    depths, discharges, cfl_values = [], [], []
    for step in range(steps + 1):
        if not (torch.isfinite(h).all() and torch.isfinite(q).all()):
            raise FloatingPointError(f"Nonfinite state at step {step}")
        if torch.any(h <= 0):
            raise ValueError(f"Nonpositive depth at step {step}")
        cfl = dt * torch.sqrt(reference.G * h.max()) / reference.DX
        if cfl > reference.CFL_LIMIT:
            raise ValueError(f"CFL {cfl:.6g} exceeds {reference.CFL_LIMIT} at step {step}")

        depths.append(h)
        discharges.append(q)
        cfl_values.append(cfl)
        if step == steps:
            break

        internal_flow = face_discharge(
            h[:-1], h[1:], q[1:-1], reference.DX, dt, reference.MANNING_N
        )
        q = torch.cat((boundary, internal_flow, boundary))
        h = advance_depth(h, q, dt, reference.DX, reference.DY)

    depth = torch.stack(depths)
    return History(
        time=torch.arange(steps + 1, dtype=torch.float64) * dt,
        depth=depth,
        discharge=torch.stack(discharges),
        volume=reference.AREA * depth.sum(dim=1),
        cfl=torch.stack(cfl_values),
    )


def check_two_cell_histories():
    """Compare every depth and shared-face discharge against the two-cell solver."""
    rows = []
    for case, initial in (("unequal", (0.30, 0.10)), ("equilibrium", (0.20, 0.20))):
        for dt in (0.20, 0.10, 0.05):
            result = simulate(initial, dt, 10.0)
            expected = reference.simulate(dt, initial, backend="torch")
            depth = result.depth.new_tensor(expected["h"])
            discharge = result.discharge.new_tensor(expected["q"])
            torch.testing.assert_close(result.time, result.time.new_tensor(expected["time"]), atol=1e-12, rtol=0)
            torch.testing.assert_close(result.depth, depth, atol=1e-12, rtol=0)
            torch.testing.assert_close(result.discharge[:, 1], discharge, atol=1e-12, rtol=0)
            torch.testing.assert_close(result.discharge[:, [0, -1]], torch.zeros_like(result.discharge[:, [0, -1]]), atol=0, rtol=0)
            rows.append({
                "case": case, "dt_s": dt, "states_compared": result.time.numel(),
                "max_depth_difference_m": (result.depth - depth).abs().max().item(),
                "max_discharge_difference_m2_s": (result.discharge[:, 1] - discharge).abs().max().item(),
                "check": "PASS",
            })
    return rows


def save_depth_plot(path, x, result):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8.5, 4.3), layout="constrained")
    last = result.time.numel() - 1
    for index, color, style in zip(
        (0, last // 3, 2 * last // 3, last),
        ("#233b68", "#ae4e0d", "#00766f", "#6945a3"),
        ("-", "--", "-.", ":"),
    ):
        ax.plot(x.numpy(), result.depth[index].numpy(), color=color, linestyle=style,
                linewidth=2, label=f"{result.time[index]:.0f} s")
    ax.set(title="FloodOpt | Depth along a closed 200 m strip",
           xlabel="Distance along strip (m)", ylabel="Water depth (m)", xlim=(0, 200))
    ax.legend(title="Time")
    ax.grid(alpha=0.22)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results_1d")
    args = parser.parse_args()
    comparisons = check_two_cell_histories()
    x = (torch.arange(40, dtype=torch.float64) + 0.5) * reference.DX
    # A smooth central depth perturbation on top of a fully wet 0.20 m strip.
    initial_depth = 0.20 + 0.04 * torch.exp(-0.5 * ((x - 100) / 15)**2)
    result = simulate(initial_depth, dt=0.10, duration=60.0)
    volume_error = result.volume - result.volume[0]
    max_error = volume_error.abs().max().item()
    max_relative_error = max_error / result.volume[0].item()
    # Scale absolute allowance for summing 40 cells, while keeping the relative check.
    reference.require(max_error <= 1e-10, "Strip absolute volume error exceeds 1e-10 m³")
    reference.require(max_relative_error <= 1e-12, "Strip relative volume error exceeds 1e-12")
    reference.require(torch.all(result.discharge[:, [0, -1]] == 0), "Boundary discharge is nonzero")

    args.out.mkdir(parents=True, exist_ok=True)
    reference.write_csv(args.out / "two_cell_comparison.csv", comparisons)
    reference.write_csv(args.out / "strip_water_budget.csv", [
        {"time_s": t.item(), "volume_m3": v.item(), "signed_volume_error_m3": error.item(),
         "relative_volume_error": abs(error.item()) / result.volume[0].item(),
         "minimum_depth_m": depth.min().item(), "cfl": cfl.item(),
         "left_boundary_discharge_m3_s": reference.DY * q[0].item(),
         "right_boundary_discharge_m3_s": reference.DY * q[-1].item()}
        for t, v, error, depth, cfl, q in zip(
            result.time, result.volume, volume_error, result.depth, result.cfl, result.discharge)
    ])
    save_depth_plot(args.out / "strip_depth.png", x, result)
    max_depth_delta = max(row["max_depth_difference_m"] for row in comparisons)
    max_q_delta = max(row["max_discharge_difference_m2_s"] for row in comparisons)
    summary = (
        f"PyTorch {torch.__version__}, CPU float64\n"
        f"Two-cell regression: {len(comparisons)} full histories passed at atol=1e-12, rtol=0.\n"
        f"Max depth difference: {max_depth_delta:.3e} m\n"
        f"Max shared-face discharge difference: {max_q_delta:.3e} m²/s\n"
        "Strip: 40 wet cells, 200 m long, dt=0.10 s, duration=60 s.\n"
        f"Storage (initial, final): {result.volume[0]:.12f}, {result.volume[-1]:.12f} m³\n"
        f"Max absolute and relative volume error: {max_error:.3e} m³, {max_relative_error:.3e}\n"
        f"Min depth: {result.depth.min():.6f} m\n"
        f"Max CFL: {result.cfl.max():.6f} (limit {reference.CFL_LIMIT:g})\n"
        "Boundary discharge: zero at both ends throughout.\n"
    )
    (args.out / "summary.txt").write_text(summary, encoding="utf-8")
    print(summary, end="")
    print(f"Results: {args.out.resolve()}")


if __name__ == "__main__":
    main()
