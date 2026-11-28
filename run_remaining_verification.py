"""Run the new differentiable, 2D analytical and benchmark diagnostic checks.

From FloodOpt: .venv/bin/python -B run_remaining_verification.py
Only benchmarks/remaining_work/ receives outputs. Historic results are preserved.
"""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from differentiable_hydraulics import simulate
from hydraulic_1d import G

OUT = Path(__file__).resolve().parent/"benchmarks"/"remaining_work"


def save_table(name, rows):
    with (OUT/(name+".csv")).open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def gradient_experiment():
    h=torch.tensor([[.10,.08,.06],[.12,.09,.05]],dtype=torch.float64)
    c=torch.tensor([[.0015,.002,.001],[.001,.0018,.0012]],dtype=torch.float64,requires_grad=True)
    direction=torch.tensor([[1.,-.7,.3],[-.5,.8,-.4]],dtype=torch.float64)
    direction=direction/torch.linalg.vector_norm(direction)
    def run(cap,truncate=None):
        return simulate(torch.zeros_like(h),initial=h,cell_size=2.,duration=5.,
                        dt=.05,capacity=cap,source=.0002,truncate_every=truncate)
    started=perf_counter()
    full=run(c)
    grad,=torch.autograd.grad(full.loss,c)
    elapsed=perf_counter()-started
    ad=float((grad*direction).sum())
    rows=[]
    for epsilon in (1e-3,1e-4,1e-5,1e-6,1e-7,1e-8):
        with torch.no_grad():
            fd=float((run(c.detach()+epsilon*direction).loss-
                      run(c.detach()-epsilon*direction).loss)/(2*epsilon))
        rows.append(dict(perturbation=epsilon,ad_directional=ad,finite_difference=fd,
            absolute_error=abs(ad-fd),relative_error=abs(ad-fd)/max(abs(ad),1e-14)))
    assert min(r["relative_error"] for r in rows)<1e-6,rows
    save_table("directional_gradients",rows)
    trunc=[]
    for chunk in (5,20,50):
        r=run(c,chunk)
        g,=torch.autograd.grad(r.loss,c)
        trunc.append(dict(chunk_steps=chunk,forward_max_difference_m=float((r.depth-full.depth).detach().abs().max()),
            loss_difference=float((r.loss-full.loss).detach().abs()),
            relative_gradient_difference=float(torch.linalg.vector_norm(g-grad)/torch.linalg.vector_norm(grad))))
    assert all(r["forward_max_difference_m"]<1e-14 for r in trunc)
    save_table("truncation_comparison",trunc)
    fig,axes=plt.subplots(1,2,figsize=(10,3.5),layout="constrained")
    axes[0].loglog([r["perturbation"] for r in rows],[max(r["relative_error"],1e-16) for r in rows],"ko-")
    axes[0].set(xlabel="Capacity perturbation (m/s)",ylabel="Relative directional-gradient difference",
                title="Full-event AD against central differences")
    axes[1].bar([str(r["chunk_steps"]) for r in trunc],[r["relative_gradient_difference"] for r in trunc],color=".4")
    axes[1].set(xlabel="Steps per detached chunk",ylabel="Relative gradient difference",
                title="Same forward result, different gradients")
    fig.savefig(OUT/"gradient_checks.png",dpi=180);plt.close(fig)
    return dict(directional_checks=rows,truncation=trunc,full_event_loss_m2=float(full.loss.detach()),
                full_gradient=grad.tolist(),forward_backward_runtime_s=elapsed,
                maximum_water_residual_m3=max(abs(r["residual_m3"]) for r in full.budget),
                minimum_depth_m=min(r["min_depth_m"] for r in full.budget),
                maximum_cfl=max(r["max_cfl"] for r in full.budget))


