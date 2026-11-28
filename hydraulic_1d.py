"""Terrain-capable CPU float64 local-inertial solver with conservative face exchange."""
from dataclasses import dataclass
import math
from time import perf_counter

import torch

G = 9.81


@dataclass
class Run:
    depth: torch.Tensor
    flow: torch.Tensor
    snapshots: dict
    budget: list
    runtime_s: float
    converged: bool = False


def flux(eta_left, eta_right, bed_left, bed_right, old, distance, dt, n,
         scheme="bates", theta=1.0):
    """Bates (2010), or de Almeida (2012) Eqs. 35–36 and 40."""
    hf = (torch.maximum(eta_left, eta_right) - torch.maximum(bed_left, bed_right)).clamp_min(0)
    slope = (eta_right - eta_left) / distance
    if scheme == "diffusive":
        # Linearize below a 1 micrometre head difference. The same
        # scale is used in the diffusion timestep bound below.
        scale = torch.maximum(slope.abs(), torch.as_tensor(1e-6 / distance, dtype=slope.dtype))
        return -hf.pow(5/3) * slope / (n * scale.sqrt())
    history = old
    if scheme in ("centered", "upwind"):
        minus = torch.cat((old[..., :1], old[..., :-1]), dim=-1)
        plus = torch.cat((old[..., 1:], old[..., -1:]), dim=-1)
        neighbour = (minus + plus) / 2 if scheme == "centered" else torch.where(old >= 0, minus, plus)
        history = theta * old + (1-theta) * neighbour
    wet = hf > 0
    friction = G * n*n * dt * old.abs()
    power = torch.where(wet & (friction != 0), hf.pow(7/3), 1.0)
    return torch.where(wet, (history-G*hf*dt*slope) / (1+friction/power), 0.0)


def donor_limit(h, q, dt, dx):
    outgoing = q[1:].clamp_min(0) + (-q[:-1]).clamp_min(0)
    factor = (h*dx/dt / torch.where(outgoing > 0, outgoing, 1.)).clamp(max=1.)
    one = h.new_ones(1)
    donor = torch.where(q >= 0, torch.cat((one, factor)), torch.cat((factor, one)))
    return q * donor


