#!/usr/bin/env python3
"""FloodOpt: two-cell Bates-style local-inertial verification (Python >=3.9).

Run: python3 two_cell_verification.py [--backend auto|torch|python] [--out results]
The CLI defaults to CPU torch.float64. The Python backend and SVG export
use only the standard library.

q is unit-width discharge [m^2/s], positive A -> B; Q = dy*q [m^3/s].
h and bed z are cell-centred [m]; q is at the shared face. All outer fluxes
are identically zero. This is a two-cell teaching model, not a 2D solver,
not the de Almeida (2012) enhanced scheme, and not a gradient validation.

Bates, Horritt & Fewtrell (2010), doi:10.1016/j.jhydrol.2010.03.027,
Eq. 11 (semi-implicit friction) and Eqs. 12-14 (CFL guidance).
"""
import argparse
import csv
import html
import importlib.util
import json
import math
from pathlib import Path
import platform
import sys

DX = DY = 5.0                     # centre spacing and face width [m]
AREA = DX * DY                    # horizontal cell area [m^2]
G = 9.81                         # gravity [m/s^2]
MANNING_N = 0.03                  # [s/m^(1/3)]
CFL_LIMIT = 0.7                   # safety threshold, not a stability proof
VOLUME_ATOL = 1e-12               # [m^3], float64 small-domain tolerance
VOLUME_RTOL = 1e-12               # dimensionless, independently required
EQUILIBRIUM_ATOL = 1e-14          # depth [m] / unit-width discharge [m^2/s]


def require(condition, message):
    """Assertion that remains active even under python -O."""
    if not condition:
        raise AssertionError(message)


def select_backend(requested):
    if requested not in ('auto', 'torch', 'python'):
        raise ValueError('backend must be auto, torch or python')
    available = importlib.util.find_spec('torch') is not None
    if requested == 'torch' and not available:
        raise RuntimeError('PyTorch unavailable. Install torch or select --backend python.')
    return 'torch' if requested != 'python' and available else 'python'


def simulate(dt, initial=(0.30, 0.10), duration=10.0, backend='auto'):
    """Return scalar histories; never clip depths, limit flux or adapt dt.

    Both backends use the same arithmetic. The torch path advances float64
    tensors; conversion to Python happens only when recording diagnostics.
    Wet-only experiment: nonpositive face depths are rejected, not regularized.
    Flux is updated before depth. Stored q at t=0 is the zero initial value;
    later q values are the step flux used to advance depth to that record time.
    """
    if (not math.isfinite(dt) or dt <= 0 or not math.isfinite(duration)
            or duration <= 0 or len(initial) != 2
            or any(not math.isfinite(x) or x <= 0 for x in initial)):
        raise ValueError('Require positive finite dt, duration and two wet initial depths')
    steps = round(duration / dt)
    if steps < 1 or not math.isclose(steps * dt, duration, rel_tol=0, abs_tol=1e-10):
        raise ValueError('duration must be an integer multiple of dt')
    backend = select_backend(backend)
    maximum = max
    if backend == 'torch':
        import torch
        h = torch.tensor(initial, dtype=torch.float64, device='cpu')
        q = torch.tensor(0.0, dtype=torch.float64, device='cpu')
        maximum = torch.maximum
    else:
        h, q = list(initial), 0.0
    # Flat bed z_A=z_B=0: eta=h and h_f=max(eta)-max(z)=max(h).
    result = dict(time=[], h=[], q=[], volume=[], cfl=[], backend=backend)
    for k in range(steps + 1):
        hs, qs = [float(x) for x in h], float(q)
        if not all(math.isfinite(x) for x in hs + [qs]):
            raise FloatingPointError('Nonfinite hydraulic state')
        require(min(hs) > 0, f'Nonpositive depth at step {k} (dt={dt} s)')
        cfl = dt * math.sqrt(G * max(hs)) / DX
        if cfl > CFL_LIMIT:
            raise ValueError(f'CFL {cfl:.6g} exceeds safety threshold {CFL_LIMIT}')
        result['time'].append(k * dt)
        result['h'].append(hs)
        result['q'].append(qs)
        result['volume'].append(AREA * sum(hs))
        result['cfl'].append(cfl)
        if k == steps:
            break
        hf = maximum(h[0], h[1])
        slope = (h[1] - h[0]) / DX
        # |q_old| keeps resistance nonnegative when flow reverses.
        # g*n^2*dt*|q|/hf^(7/3) is dimensionless.
        q = (q - G * hf * dt * slope) / (
            1.0 + G * MANNING_N**2 * dt * abs(q) / hf**(7.0 / 3.0))
        # The SAME internal Q leaves A and enters B, preserving total volume.
        dh = dt * (DY * q) / AREA
        if backend == 'torch':
            h = torch.stack((h[0] - dh, h[1] + dh))
        else:
            h = [h[0] - dh, h[1] + dh]
    return result