def wave_experiment():
    # Independent leading-order analytical solution of the linearized inviscid
    # 2D equations: eta=A cos(kx*x) cos(ky*y) cos(omega*t).
    # qx=g H A kx/omega sin(kx*x) cos(ky*y) sin(omega*t), similarly qy.
    # kx=ky=pi/L makes normal flux zero on every wall. Small A/H suppresses
    # nonlinear terms; this is an idealized 2D check, not urban validation.
    length,depth,amplitude,duration=100.,1.,1e-4,8.
    omega=math.sqrt(G*depth*2*(math.pi/length)**2)
    rows=[];profiles=[]
    for cells in (20,40,80):
        dx=length/cells
        x=(torch.arange(cells,dtype=torch.float64)+.5)*dx
        pattern=torch.cos(math.pi*x[:,None]/length)*torch.cos(math.pi*x[None,:]/length)
        initial=depth+amplitude*pattern
        dt=.2*dx/math.sqrt(2*G*depth)
        started=perf_counter()
        with torch.no_grad():
            r=simulate(torch.zeros_like(initial),initial=initial,cell_size=dx,
                       duration=duration,dt=dt,n=0.)
        reference=depth+amplitude*pattern*math.cos(omega*duration)
        error=float((r.depth-reference).square().mean().sqrt())
        rows.append(dict(cells_per_axis=cells,cell_size_m=dx,nominal_dt_s=dt,steps=len(r.budget),
            rmse_m=error,rmse_over_initial_amplitude=error/amplitude,
            max_error_m=float((r.depth-reference).abs().max()),
            max_water_residual_m3=max(abs(v["residual_m3"]) for v in r.budget),
            max_cfl=max(v["max_cfl"] for v in r.budget),runtime_s=perf_counter()-started))
        profiles.append((x.numpy(),(r.depth[cells//2]-depth).numpy(),
                         (reference[cells//2]-depth).numpy()))
    assert rows[-1]["rmse_m"]<rows[0]["rmse_m"]
    assert rows[-1]["rmse_over_initial_amplitude"]<.05
    save_table("analytical_2d_wave",rows)
    fig,axes=plt.subplots(1,2,figsize=(10,3.5),layout="constrained")
    axes[0].loglog([r["cell_size_m"] for r in rows],[r["rmse_m"] for r in rows],"ko-")
    axes[0].set(xlabel="Cell length (m)",ylabel="Depth RMSE (m)",title="2D standing wave refinement")
    # A slice away from nodal midlines makes the two-dimensional mode visible.
    dx=length/80;x=(torch.arange(80,dtype=torch.float64)+.5)*dx
    image=axes[1].imshow((r.depth-depth).numpy(),origin="lower",extent=(0,length,0,length),cmap="Greys")
    fig.colorbar(image,ax=axes[1],label="Depth perturbation (m)")
    axes[1].set(xlabel="x (m)",ylabel="y (m)",title="Final 2D water-surface perturbation")
    fig.savefig(OUT/"analytical_2d_wave.png",dpi=180);plt.close(fig)
    return dict(reference="Linearized inviscid standing wave; both spatial directions active",
        depth_m=depth,amplitude_m=amplitude,length_m=length,duration_s=duration,
        omega_rad_s=omega,roughness=0.,runs=rows,
        limitation="Small-amplitude analytical limit; not a nonlinear wetting-front or urban validation")


def saturation_experiment():
    rows=[]
    for capacity in np.linspace(0,.4,81):
        c=torch.tensor(float(capacity),dtype=torch.float64,requires_grad=True)
        r=simulate([[0.]],initial=[[.02]],cell_size=5.,duration=.1,dt=.1,capacity=c)
        g,=torch.autograd.grad(r.loss,c)
        rows.append(dict(capacity_m_s=float(capacity),remaining_depth_m=float(r.depth.detach()),
                         loss_m2=float(r.loss.detach()),loss_derivative=float(g)))
    save_table("drainage_saturation",rows)
    fig,axes=plt.subplots(1,2,figsize=(10,3.5),layout="constrained")
    axes[0].plot([r["capacity_m_s"] for r in rows],[r["remaining_depth_m"] for r in rows],"k")
    axes[1].plot([r["capacity_m_s"] for r in rows],[r["loss_derivative"] for r in rows],"k")
    axes[0].set(xlabel="Capacity (m/s)",ylabel="Remaining depth (m)",title="Water availability limits removal")
    axes[1].set(xlabel="Capacity (m/s)",ylabel="d(mean squared depth)/d(capacity)",title="Squared-depth marginal benefit reaches zero")
    for ax in axes:ax.axvline(.2,color=".5",linestyle="--")
    fig.savefig(OUT/"drainage_saturation.png",dpi=180);plt.close(fig)
    return dict(initial_depth_m=.02,duration_s=.1,saturation_capacity_m_s=.2,
                limitation="Depth has a kink at the tie; squared final depth has zero first derivative there")


def oscillation_diagnostics():
    import hydraulic_1d as core
    from paper_benchmarks import TravellingWave
    reference=TravellingWave(.01,.4,.001,3600)
    dx=25.;x=(np.arange(240)+.5)*dx;bed=.001*x
    base_flux=core.flux
    rows=[]
    try:
        for boundary_distance in (12.5,25.):
            def selected_flux(el,er,zl,zr,old,distance,dt,n,scheme="bates",theta=1.):
                spacing=distance.clone()
                spacing[0]=boundary_distance
                return base_flux(el,er,zl,zr,old,spacing,dt,n,scheme,theta)
            core.flux=selected_flux
            for cfl in (.4,.7,.9):
                try:
                    r=core.simulate(bed,dx,.01,3600,left_stage=reference.stage,cfl=cfl)
                    h=r.depth.numpy();wet=h>=.001
                    increases=np.diff((bed+h)[wet])
                    rows.append(dict(boundary_distance_m=boundary_distance,cfl_target=cfl,status="completed",
                        surface_increments_above_1mm=int((increases>.001).sum()),
                        maximum_surface_increment_m=float(increases.max()) if len(increases) else 0.,
                        minimum_depth_m=min(b["min_depth_m"] for b in r.budget),
                        limited_faces=sum(b["limited_faces"] for b in r.budget),
                        rmse_m=float(np.sqrt(np.mean((h-reference.depth(x,3600))**2))),message=""))
                except (RuntimeError,ValueError) as error:
                    rows.append(dict(boundary_distance_m=boundary_distance,cfl_target=cfl,status="failed",
                        surface_increments_above_1mm="",maximum_surface_increment_m="",
                        minimum_depth_m="",limited_faces="",rmse_m="",message=str(error)))
    finally:core.flux=base_flux
    save_table("2012_boundary_cfl_diagnostics",rows)
    return dict(runs=rows,interpretation="Controlled diagnostic variants; not replacement historical configurations. "
        "Final-profile increment counts do not exclude transient oscillations. No claim of reproducing the paper's severe oscillations.")


def same_model_refinement():
    import bates_test1 as case
    previous=(case.DX,case.CFL_TARGET)
    refs=[]
    fine_runs=[]
    try:
        case.CFL_TARGET=.2
        for dx in (2.5,1.25):
            case.DX=dx
            x,h,budget=case.simulate()
            _,_,metrics=case.compare(x,h,budget)
            np.savez_compressed(OUT/f"same_model_reference_dx{dx:g}.npz",
                                x_m=x.numpy(),depth_m=h.numpy())
            fine_runs.append(dict(cell_size_m=dx,steps=len(budget),
                max_mass_residual_m2=metrics["max_mass_balance_residual_m2"]))
            refs.append((x.numpy(),h.numpy(),budget))
    finally:case.DX,case.CFL_TARGET=previous
    xfine,hfine,_=refs[-1]
    sensitivity=float(np.sqrt(np.mean((refs[0][1]-np.interp(refs[0][0],xfine,hfine))**2)))
    rows=[]
    for dx in (200,100,50,25,10,5):
        f=OUT.parent/"convergence"/f"dx{dx}_cfl0.2"/"profile.csv"
        with f.open() as stream:profile=list(csv.DictReader(stream))
        x=np.array([float(r["x_m"]) for r in profile]);h=np.array([float(r["numerical_depth_m"]) for r in profile])
        same=np.interp(x,xfine,hfine)
        rows.append(dict(cell_size_m=dx,same_model_reference_cell_size_m=1.25,
            same_model_rmse_m=float(np.sqrt(np.mean((h-same)**2))),
            full_equation_reference_rmse_m=float(np.sqrt(np.mean((h-np.array([float(r["reference_depth_m"]) for r in profile]))**2)))))
    save_table("same_model_refinement",rows)
    fig,ax=plt.subplots(figsize=(6,3.7),layout="constrained")
    ax.loglog([r["cell_size_m"] for r in rows],[r["same_model_rmse_m"] for r in rows],"ko-",label="Against 1.25 m local-inertial run")
    ax.loglog([r["cell_size_m"] for r in rows],[r["full_equation_reference_rmse_m"] for r in rows],"ks--",label="Against full-equation reference")
    ax.set(xlabel="Cell length (m)",ylabel="Depth RMSE (m)",title="Reference choice changes the refinement question")
    ax.legend(fontsize=8);fig.savefig(OUT/"same_model_refinement.png",dpi=180);plt.close(fig)
    return dict(runs=rows,fine_reference_runs=fine_runs,fine_reference_sensitivity_rmse_m=sensitivity,
        limitation="Finite numerical reference with interpolation; no exact local-inertial solution or formal convergence order claimed")


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    command=[sys.executable,"-B","-m","unittest","discover","-v"]
    tests=subprocess.run(command,cwd=Path(__file__).resolve().parent,capture_output=True,text=True)
    (OUT/"automated_tests.txt").write_text(tests.stdout+tests.stderr)
    if tests.returncode:
        print(tests.stdout+tests.stderr)
        raise SystemExit(tests.returncode)
    result={"automated_tests":"Passed; see automated_tests.txt","date":"2026-11-28",
            "scope":"First verification batch; not a completed hydraulic or optimization project",
            "remaining":["Historical urban datasets and field validation",
                         "Full-dynamic/Roe and nonlinear 2D reference comparisons",
                         "2012 oscillation discrepancy",
                         "Feasible drainage allocation and held-out-event design evaluation",
                         "Gradient checks in more wetting and near-switch regimes"]}
    for name,function in [("gradients",gradient_experiment),("analytical_2d",wave_experiment),
        ("saturation",saturation_experiment),("oscillation_diagnostics",oscillation_diagnostics),
        ("same_model_refinement",same_model_refinement)]:
        print("Running "+name,flush=True)
        result[name]=function()
        (OUT/"results.json").write_text(json.dumps(result,indent=2))
        print(name+" completed",flush=True)
    print(OUT/"results.json")

if __name__=="__main__":main()
