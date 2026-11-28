"""Execute the bounded FloodOpt hydraulic-core release acceptance suite.

From FloodOpt: .venv/bin/python -B run_solver_release.py
Preserves historic outputs; new evidence goes to benchmarks/solver_release.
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
from differentiable_hydraulics import simulate,Boundary
from hydraulic_solver import demo_config,run_case,export,summarize
from reference_swe import simulate as full_swe

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"benchmarks"/"solver_release"

def table(name,rows):
    with (OUT/(name+".csv")).open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def resample(field,n):
    source=(np.arange(field.shape[0])+.5)/field.shape[0]
    target=(np.arange(n)+.5)/n
    horizontal=np.array([np.interp(target,source,row) for row in field])
    return np.array([np.interp(target,source,col) for col in horizontal.T]).T

def ritter_check():
    rows=[];profiles=[]
    for dx in (.5,.25):
        x=(np.arange(round(200/dx))+.5)*dx-100
        initial=np.broadcast_to(np.where(x<0,1.,0.),(3,len(x))).copy()
        r=full_swe(initial,dx,5.)
        c=math.sqrt(9.81);xi=x/5.
        exact=np.where(xi<-c,1.,np.where(xi>2*c,0.,(2*c-xi)**2/(9*9.81)))
        wet=(exact>=.001)|(r.depth[1]>=.001)
        rows.append(dict(dx_m=dx,wet_union_rmse_m=float(np.sqrt(np.mean((r.depth[1,wet]-exact[wet])**2))),
            max_mass_residual_m3=r.max_mass_residual_m3,max_cfl=r.max_cfl,steps=r.steps,min_depth_m=float(r.depth.min())))
        profiles.append((x,r.depth[1],exact))
    assert rows[-1]["wet_union_rmse_m"]<.10
    table("reference_ritter",rows)
    fig,ax=plt.subplots(figsize=(7,3.3),layout="constrained")
    for row,(x,h,exact) in zip(rows,profiles):
        ax.plot(x,h,color=".5" if row["dx_m"]==.5 else "k",
                linestyle="-" if row["dx_m"]==.5 else ":",
                label=f'Full-SWE reference dx={row["dx_m"]} m')
    ax.plot(x,exact,"k--",label="Exact Ritter depth")
    ax.set(xlim=(-30,45),xlabel="Distance from dam (m)",ylabel="Depth (m)",title="Independent reference against dry-bed analytical solution")
    ax.legend(fontsize=8);fig.savefig(OUT/"reference_ritter.png",dpi=180);plt.close(fig)
    return rows

def nonlinear_comparison():
    all_rows=[];datasets={};sensitivity={}
    for case in ("radial_mound","dry_disk"):
        refs={}
        for cells in (24,48,96):
            dx=50./cells
            xy=(np.arange(cells)+.5)*dx-25.
            yy,xx=np.meshgrid(xy,xy,indexing="ij")
            if case=="radial_mound":
                initial=.3+.15*np.exp(-(xx*xx+yy*yy)/40.)
            else:
                initial=np.where(xx*xx+yy*yy<7.**2,.3,0.)
            started=perf_counter()
            ref=full_swe(initial,dx,3.)
            with torch.no_grad():
                local=simulate(np.zeros_like(initial),initial=initial,cell_size=dx,
                    duration=3.,dt=.2,adaptive=True,n=0.,friction_mode="vector",store_history=False)
            depth=local.depth.numpy()
            wet=(depth>=.001)|(ref.depth>=.001)
            error=depth-ref.depth
            summary=summarize(local)
            all_rows.append(dict(case=case,cells_per_axis=cells,cell_size_m=dx,
                same_grid_full_swe_rmse_m=float(np.sqrt(np.mean(error**2))),
                wet_union_rmse_m=float(np.sqrt(np.mean(error[wet]**2))),
                max_depth_error_m=float(np.abs(error).max()),
                local_mass_residual_m3=summary["max_mass_residual_m3"],
                reference_mass_residual_m3=ref.max_mass_residual_m3,
                local_min_depth_m=summary["min_depth_m"],local_max_cfl=summary["max_cfl"],
                final_max_froude_wet_cells=summary["final_max_froude_wet_cells"],
                local_steps=summary["steps"],reference_steps=ref.steps,runtime_s=perf_counter()-started))
            refs[cells]=ref.depth
            datasets[(case,cells)]=(depth,ref.depth)
            np.savez_compressed(OUT/f"{case}_{cells}.npz",initial_depth_m=initial,
                local_depth_m=depth,full_swe_depth_m=ref.depth,cell_size_m=dx)
        fine=refs[96]
        sensitivity[case]=float(np.sqrt(np.mean((refs[48]-resample(fine,48))**2)))
        for row in [v for v in all_rows if v["case"]==case]:
            local,_=datasets[(case,row["cells_per_axis"])]
            reference=resample(fine,row["cells_per_axis"])
            row["fine_full_swe_rmse_m"]=float(np.sqrt(np.mean((local-reference)**2)))
    table("nonlinear_2d",all_rows)
    fig,axes=plt.subplots(2,3,figsize=(10.5,6),layout="constrained")
    for y,case in enumerate(("radial_mound","dry_disk")):
        local,ref=datasets[(case,96)]
        common=dict(origin="lower",extent=(0,50,0,50),cmap="Greys")
        for ax,field,title in zip(axes[y],(local,ref,local-ref),("Local inertial","Independent full SWE","Depth difference")):
            im=ax.imshow(field,**common);fig.colorbar(im,ax=ax,label="m",shrink=.75)
            ax.set(title=case.replace("_"," ")+" | "+title,xlabel="x (m)",ylabel="y (m)")
    fig.savefig(OUT/"nonlinear_2d.png",dpi=180);plt.close(fig)
    mild=[r for r in all_rows if r["case"]=="radial_mound" and r["cells_per_axis"]==96][0]
    # Predeclared release gate: this mild, fully wet nonlinear case must agree
    # to <15% of the initial 0.15 m mound amplitude. Dry stress is characterized,
    # not used to promise accuracy outside the local-inertial regime.
    accepted=mild["same_grid_full_swe_rmse_m"]/.15<.15
    assert accepted,"Mild nonlinear 2D comparison failed its declared agreement gate"
    return dict(runs=all_rows,full_swe_reference_sensitivity_m=sensitivity,
        mild_case_relative_to_amplitude=mild["same_grid_full_swe_rmse_m"]/.15,
        mild_case_agreement_gate_passed=accepted,
        limitations="Independent numerical full-SWE comparator, not exact 2D truth. "
        "Rusanov diffusion and local-inertial model-form errors both contribute. "
        "Dry-disk stress does not establish general high-Froude accuracy.")

def replay_gradient_check():
    y,x=torch.meshgrid(torch.arange(4,dtype=torch.float64),torch.arange(6,dtype=torch.float64),indexing="ij")
    z=.001*x
    active=torch.ones_like(z,dtype=torch.bool);active[1:3,3]=False
    initial=(.1+.003*y)*active
    bc={"left":Boundary("stage",lambda t:.14+.002*t),"right":Boundary("open")}
    options=dict(initial=initial,cell_size=3.,duration=3.,n=.03,source=.0002,
                 boundaries=bc,active=active,friction_mode="vector")
    with torch.no_grad():
        pilot=simulate(z,dt=2.,adaptive=True,capacity=.001,**options)
    capacity=torch.full_like(z,.001,requires_grad=True)
    direction=torch.cos(x+2*y)*active
    direction=direction/torch.linalg.vector_norm(direction)
    def model(c):
        return simulate(z,capacity=c,timestep_schedule=pilot.schedule,**options)
    full=model(capacity)
    g,=torch.autograd.grad(full.loss,capacity)
    directional=float((g*direction).sum())
    rows=[]
    for eps in (1e-4,1e-5,1e-6,1e-7):
        with torch.no_grad():
            fd=float((model(capacity.detach()+eps*direction).loss-model(capacity.detach()-eps*direction).loss)/(2*eps))
        rows.append(dict(perturbation_m_s=eps,ad_directional=directional,central_difference=fd,
            relative_difference=abs(fd-directional)/max(abs(directional),1e-14)))
    assert min(r["relative_difference"] for r in rows)<1e-5
    assert float((full.depth.detach()-pilot.depth).abs().max())<1e-12
    table("boundary_replay_gradients",rows)
    (OUT/"adaptive_pilot_schedule.json").write_text(json.dumps(pilot.schedule))
    return dict(checks=rows,steps=len(pilot.schedule),
        replay_depth_difference_m=float((full.depth.detach()-pilot.depth).abs().max()),
        max_mass_residual_m3=max(abs(b["residual_m3"]) for b in full.budget),
        parameter_derivative="Capacity gradient on the frozen pilot schedule; not the adaptive controller derivative")

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    tests=subprocess.run([sys.executable,"-B","-m","unittest","discover","-v"],cwd=ROOT,capture_output=True,text=True)
    (OUT/"automated_tests.txt").write_text(tests.stdout+tests.stderr)
    if tests.returncode:
        print(tests.stdout+tests.stderr);raise SystemExit(tests.returncode)
    result=dict(date="2026-11-28",scope="Bounded local-inertial surface hydraulic core",
        original_urban_paper_replication_complete=False,constrained_drainage_optimizer_complete=False)
    for name,fn in (("reference_ritter",ritter_check),("nonlinear_2d",nonlinear_comparison),
                    ("boundary_replay_gradients",replay_gradient_check)):
        print("Running "+name,flush=True)
        result[name]=fn()
        (OUT/"results.json").write_text(json.dumps(result,indent=2))
    print("Running terrain, rainfall, drainage and open-boundary demo",flush=True)
    config=demo_config();demo=run_case(config)
    result["demo"]=export(demo,config,OUT/"demo")
    result["core_release_acceptance_passed"]=True
    result["remaining_outside_release"]=[
        "Original Glasgow/North Greenwich dataset-dependent replication",
        "Unresolved historical 2012 oscillation discrepancy and Roe comparisons",
        "Full sewer hydraulics, surcharge and receiving-water feedback",
        "Site calibration and field validation",
        "Constrained allocation baselines and held-out-event optimization evaluation"]
    (OUT/"results.json").write_text(json.dumps(result,indent=2))
    print("Hydraulic core acceptance passed for declared scope",flush=True)
    print(OUT/"results.json")
if __name__=="__main__":main()