def summarize(run, case, dt, reference):
    v0 = run['volume'][0]
    absolute = max(abs(v-v0) for v in run['volume'])
    relative = absolute / abs(v0)
    require(absolute <= VOLUME_ATOL, f'{case} dt={dt}: absolute volume error')
    require(relative <= VOLUME_RTOL, f'{case} dt={dt}: relative volume error')
    depth_drift = max(abs(h[i]-run['h'][0][i]) for h in run['h'] for i in (0,1))
    qmax = max(abs(q) for q in run['q'])
    if case == 'equilibrium':
        require(depth_drift <= EQUILIBRIUM_ATOL, 'Equilibrium depth changed')
        require(qmax <= EQUILIBRIUM_ATOL, 'Equilibrium discharge changed')
    # Common-time trajectory comparison: no interpolation needed (nested grids).
    stride = round(dt / 0.05)
    diffs = [[abs(h[i]-reference['h'][k*stride][i]) for i in (0,1)]
             for k,h in enumerate(run['h'])]
    return dict(case=case, dt_s=dt, steps=len(run['time'])-1,
                h_A_final_m=run['h'][-1][0], h_B_final_m=run['h'][-1][1],
                endpoint_A_abs_diff_vs_dt005_m=diffs[-1][0],
                endpoint_B_abs_diff_vs_dt005_m=diffs[-1][1],
                max_common_time_depth_diff_vs_dt005_m=max(max(d) for d in diffs),
                initial_volume_m3=v0, max_abs_volume_error_m3=absolute,
                max_rel_volume_error=relative, min_depth_m=min(min(h) for h in run['h']),
                max_cfl=max(run['cfl']), max_depth_change_m=depth_drift,
                max_abs_q_m2s=qmax, checks='PASS')


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plot_svg(path, title, panels):
    """Dependency-free vector plots; series=(label, time, values, colour, dash)."""
    width, height, panel_h = 1000, 80+270*len(panels), 270
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<g font-family="Arial,sans-serif" font-size="13" fill="#243247">',
           f'<text x="75" y="30" font-size="22" font-weight="bold">{html.escape(title)}</text>']
    for j, (ylabel, series, bounds) in enumerate(panels):
        left, top, pw, ph = 85, 65+j*panel_h, 670, 195
        lo, hi = bounds
        def point(t, y):
            return left+pw*t/10, top+ph*(hi-y)/(hi-lo)
        for k in range(5):
            y = lo+(hi-lo)*k/4
            _, py = point(0,y)
            svg += [f'<path d="M {left} {py} h {pw}" stroke="#e2e8f0"/>',
                    f'<text x="{left-10}" y="{py+4}" text-anchor="end">{y:.3g}</text>']
        for t in range(0,11,2):
            px, _ = point(t,lo)
            svg.append(f'<text x="{px}" y="{top+ph+20}" text-anchor="middle">{t}</text>')
        svg += [f'<text x="{left}" y="{top-10}" font-weight="bold">{html.escape(ylabel)}</text>',
                f'<text x="{left+pw/2}" y="{top+ph+43}" text-anchor="middle">Time (s)</text>']
        for k,(label,ts,ys,colour,dash) in enumerate(series):
            pts = ' '.join(f'{x:.3f},{y:.3f}' for x,y in (point(t,v) for t,v in zip(ts,ys)))
            attr = f' stroke-dasharray="{dash}"' if dash else ''
            svg += [f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="2"{attr}/>',
                    f'<path d="M 780 {top+20*k} h 25" stroke="{colour}" stroke-width="2"{attr}/>',
                    f'<text x="813" y="{top+20*k+4}">{html.escape(label)}</text>']
    svg += ['</g></svg>']
    path.write_text('\n'.join(svg), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--backend', choices=('auto','torch','python'), default='torch')
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent / 'results')
    args = parser.parse_args()
    backend = select_backend(args.backend)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    print(f'Backend: {backend}; Python {platform.python_version()}; double precision')
    if backend == 'python':
        print('DISCLOSURE: scalar Python run, not an executed PyTorch verification.')
    runs, rows = {}, []
    for case, initial in (('unequal',(0.30,0.10)), ('equilibrium',(0.20,0.20))):
        for dt in (0.2,0.1,0.05):
            runs[case,dt] = simulate(dt, initial, backend=backend)
        for dt in (0.2,0.1,0.05):
            r = runs[case,dt]
            rows.append(summarize(r,case,dt,runs[case,0.05]))
            write_csv(out / f'{case}_dt_{dt:.2f}.csv',
                      [dict(time_s=t,h_A_m=h[0],h_B_m=h[1],q_m2s=q,Q_m3s=DY*q,
                            volume_m3=v,volume_error_m3=v-r['volume'][0],cfl=c)
                       for t,h,q,v,c in zip(r['time'],r['h'],r['q'],r['volume'],r['cfl'])])
    write_csv(out/'summary.csv',rows)
    colours = ('#b45309','#0f766e','#2563eb')
    styles = ('8 4','4 3','')
    panels = []
    for i, cell in enumerate(('A','B')):
        series = [(f'dt = {dt:g} s', runs['unequal',dt]['time'],
                   [h[i] for h in runs['unequal',dt]['h']], colour,dash)
                  for dt,colour,dash in zip((0.2,0.1,0.05),colours,styles)]
        panels.append((f'Cell {cell} depth (m)',series,(0.08,0.32)))
    plot_svg(out/'depth_sensitivity.svg','FloodOpt | Timestep sensitivity, closed two-cell model',panels)
    series = [(f'dt = {dt:g} s',runs['unequal',dt]['time'],runs['unequal',dt]['q'],c,d)
              for dt,c,d in zip((0.2,0.1,0.05),colours,styles)]
    volume_series = [(f'{case}, {dt:g}s', r['time'],
                      [1e15*(v-r['volume'][0]) for v in r['volume']],
                      colours[(0.2,0.1,0.05).index(dt)],'5 3' if case=='equilibrium' else '')
                     for (case,dt),r in runs.items()]
    plot_svg(out/'diagnostics.svg','FloodOpt | Discharge and conservation diagnostics',[
        ('Unequal-depth shared-face q (m²/s)',series,(-0.25,0.25)),
        ('Volume error (10⁻¹⁵ m³); all six runs',volume_series,(-10,10))])
    r = runs['equilibrium',0.05]
    plot_svg(out/'equilibrium.svg','FloodOpt | Flat-bed rest state (all timesteps identical)',[
        ('Water depth (m)', [('A',r['time'],[h[0] for h in r['h']],'#2563eb',''),
                             ('B (overlaps A)',r['time'],[h[1] for h in r['h']],'#b45309','6 4')],(0.19,0.21)),
        ('Unit-width discharge (m²/s)',[('q = 0',r['time'],r['q'],'#0f766e','')],(-0.001,0.001))])
    metadata = dict(backend=backend,dtype='float64',python=sys.version,platform=platform.platform(),
                    torch_version=None,dx_m=DX,dy_m=DY,g_m_s2=G,manning_n=MANNING_N,
                    duration_s=10,volume_atol_m3=VOLUME_ATOL,volume_rtol=VOLUME_RTOL,
                    cfl_limit=CFL_LIMIT,equilibrium_tolerance=EQUILIBRIUM_ATOL,
                    note='Finest timestep is a numerical comparison, not an exact reference.')
    if backend == 'torch':
        import torch
        metadata['torch_version'] = torch.__version__
    (out/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
    lines = ['case          dt     h_A(10s)     h_B(10s)   end |Δh_A|  end |Δh_B|    max |ΔV| m³   max rel ΔV   max CFL']
    for row in rows:
        lines.append(f"{row['case']:12s} {row['dt_s']:4.2f} {row['h_A_final_m']:12.9f} {row['h_B_final_m']:12.9f} "
                     f"{row['endpoint_A_abs_diff_vs_dt005_m']:11.3e} {row['endpoint_B_abs_diff_vs_dt005_m']:11.3e} "
                     f"{row['max_abs_volume_error_m3']:13.3e} "
                     f"{row['max_rel_volume_error']:12.3e} {row['max_cfl']:9.5f}")
    lines += ['All six runs: volume, positive depth and CFL checks PASS.',
              'All three equilibrium runs: unchanged depth and zero discharge PASS.',
              'No exact convergence rate or physical validation is established.']
    report = '\n'.join(lines)+'\n'
    print(report)
    (out/'console_output.txt').write_text(f'Backend: {backend}\n'+report)
    print(f'Artifacts: {out.resolve()}')

if __name__ == '__main__':
    main()