@torch.no_grad()
def simulate(bed, dx, n, duration, left_stage=None, right_stage=None,
             left_discharge=None, initial=None, initial_flow=None, scheme="bates",
             theta=1.0, cfl=.7, output_times=(), max_dt=30., steady_tolerance=None):
    """Stage functions use absolute elevation at exterior faces; q is per unit width.

    Boundaries without a condition are closed. The midpoint stage is imposed
    through a half-cell gradient. No numerical wet threshold removes storage.
    A 1e-12 m negative roundoff allowance is audited in the budget.
    """
    if scheme not in ("bates","centered","upwind","diffusive"):
        raise ValueError("Unknown flux scheme")
    if not (all(math.isfinite(v) for v in (dx,n,duration,cfl,theta,max_dt))
            and dx > 0 and n > 0 and duration > 0 and 0 < cfl <= 1 and 0 <= theta <= 1 and max_dt > 0):
        raise ValueError("Invalid geometry, roughness, duration or scheme controls")
    z = torch.as_tensor(bed, dtype=torch.float64)
    if z.ndim != 1 or len(z) < 1 or not torch.isfinite(z).all():
        raise ValueError("Bed must be a finite 1D sequence")
    h = torch.zeros_like(z) if initial is None else torch.as_tensor(initial, dtype=z.dtype).clone()
    if h.shape != z.shape or not torch.isfinite(h).all() or torch.any(h < 0):
        raise ValueError("Invalid initial depth")
    q = z.new_full((len(z)+1,), float(initial_flow or 0))
    # Linear extrapolation gives bed elevations at the actual boundary faces.
    zb_left = (1.5*z[0]-.5*z[1]).item() if len(z)>1 else z[0].item()
    zb_right = (1.5*z[-1]-.5*z[-2]).item() if len(z)>1 else z[-1].item()
    zl, zr = torch.cat((z.new_tensor([zb_left]),z)), torch.cat((z,z.new_tensor([zb_right])))
    distances = z.new_full((len(z)+1,),dx)
    distances[[0,-1]] = dx/2
    events = sorted(set([float(t) for t in output_times if 0<t<=duration]+[duration]))
    saved = {0.:h.clone()}
    volume0 = h.sum().item()*dx
    cumulative = corrections = time = 0.
    budget = []
    started=perf_counter()
    stable_for=0.
    while time < duration:
        target = next(t for t in events if t > time)
        stage0 = left_stage(time) if left_stage else z[0].item()
        stage1 = right_stage(time) if right_stage else z[-1].item()
        maxh = max(h.max().item(),stage0-zb_left, stage1-zb_right,0.)
        dt = min(max_dt, target-time, cfl*dx/math.sqrt(G*maxh) if maxh else 1.)
        # Sample end and midpoint to bound a smooth prescribed boundary.
        boundary_max=max(maxh,0.,
            (left_stage(time+dt)-zb_left) if left_stage else 0.,
            (left_stage(time+dt/2)-zb_left) if left_stage else 0.,
            (right_stage(time+dt)-zb_right) if right_stage else 0.,
            (right_stage(time+dt/2)-zb_right) if right_stage else 0.)
        if boundary_max: dt=min(dt,cfl*dx/math.sqrt(G*boundary_max))
        eta=z+h
        el = left_stage(time+dt/2) if left_stage else eta[0].item()
        er = right_stage(time+dt/2) if right_stage else eta[-1].item()
        eta_l,eta_r = torch.cat((z.new_tensor([max(el,zb_left)]),eta)), torch.cat((eta,z.new_tensor([max(er,zb_right)])))
        if scheme == "diffusive":
            # Storage-cell diffusion stability: dx²/(4 max D), D=h_f^(5/3)/(2n sqrt(|S|)).
            hf=(torch.maximum(eta_l,eta_r)-torch.maximum(zl,zr)).clamp_min(0)
            slope=torch.maximum(((eta_r-eta_l)/distances).abs(), 1e-6/distances)
            diffusion=hf.pow(5/3)/(2*n*slope.sqrt())
            dmax=diffusion.max().item()
            if dmax: dt=min(dt,cfl*dx*dx/(4*dmax))
            el = left_stage(time+dt/2) if left_stage else eta[0].item()
            er = right_stage(time+dt/2) if right_stage else eta[-1].item()
            eta_l[0],eta_r[-1]=max(el,zb_left),max(er,zb_right)
        proposed=flux(eta_l,eta_r,zl,zr,q,distances,dt,n,scheme,theta)
        if left_stage is None: proposed[0]=0.
        if right_stage is None: proposed[-1]=0.
        if left_discharge is not None: proposed[0]=float(left_discharge)
        q_new=donor_limit(h,proposed,dt,dx)
        next_h=h-dt/dx*q_new.diff()
        if not torch.isfinite(next_h).all() or not torch.isfinite(q_new).all():
            raise RuntimeError(f"Nonfinite state at t={time:g}")
        if next_h.min() < -1e-12:
            raise RuntimeError(f"Negative depth {next_h.min().item():g} at t={time:g}")
        correction=(-next_h).clamp_min(0).sum().item()*dx
        next_h=next_h.clamp_min(0)
        rate=(next_h-h).abs().max().item()/dt
        q_change=(q_new-q).abs().max().item()/dt
        h,q=next_h,q_new
        cumulative+=dt*(q[0]-q[-1]).item()
        corrections+=correction
        new_time=time+dt
        time=target if abs(new_time-target)<1e-10 else new_time
        volume=h.sum().item()*dx
        budget.append(dict(time_s=time,dt_s=dt,storage_m2=volume,net_inflow_m2=cumulative,
            residual_m2=volume-volume0-cumulative,roundoff_m2=corrections,
            cfl=dt*math.sqrt(G*boundary_max)/dx,
            min_depth_m=h.min().item(),max_depth_m=h.max().item(),
            limited_faces=(proposed!=q).sum().item(), max_dh_dt=rate,max_dq_dt=q_change))
        if time==target:saved[time]=h.clone()
        if abs(volume-volume0-cumulative)>1e-9*max(1.,volume0,volume,abs(cumulative)):
            raise RuntimeError("Mass balance tolerance exceeded")
        if steady_tolerance is not None:
            stable_for=stable_for+dt if max(rate,q_change)<steady_tolerance else 0.
            if stable_for>100:
                saved[time]=h.clone()
                return Run(h,q,saved,budget,perf_counter()-started,True)
        if len(budget)>2000000:raise RuntimeError("Step budget exceeded")
    return Run(h,q,saved,budget,perf_counter()-started)
