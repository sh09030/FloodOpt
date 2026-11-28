"""Audit saved runs and write cross-paper plots and an implementation assessment."""
import csv
import json
from pathlib import Path

import numpy as np

from two_cell_verification import write_csv

BASE=Path(__file__).parent/"benchmarks"
ROOT=BASE/"paper_results"


def profile(name):
    with (ROOT/name/"profile.csv").open() as f:
        r=list(csv.DictReader(f))
    return {key:np.array([float(a[key]) for a in r]) for key in r[0] if key!="reference_depth_m" or r[0][key]!=""}


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    import platform
    import torch
    (BASE/"environment.json").write_text(json.dumps({
        "python":platform.python_version(),"torch":torch.__version__,
        "numpy":np.__version__,"platform":platform.platform(),
        "precision":"CPU float64"
    },indent=2)+"\n")
    allrows=[]
    for year in ("2010","2012","2013"):
        summaries=[]
        for folder in sorted(ROOT.glob(f"{year}_*")):
            m=json.loads((folder/"metrics.json").read_text())
            a=profile(folder.name)
            surface=a["bed_m"]+a["numerical_depth_m"]
            wet=a["numerical_depth_m"]>=.001
            # For these advancing waves the reference free surface is nonincreasing.
            if "velocity_m_s" in m:
                slopes=np.diff(surface)
                adjacent=wet[1:]&wet[:-1]
                m["positive_surface_increments_above_1mm"]=int(np.count_nonzero((slopes>1e-3)&adjacent))
                m["surface_total_variation_m"]=float(np.sum(abs(np.diff(surface[wet])))) if wet.any() else 0.
            if "depth_offset_m" in m:
                assert m["steady_converged"],f"{folder.name} did not reach its steady criterion"
            assert m["min_depth_m"]>=0
            assert m["max_cfl"]<=.7+1e-10
            assert m["roundoff_m2"]<1e-8
            m["run"]=folder.name
            (folder/"metrics.json").write_text(json.dumps(m,indent=2)+"\n")
            summaries.append(m)
        (ROOT/f"summary_{year}.json").write_text(json.dumps(summaries,indent=2)+"\n")
        allrows+=summaries
    keys=sorted({key for r in allrows for key in r})
    write_csv(BASE/"all_runs.csv",[{key:r.get(key,"") for key in keys} for r in allrows])

    fig,axes=plt.subplots(1,2,figsize=(11,4),layout="constrained")
    for case,lengths,offsets,ax in [(1,(1000,500,250,125,62.5),(0.,.36),axes[0]),
                                  (2,(5000,1000,250),(-.16,0.,.47),axes[1])]:
        for offset in offsets:
            rows=[next(r for r in allrows if r["run"]==f"2013_test{case}_L{length:g}_offset{offset:g}") for length in lengths]
            ax.plot(lengths,[r["max_abs_error_m"]*100 for r in rows],"o-",label=f"Depth offset {offset:g} m")
        ax.set(xlabel="Channel length (m)",ylabel="Maximum depth error (cm)",title=f"2013 steady Test {case}",xscale="log")
        ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.savefig(BASE/"steady_applicability.png",dpi=180);plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(11,4),layout="constrained")
    published={3:[529,134,29,10],4:[340.8,112,32.7,12.4]}
    for number,ax in zip((3,4),axes):
        rows=[next(r for r in allrows if r["run"]==f"2013_test{number}_n{n:g}") for n in (.005,.01,.02,.03)]
        ax.plot([r["velocity_m_s"] for r in rows],[-r["front_offset_m"] for r in rows],"o-",label="FloodOpt 1 mm front")
        ax.plot([r["velocity_m_s"] for r in rows],published[number],"s--",label="Published front error")
        ax.set(xlabel="Reference velocity (m/s)",ylabel="Front lag (m)",title=f"2013 wave Test {number}")
        ax.grid(alpha=.2);ax.legend()
    fig.savefig(BASE/"wave_front_comparison_2013.png",dpi=180);plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(11,4),layout="constrained")
    for n,ax in zip((.03,.01),axes):
        for scheme,theta in (("bates",1.),("centered",.9),("centered",.8),("upwind",.9),("upwind",.8)):
            a=profile(f"2012_test2_n{n:g}_{scheme}_{theta:g}")
            wet=a["numerical_depth_m"]>=.001
            ax.plot(a["x_m"][wet],(a["bed_m"]+a["numerical_depth_m"])[wet],label=f"{scheme} θ={theta:g}")
        wet=a["reference_depth_m"]>0
        ax.plot(a["x_m"][wet],(a["bed_m"]+a["reference_depth_m"])[wet],"k--",label="Reference")
        ax.set(xlabel="Distance (m)",ylabel="Surface elevation (m)",title=f"2012 sloping Test 2, n={n:g}")
        ax.grid(alpha=.2);ax.legend(fontsize=7)
    fig.savefig(BASE/"scheme_comparison_2012.png",dpi=180);plt.close(fig)

    with (ROOT/"2010_test3_n0.03"/"budget.csv").open() as f:r=list(csv.DictReader(f))
    peak=max(r,key=lambda a:float(a["storage_m2"]))
    last=r[-1]
    with (ROOT/"2010_test3_diffusive"/"profile.csv").open() as f:diff=np.array([float(a["numerical_depth_m"]) for a in csv.DictReader(f)])
    inert=profile("2010_test3_n0.03")["numerical_depth_m"]
    rmsd=float(np.sqrt(np.mean((inert-diff)**2)))
    text=f"""# Hydraulic solver implementation assessment

## Executed work

- 18 Bates Test 1 resolution/CFL runs, covering 5, 10, 25, 50, 100 and 200 m with CFL 0.7, 0.4, 0.2.
- {len([r for r in allrows if r['run'].startswith('2010')])} Bates 2010 idealized runs: roughness/grid experiments, sloping waves, advance/recession and three baseline diffusive comparisons.
- {len([r for r in allrows if r['run'].startswith('2012')])} de Almeida 2012 idealized runs: both roughness settings for both wave tests, each with Bates, q-centered 0.9/0.8 and q-upwind 0.9/0.8.
- {len([r for r in allrows if r['run'].startswith('2013')])} de Almeida & Bates 2013 runs: ten Gaussian steady channel cases, nine sinusoidal steady cases, four horizontal waves and four adverse-slope waves.
- 2D terrain-rest, rotation symmetry, closed storage, source accounting and two 32×240-cell plane-wave checks.

## Main findings

At CFL 0.7, Test 1 full-domain RMSE is 0.07316, 0.06556, 0.04374, 0.01781, 0.04793 and 0.10441 m at 5, 10, 25, 50, 100 and 200 m respectively. Smaller CFL targets change these errors much less than grid changes. Error against the Hunter full-equation reference is nonmonotone. These measurements do not establish a convergence order. Model-form and discretization errors can offset each other at a particular grid.

The 200 m run leaves a downstream depth around 1e-75 m. The previous exact-zero test wrongly classified such a negligible trace as an exhausted buffer. The diagnostic now uses the documented 1 mm reporting threshold and exports the downstream depth.

The 50 m sloping Bates Test 2 RMSE is 0.10845 m, compared with 0.11 m in Bates Table 1. The diffusive baseline RMSE is recorded in paper_results/2010_test2_diffusive/metrics.json against the same reference. The diffusive implementation linearizes its flux below a 1e-6 m head difference, using the same gradient scale in its conservative diffusion timestep; these FloodOpt regularization choices differ from a verified copy of the historical code.

For the n=0.03 sinusoidal case, maximum storage occurs at t={float(peak['time_s']):.2f} s; storage declines from {float(peak['storage_m2']):.3f} to {float(last['storage_m2']):.3f} m² per metre width by 7200 s. Final RMS difference between the inertial and diffusive profiles is {rmsd:.5f} m. This checks recession and cross-scheme differences. There is no analytical error measure for this tidal test.

The 2012 idealized comparisons use the published n, u, dx, times and theta settings with an independent 1D strip implementation. The additional 2D q-centered runs reproduce the published 32×240 square-cell arrangement and remain uniform across rows. The paper's Roe finite-volume model is not implemented here. Severe low-friction oscillations in the published Bates sloping run were not reproduced by this boundary/limiting implementation. See positive surface-increment counts, limiter counts and profiles before drawing a conclusion about comparative stability. A closer q-upwind fit is not proof of a more accurate solution to the local-inertial PDE; the paper identifies a persistent extra term in that scheme.

All 19 steady 2013 runs met the measured stopping criterion, with max depth/flow rates below 1e-7 for at least 100 simulated seconds. The 1 km near-critical case gives mean/max depth differences 1.99/3.62 cm; the 62.5 m case gives 7.57/15.37 cm. Published values are approximately 1.9/3.5 cm and 7.5/15.3 cm. At L=250 m with the sinusoidal depth reduced by 0.16 m, maximum difference is 15.05 cm, close to the paper's 15 cm.

The 2013 horizontal wave-front lags, from highest to lowest velocity, are 526.5, 133.96, 30.73 and 11.26 m, against reported 529, 134, 29 and 10 m. The adverse-slope lags are 329.5, 111.96, 32.73 and 15.26 m, against 340.8, 112.0, 32.7 and 12.4 m. Front thresholds and approximate input velocities affect these comparisons.

## Numerical choices and limitations

- The stage boundary is at the exterior face and uses a half-cell pressure gradient and midpoint-in-time stage. These settings were not fully specified for all historical runs.
- 2013 velocities are reconstructed by holding n²u³ constant and anchoring n=0.005, u=0.95 m/s. The paper lists approximate velocities. The adverse slope is 0.001, inferred from the line rising 4 m over 4000 m in Fig. 10 and consistent with the related 2012 test; the 2013 prose does not explicitly specify its value.
- Steady beds are integrated by high-resolution trapezoid quadrature, with spacing <=0.05 m. Moving-wave reference profiles use transformed-depth RK4. Halving its step from 0.25 to 0.125 m changes depth by less than 4e-6 m in these runs.
- The 1D core uses a fixed maximum step of 30 s (5 s in steady tests), a 1 s dry start and 1e-12 m roundoff allowance. Inlet/outlet exchange and any correction are recorded.
- The donor limiter is an additional FloodOpt positivity safeguard. Its activity is reported. It can affect comparisons of stability at very low depths.
- The 2D timestep includes a sqrt(2) safety reduction and the friction update treats the directions independently. Two-dimensional urban-field calibration and a comparison against a full dynamic 2D reference remain outstanding.
- Runtime is a single local CPU measurement for stepping, excluding file export and plotting. It is not a published hardware speedup reproduction.

## Reproduce

From FloodOpt:
python -m unittest test_hydraulic_solver -v
python convergence_study.py
python paper_benchmarks.py --group all
python grid_benchmarks.py
python summarize_benchmarks.py

Use .venv/bin/python for the configured environment. All outputs are inside benchmarks/. The original two-cell scripts remain available.

## Pending original-data comparisons

Bates Test 4 is Greenfields, Glasgow, with a manually processed 2 m terrain/building grid and event forcing. de Almeida 2012 Test 3 is North Greenwich, London, with a 2 m processed terrain/building grid and multiple HR Wallingford overtopping/failure hydrographs. Those original inputs and reference fields are absent from the local Papers folder and were not located in the checked public sources. Synthetic 2D tests cannot establish reproduction of either urban result. The exact processed DEMs, source positions, hydrographs, boundary flags and reference depth fields are required to finish that portion.

Sources and extracted settings are indexed in implementation/SOURCES.md. Every run's metrics.json and budget.csv provide its actual numerical results.
"""
    (BASE/"HYDRAULIC_IMPLEMENTATION_REPORT.md").write_text(text)
    print(f"Audited {len(allrows)} paper runs and wrote combined report and plots.")


if __name__=="__main__":main()
