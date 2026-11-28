"""Executable 2010, 2012 and 2013 idealized hydraulic comparisons.

Run .venv/bin/python paper_benchmarks.py --group 2010|2012|2013|all
Each run exports its configuration, reference, numerical profile and full budget.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import torch

from hydraulic_1d import G, simulate
from two_cell_verification import write_csv

ROOT=Path(__file__).parent/"benchmarks"/"paper_results"


class TravellingWave:
    """Independent RK4 integration in distance behind the front.

    y=h^(7/3) removes the singular derivative at h=0.
    dy/ds = (7/3)(bed_slope*y^(4/7) + n²*u²), y(0)=0.
    """

    def __init__(self,n,u,slope,duration,reference_step=.25):
        self.n,self.u,self.slope=n,u,slope
        count=math.ceil(u*duration/reference_step)
        self.s=np.linspace(0,u*duration,count+1)
        y=np.zeros(count+1)
        ds=self.s[1]
        def derivative(value):
            return (7/3)*(slope*max(0.,value)**(4/7)+n*n*u*u)
        for i in range(count):
            k1=derivative(y[i]); k2=derivative(y[i]+ds*k1/2)
            k3=derivative(y[i]+ds*k2/2); k4=derivative(y[i]+ds*k3)
            y[i+1]=y[i]+ds*(k1+2*k2+2*k3+k4)/6
        self.h=y**(3/7)
        if slope==0:
            exact=((7/3)*n*n*u*u*self.s)**(3/7)
            if not np.allclose(self.h,exact,atol=1e-9,rtol=1e-10):
                raise AssertionError("Reference integration disagrees with Hunter")
    def depth(self,x,t):
        return np.interp(np.maximum(0,self.u*t-np.asarray(x)),self.s,self.h)
    def stage(self,t):
        return float(self.depth(0,t))


def export_run(name,x,bed,run,reference,config):
    out=ROOT/name
    out.mkdir(parents=True,exist_ok=True)
    final=run.depth.numpy()
    ref=reference(x,run.budget[-1]["time_s"]) if reference else None
    depth_error=final-ref if ref is not None else None
    threshold=.001
    has_wet=final>=threshold
    front=float(x[has_wet][-1]) if has_wet.any() else 0.
    mass=max(abs(row["residual_m2"]) for row in run.budget)
    metrics=dict(config,status="completed",runtime_s=run.runtime_s,steps=len(run.budget),
        final_time_s=run.budget[-1]["time_s"],steady_converged=run.converged,
        min_depth_m=min(row["min_depth_m"] for row in run.budget),
        max_mass_residual_m2=mass,max_cfl=max(row["cfl"] for row in run.budget),
        min_dt_s=min(row["dt_s"] for row in run.budget),
        max_depth_m=max(row["max_depth_m"] for row in run.budget),
        limited_faces=sum(row["limited_faces"] for row in run.budget),
        roundoff_m2=run.budget[-1]["roundoff_m2"],
        front_center_m=front,front_threshold_m=threshold,
        final_max_dh_dt=run.budget[-1]["max_dh_dt"],
        final_max_dq_dt=run.budget[-1]["max_dq_dt"])
    if ref is not None:
        wet=(ref>=threshold)|has_wet
        metrics.update(rmse_all_m=float(np.sqrt(np.mean(depth_error**2))),
            rmse_wet_m=float(np.sqrt(np.mean(depth_error[wet]**2))) if wet.any() else 0.,
            mean_abs_error_m=float(np.mean(abs(depth_error))),
            max_abs_error_m=float(np.max(abs(depth_error))))
        if "velocity_m_s" in config:
            metrics["front_offset_m"]=front-config["velocity_m_s"]*metrics["final_time_s"]
    write_csv(out/"profile.csv",[dict(x_m=float(a),bed_m=float(b),numerical_depth_m=float(c),
        reference_depth_m=float(d) if d is not None else "") for a,b,c,d in zip(x,bed,final,ref if ref is not None else [None]*len(x))])
    write_csv(out/"budget.csv",run.budget)
    (out/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(9,4.4),layout="constrained")
    ax.plot(x,bed,color=".4",lw=1,label="Bed")
    colors=("C0","C1","C2","C3","C4","C5")
    selected=[t for t in run.snapshots if t>0]
    for i,t in enumerate(selected):
        h=run.snapshots[t].numpy()
        ax.plot(x,bed+h,label=f"{config['scheme']} {t:g} s",color=colors[i%6])
        if reference:
            ax.plot(x,bed+reference(x,t),"--",color=colors[i%6],lw=1,label=f"Reference {t:g} s")
    ax.set(xlabel="Distance (m)",ylabel="Water-surface elevation (m)",title=name)
    ax.grid(alpha=.2);ax.legend(fontsize=8,ncol=2)
    fig.savefig(out/"profiles.png",dpi=160);plt.close(fig)
    print(f"{name}: RMSE={metrics.get('rmse_all_m','n/a')} mass={mass:.2e} runtime={run.runtime_s:.2f}s",flush=True)
    return metrics


def wave_case(name,n,u,slope,dx,length,duration,scheme="bates",theta=1,outputs=()):
    wave=TravellingWave(n,u,slope,duration)
    # Check reference sensitivity with a half-spacing RK4 integration.
    finer=TravellingWave(n,u,slope,duration,.125)
    x=(np.arange(round(length/dx))+.5)*dx
    bed=slope*x
    ref=lambda positions,t:wave.depth(positions,t)
    config=dict(n=n,velocity_m_s=u,bed_slope=slope,dx_m=dx,length_m=length,duration_s=duration,
                scheme=scheme,theta=theta,cfl=.7,
                reference_depth_change_m=float(np.max(abs(wave.h-np.interp(wave.s,finer.s,finer.h)))))
    run=simulate(bed,dx,n,duration,left_stage=wave.stage,scheme=scheme,theta=theta,
                 output_times=outputs,max_dt=30.)
    return export_run(name,x,bed,run,ref,config)


def bates2010():
    rows=[]
    for n in (.01,.03,.06,.09):
        rows.append(wave_case(f"2010_test1_n{n:g}",n,1.,0.,50,5000,3600))
    for dx in (5.,10.,25.,50.,100.,200.):
        rows.append(wave_case(f"2010_test2_dx{dx:g}",.03,1.,.001,dx,5000,3600))
    for n in (.01,.06,.09):
        rows.append(wave_case(f"2010_test2_n{n:g}",n,1.,.001,50,5000,3600))
    for n in (.01,.03,.06,.09):
        x=(np.arange(100)+.5)*50; bed=.001*x
        stage=lambda t:4*math.sin(2*math.pi*t/14400)
        run=simulate(bed,50,n,7200,left_stage=stage,output_times=(3600,4500,5400,6300,7200))
        rows.append(export_run(f"2010_test3_n{n:g}",x,bed,run,None,
            dict(n=n,dx_m=50,bed_slope=.001,amplitude_m=4,period_s=14400,scheme="bates",cfl=.7,
                 reference="No analytical reference; advance and recession diagnostics")))
    # Diffusive comparisons are explicitly labelled with the regularization used.
    for number,slope in ((1,0.),(2,.001)):
        rows.append(wave_case(f"2010_test{number}_diffusive",.03,1.,slope,50,5000,3600,scheme="diffusive"))
    x=(np.arange(100)+.5)*50;bed=.001*x
    run=simulate(bed,50,.03,7200,left_stage=lambda t:4*math.sin(2*math.pi*t/14400),
        scheme="diffusive",output_times=(3600,4500,5400,6300,7200),cfl=.7)
    rows.append(export_run("2010_test3_diffusive",x,bed,run,None,
        dict(n=.03,dx_m=50,bed_slope=.001,scheme="diffusive",linearization_head_difference_m=1e-6)))
    return rows


def almeida2012():
    rows=[]
    variants=[("bates",1.),("centered",.9),("centered",.8),("upwind",.9),("upwind",.8)]
    for n,u in ((.01,.4),(.005,.635)):
        for scheme,theta in variants:
            rows.append(wave_case(f"2012_test1_n{n:g}_{scheme}_{theta:g}",n,u,0.,25,6000,9000,scheme,theta,(2700,5400,9000)))
    for n in (.03,.01):
        for scheme,theta in variants:
            rows.append(wave_case(f"2012_test2_n{n:g}_{scheme}_{theta:g}",n,.4,.001,25,6000,3600,scheme,theta,(1080,2160,2880,3600)))
    return rows


def steady_case(case,length,offset,dx):
    """MacDonald inverse construction; bed integrated at <=0.05 m then sampled."""
    dense=np.linspace(0,length,math.ceil(length/.05)+1)
    def profile(x):
        if case==1:
            return (4/G)**(1/3)*(1+.5*np.exp(-16*(x/length-.5)**2))+offset
        return 9/8+.25*np.sin(10*math.pi*x/length)+offset
    def derivative(x):
        if case==1:
            return -(4/G)**(1/3)*16/length*(x/length-.5)*np.exp(-16*(x/length-.5)**2)
        return 2.5*math.pi/length*np.cos(10*math.pi*x/length)
    href=profile(dense)
    bedprime=-(1-4/(G*href**3))*derivative(dense)-.0036/href**(10/3)
    increments=.5*(bedprime[1:]+bedprime[:-1])*np.diff(dense)
    zdense=np.r_[0,np.cumsum(increments)]
    zdense-=zdense[-1]
    x=(np.arange(round(length/dx))+.5)*dx
    z=np.interp(x,dense,zdense)
    downstream=float(profile(length))
    # At least several characteristic travel times, with explicit measured steady stop.
    duration=max(3000.,6*length)
    run=simulate(z,dx,.03,duration,left_discharge=2.,right_stage=lambda t:downstream,
        initial=profile(x),initial_flow=2.,steady_tolerance=1e-7,max_dt=5.)
    name=f"2013_test{case}_L{length:g}_offset{offset:g}"
    return export_run(name,x,z,run,lambda x,t:profile(x),
        dict(n=.03,dx_m=dx,length_m=length,depth_offset_m=offset,scheme="bates",theta=1,cfl=.7,
             q_m2_s=2.,steady_stop_rate=1e-7,steady_hold_s=100,maximum_duration_s=duration))


def almeida2013():
    rows=[]
    for offset in (0.,.36):
        for length in (1000.,500.,250.,125.,62.5):
            rows.append(steady_case(1,length,offset,.5 if length==62.5 else 1.))
    for offset in (0.,-.16,.47):
        for length in (5000.,1000.,250.):
            rows.append(steady_case(2,length,offset,1.))
    constant=.005**2*.95**3
    for slope,number in ((0.,3),(.001,4)):
        for n in (.005,.01,.02,.03):
            u=(constant/n**2)**(1/3)
            theta=(.8 if number==3 and n==.005 else .9) if n<=.01 else 1.
            rows.append(wave_case(f"2013_test{number}_n{n:g}",n,u,slope,1.,4000.,3600,
                "centered",theta))
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group",choices=("2010","2012","2013","all"),default="all")
    args=parser.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    functions={"2010":bates2010,"2012":almeida2012,"2013":almeida2013}
    for group,function in functions.items():
        if args.group in (group,"all"):
            result=function()
            (ROOT/f"summary_{group}.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":main()
