"""Supported FloodOpt surface solver entry point.

.venv/bin/python -B hydraulic_solver.py --demo
.venv/bin/python -B hydraulic_solver.py --scenario scenario.json --output results_dir

JSON uses metres, seconds, m/s rainfall/capacity and outward-positive m2/s edge
discharge. Terrain and spatial fields are nested arrays. Python users can import
Boundary and simulate for differentiable fixed/frozen-schedule experiments.
"""
import argparse
import csv
import inspect
import json
from pathlib import Path
import numpy as np
import torch
from differentiable_hydraulics import Boundary, simulate

ROOT=Path(__file__).resolve().parent

class Series:
    """Scalar piecewise-linear prescribed forcing with explicit knots."""
    def __init__(self,data):
        if set(data)!={"times","values"}:
            raise ValueError("Time series needs times and values")
        self.times=np.asarray(data["times"],dtype=float)
        self.values=np.asarray(data["values"],dtype=float)
        if (self.times.ndim!=1 or len(self.times)==0 or self.values.shape!=self.times.shape
                or not np.isfinite(self.times).all() or not np.isfinite(self.values).all()
                or (np.diff(self.times)<=0).any()):
            raise ValueError("Time-series knots must be finite, strictly increasing, with matching scalar values")
    def __call__(self,time):
        return float(np.interp(time,self.times,self.values))

def run_case(config):
    """Run a JSON-compatible forward scenario with vector friction by default.

    Adaptive forward output is not a differentiated adaptive controller. To
    optimize parameters, use simulate(...,timestep_schedule=pilot.schedule).
    """
    args=dict(config)
    allowed=set(inspect.signature(simulate).parameters)
    unknown=set(args)-allowed-{"name","description"}
    if unknown:
        raise ValueError("Unknown scenario options: "+", ".join(sorted(unknown)))
    args.pop("name",None);args.pop("description",None)
    if "bed" not in args:
        raise ValueError("Scenario requires bed")
    events=list(args.get("output_times",()))
    duration=float(args.get("duration",10.))
    def forcing(value):
        if isinstance(value,dict):
            series=Series(value)
            events.extend(t for t in series.times if 0<t<=duration)
            return series
        return value
    args["source"]=forcing(args.get("source",0.))
    boundaries={}
    for side,item in args.get("boundaries",{}).items():
        if not isinstance(item,dict) or set(item)-{"kind","value"} or "kind" not in item:
            raise ValueError("Each boundary needs kind and optional value")
        boundaries[side]=Boundary(item["kind"],forcing(item.get("value",0.)))
    args["boundaries"]=boundaries
    if args.get("timestep_schedule") is None:
        args["output_times"]=sorted(set(events))
    else:
        endpoints=np.cumsum(np.asarray(args["timestep_schedule"],dtype=float))
        if any(not np.any(np.isclose(endpoints,t,rtol=1e-12,atol=1e-14)) for t in events):
            raise ValueError("Replay schedule crosses a forcing knot; use an aligned adaptive pilot schedule")
        # The fixed schedule already contains every requested event time.
        args.pop("output_times",None)
    args.setdefault("adaptive",args.get("timestep_schedule") is None)
    args.setdefault("friction_mode","vector")
    args.setdefault("store_history",False)
    with torch.no_grad():
        return simulate(**args)

def demo_config():
    y,x=np.mgrid[:16,:24]
    bed=.001*(23-x)*5.
    active=np.ones_like(bed,dtype=bool);active[6:10,10:13]=False
    rough=np.full_like(bed,.03);rough[7:9]=.02
    capacity=np.zeros_like(bed);capacity[7:10,20:23]=1e-5
    return dict(name="Synthetic rain and inlet over terrain with a blocked building",
        bed=bed.tolist(),active=active.tolist(),n=rough.tolist(),capacity=capacity.tolist(),
        cell_size=5.,duration=120.,dt=5.,initial=0.,
        source={"times":[0.,30.,90.,120.],"values":[0.,2e-5,2e-5,0.]},
        boundaries={"left":{"kind":"stage","value":{"times":[0.,60.,120.],"values":[.12,.16,.12]}},
                    "right":{"kind":"open"}},friction_mode="vector",adaptive=True)

def summarize(result):
    h=result.depth.detach().numpy()
    qx=result.flow_x.detach().numpy();qy=result.flow_y.detach().numpy()
    qxc=(qx[:,:-1]+qx[:,1:])/2;qyc=(qy[:-1]+qy[1:])/2
    wet=h>=.001
    froude=np.divide(np.sqrt(qxc*qxc+qyc*qyc),np.sqrt(9.81*h)*h,
                     out=np.zeros_like(h),where=wet)
    return dict(steps=len(result.budget),final_time_s=result.budget[-1]["time_s"],
        final_max_depth_m=float(h.max()),min_depth_m=min(b["min_depth_m"] for b in result.budget),
        max_cfl=max(b["max_cfl"] for b in result.budget),
        max_mass_residual_m3=max(abs(b["residual_m3"]) for b in result.budget),
        mean_squared_depth_loss_m2=float(result.loss.detach()),
        final_max_froude_wet_cells=float(froude[wet].max()) if wet.any() else 0.,
        froude_reporting_threshold_m=.001,
        final_water_ledger=result.budget[-1],
        scope="Local-inertial surface routing and local drainage sink; not full sewer hydraulics")

def export(result,config,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(output/"fields.npz",depth_m=result.depth.detach().numpy(),
        qx_m2_s=result.flow_x.detach().numpy(),qy_m2_s=result.flow_y.detach().numpy(),
        bed_m=np.asarray(config["bed"]))
    with (output/"water_budget.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(result.budget[0]))
        writer.writeheader();writer.writerows(result.budget)
    (output/"scenario.json").write_text(json.dumps(config,indent=2))
    (output/"timestep_schedule.json").write_text(json.dumps(result.schedule))
    summary=summarize(result)
    (output/"summary.json").write_text(json.dumps(summary,indent=2))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(10,3.7),layout="constrained")
    image=axes[0].imshow(result.depth.detach().numpy(),origin="lower",cmap="Greys")
    fig.colorbar(image,ax=axes[0],label="Depth (m)")
    axes[0].set(title="Final simulated water depth",xlabel="Column",ylabel="Row")
    b=result.budget;t=[v["time_s"] for v in b]
    axes[1].plot(t,[v["volume_m3"] for v in b],"k",label="Storage")
    axes[1].plot(t,[v["rainfall_m3"] for v in b],"k--",label="Cumulative rainfall")
    axes[1].plot(t,[v["drained_m3"] for v in b],color=".5",label="Cumulative drainage")
    axes[1].set(xlabel="Time (s)",ylabel="Water volume (m3)",title="Storage and source/sink accounting")
    axes[1].legend(fontsize=8)
    fig.savefig(output/"scenario_results.png",dpi=180);plt.close(fig)
    return summary

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo",action="store_true")
    source.add_argument("--scenario",type=Path)
    parser.add_argument("--output",type=Path,default=ROOT/"benchmarks"/"solver_release"/"demo")
    args=parser.parse_args()
    config=demo_config() if args.demo else json.loads(args.scenario.read_text())
    result=run_case(config)
    print(json.dumps(export(result,config,args.output),indent=2))
if __name__=="__main__":main()
