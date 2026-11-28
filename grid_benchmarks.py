"""2D verification and a 32×240-cell version of the 2012 plane-wave experiment."""
import json
from pathlib import Path

import numpy as np
import torch

from hydraulic_2d import simulate
from hydraulic_1d import simulate as strip
from paper_benchmarks import TravellingWave
from two_cell_verification import write_csv


def main():
    out=Path(__file__).parent/"benchmarks"/"grid_results"
    out.mkdir(parents=True,exist_ok=True)
    checks={}
    terrain=torch.arange(144,dtype=torch.float64).reshape(12,12)/1000
    rest=simulate(terrain,5,.03,30,initial=.5-terrain)
    torch.testing.assert_close(rest.depth,.5-terrain,atol=1e-14,rtol=0)
    checks["lake_at_rest_max_drift_m"]=(rest.depth-(.5-terrain)).abs().max().item()
    h=torch.full((30,30),.2,dtype=torch.float64)
    y,x=torch.meshgrid(torch.arange(30),torch.arange(30),indexing="ij")
    h+=.04*torch.exp(-((x-14.5)**2+(y-14.5)**2)/12)
    bowl=simulate(torch.zeros_like(h),5,.03,60,initial=h)
    rotated=simulate(torch.zeros_like(h),5,.03,60,initial=h.T)
    torch.testing.assert_close(bowl.depth,rotated.depth.T,atol=1e-12,rtol=0)
    checks["rotation_symmetry_error_m"]=(bowl.depth-rotated.depth.T).abs().max().item()
    checks["closed_domain_mass_residual_m3"]=max(abs(r["residual_m3"]) for r in bowl.budget)
    wet=simulate(torch.zeros((20,20)),5,.03,60,source=lambda t:np.pad(np.array([[.01]]),((9,10),(9,10))))
    checks["point_source_mass_residual_m3"]=max(abs(r["residual_m3"]) for r in wet.budget)
    write_csv(out/"point_source_budget.csv",wet.budget)
    np.savez_compressed(out/"point_source_depth.npz",depth=wet.depth.numpy())
    rows=[]
    for n,u in ((.01,.4),(.005,.635)):
        wave=TravellingWave(n,u,0.,9000)
        grid=simulate(torch.zeros((32,240)),25,n,9000,left_stage=wave.stage,scheme="centered",theta=.9)
        line=strip(torch.zeros(240),25,n,9000,left_stage=wave.stage,scheme="centered",theta=.9,cfl=.7/math_sqrt2())
        delta=(grid.depth[0]-line.depth).abs().max().item()
        torch.testing.assert_close(grid.depth[0],line.depth,atol=1e-10,rtol=0)
        xpos=(np.arange(240)+.5)*25
        exact=wave.depth(xpos,9000)
        metric=dict(n=n,velocity_m_s=u,rows=32,columns=240,dx_m=25,theta=.9,
            rmse_m=float(np.sqrt(np.mean((grid.depth[0].numpy()-exact)**2))),
            strip_difference_m=delta,
            cross_row_difference_m=(grid.depth-grid.depth[:1]).abs().max().item(),
            max_mass_residual_m3=max(abs(r["residual_m3"]) for r in grid.budget))
        rows.append(metric)
        write_csv(out/f"plane_n{n:g}_budget.csv",grid.budget)
        np.savez_compressed(out/f"plane_n{n:g}.npz",depth=grid.depth.numpy(),reference_depth=exact,x=xpos)
        print(metric,flush=True)
    checks["2012_uniform_grid"]=rows
    (out/"verification.json").write_text(json.dumps(checks,indent=2)+"\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(10,4),layout="constrained")
    for ax,depth,title in zip(axes,(bowl.depth.numpy(),wet.depth.numpy()),("Closed mound after 60 s","Point-source wetting after 60 s")):
        im=ax.imshow(depth,origin="lower",cmap="Blues")
        ax.set(title=title,xlabel="Cell column",ylabel="Cell row");fig.colorbar(im,ax=ax,label="Depth (m)")
    fig.savefig(out/"synthetic_2d.png",dpi=180);plt.close(fig)


def math_sqrt2():
    return 2**.5


if __name__=="__main__":main()
