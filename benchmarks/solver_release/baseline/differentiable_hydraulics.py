"""Differentiable closed-wall 2D local-inertial hydraulics, CPU float64.

Fixed steps differentiate a declared discrete trajectory, not an adaptive controller.
Rainfall and capacity are depth rates (m/s), face q is m2/s, volumes are m3.
The sink removes water after routing and is a local abstraction, not a pipe model.
Hard min/max and donor switches remain piecewise differentiable. No smoothing,
gradient scrubbing, or hidden water film is used.
"""
from dataclasses import dataclass
import math
from typing import List

import torch
import torch.nn.functional as F

from hydraulic_1d import G, flux


@dataclass
class DifferentiableRun:
    depth: torch.Tensor
    flow_x: torch.Tensor
    flow_y: torch.Tensor
    history: torch.Tensor
    times: List[float]
    loss: torch.Tensor
    budget: list


def _field(value, like, name):
    value = torch.as_tensor(value, dtype=torch.float64, device="cpu")
    if value.ndim == 0:
        value = value.expand_as(like)
    if value.shape != like.shape or not bool(torch.isfinite(value).all()) or bool((value < 0).any()):
        raise ValueError(name + " must be a finite nonnegative scalar or field with the terrain shape")
    return value


def simulate(bed, initial=None, cell_size=5., duration=10., dt=.1,
             capacity=0., source=0., n=.03, scheme="bates", theta=1.,
             cfl=.7, truncate_every=None):
    """Integrate a fixed-step event and its mean post-step squared-depth loss.

    source is a scalar/field or a callable of midpoint time, returning m/s.
    Capacity is a time-constant scalar/field of maximum removal rates in m/s.
    The last step is shortened exactly to duration. CFL violations are rejected,
    not repaired by changing the timestep inside a differentiated experiment.
    truncate_every deliberately detaches hydraulic states between chunks; the
    forward result and complete-event objective are unchanged, but its gradient
    omits earlier state dependencies. The default preserves every dependency.
    """
    if (not all(math.isfinite(v) for v in (cell_size, duration, dt, cfl, theta))
            or min(cell_size, duration, dt) <= 0 or not 0 < cfl <= 1):
        raise ValueError("Require positive finite geometry, time controls and 0 < CFL <= 1")
    if scheme not in ("bates", "centered", "upwind") or not 0 <= theta <= 1:
        raise ValueError("Invalid inertial scheme or theta")
    if truncate_every is not None and (isinstance(truncate_every, bool)
            or not isinstance(truncate_every, int) or truncate_every < 1):
        raise ValueError("truncate_every must be a positive integer or None")
    count = math.ceil(duration / dt)
    if count > 100000:
        raise ValueError("Fixed-step event exceeds the 100000-step limit")
    z = torch.as_tensor(bed, dtype=torch.float64, device="cpu")
    if z.ndim != 2 or z.numel() == 0 or not bool(torch.isfinite(z).all()):
        raise ValueError("Require a finite nonempty 2D terrain")
    h = torch.zeros_like(z) if initial is None else _field(initial, z, "Initial depth").clone()
    c = _field(capacity, z, "Drainage capacity")
    roughness = torch.as_tensor(n, dtype=torch.float64, device="cpu")
    if roughness.ndim != 0 or not bool(torch.isfinite(roughness)) or float(roughness.detach()) < 0:
        raise ValueError("Roughness must be a finite nonnegative scalar")
    ny, nx = z.shape
    qx, qy = z.new_zeros((ny, nx+1)), z.new_zeros((ny+1, nx))
    area = cell_size**2
    initial_volume = float(h.detach().sum()) * area
    rain_total = drain_total = correction_total = 0.
    loss = h.sum() * 0.
    history, times, budget = [h], [0.], []
    for k in range(count):
        start, end = k*dt, min((k+1)*dt, duration)
        # ceil(duration/dt) can round an exact multiple upward. Never
        # evaluate source/flux/division on a zero-length tail interval.
        if start >= duration:
            break
        step = end-start
        rain = _field(source((start+end)/2) if callable(source) else source, z, "Rainfall")
        available = h + step*rain
        bound = float(available.detach().max())
        courant = step*math.sqrt(2*G*bound)/cell_size
        if courant > cfl+1e-12:
            raise ValueError("Fixed timestep exceeds the 2D gravity-wave CFL limit")
        eta = z+available
        # Evaluate complete face arrays so centered/upwind histories see the
        # actual zero wall discharges, rather than duplicating an interior q.
        el = torch.cat((eta[:,:1],eta),dim=1)
        er = torch.cat((eta,eta[:,-1:]),dim=1)
        zl = torch.cat((z[:,:1],z),dim=1)
        zr = torch.cat((z,z[:,-1:]),dim=1)
        eb = torch.cat((eta[:1],eta),dim=0)
        et = torch.cat((eta,eta[-1:]),dim=0)
        zb = torch.cat((z[:1],z),dim=0)
        zt = torch.cat((z,z[-1:]),dim=0)
        full_x = flux(el,er,zl,zr,qx,cell_size,step,roughness,scheme,theta)
        full_y = flux(eb.T,et.T,zb.T,zt.T,qy.T,cell_size,step,roughness,scheme,theta).T
        # Close walls without in-place changes to autograd intermediates.
        px, py = F.pad(full_x[:,1:-1],(1,1)), F.pad(full_y[1:-1],(0,0,1,1))
        outgoing = (px[:,1:].clamp_min(0)+(-px[:,:-1]).clamp_min(0)
                    +py[1:].clamp_min(0)+(-py[:-1]).clamp_min(0))/cell_size
        factors = (available/step/torch.where(outgoing>0, outgoing, torch.ones_like(outgoing))).clamp(max=1)
        ones_x, ones_y = z.new_ones((ny,1)), z.new_ones((1,nx))
        donor_x = torch.where(px>=0, torch.cat((ones_x,factors),1), torch.cat((factors,ones_x),1))
        donor_y = torch.where(py>=0, torch.cat((ones_y,factors),0), torch.cat((factors,ones_y),0))
        qx, qy = px*donor_x, py*donor_y
        routed = available-step/cell_size*(qx.diff(dim=1)+qy.diff(dim=0))
        if not bool(torch.isfinite(routed).all()) or float(routed.detach().min()) < -1e-12:
            raise RuntimeError("Nonfinite or negative routed state")
        correction = float((-routed).clamp_min(0).detach().sum())*area
        routed = routed.clamp_min(0)
        removed = torch.minimum(step*c, routed)
        h = routed-removed
        post_cfl = step*math.sqrt(2*G*float(h.detach().max()))/cell_size
        if post_cfl > cfl+1e-12:
            raise ValueError("Routed depth exceeds the fixed-step CFL limit")
        if not bool(torch.isfinite(h).all()):
            raise RuntimeError("Nonfinite drained state")
        loss = loss + step/duration*h.square().mean()
        history.append(h)
        times.append(end)
        rain_total += step*float(rain.detach().sum())*area
        drain_total += float(removed.detach().sum())*area
        correction_total += correction
        volume = float(h.detach().sum())*area
        residual = volume-initial_volume-rain_total+drain_total-correction_total
        scale = max(1., initial_volume, volume, rain_total, drain_total)
        if abs(residual) > 1e-10*scale:
            raise RuntimeError("Closed-domain rainfall/drainage water ledger failed")
        budget.append(dict(time_s=end, dt_s=step, volume_m3=volume,
            rainfall_m3=rain_total, drained_m3=drain_total,
            roundoff_added_m3=correction_total, residual_m3=residual,
            max_cfl=max(courant,post_cfl), min_depth_m=float(h.detach().min()),
            limited_faces=int((donor_x<1).sum()+(donor_y<1).sum()),
            water_limited_cells=int((step*c>routed).sum())))
        if truncate_every is not None and (k+1)%truncate_every==0 and k+1<count:
            h, qx, qy = h.detach(), qx.detach(), qy.detach()
    return DifferentiableRun(h,qx,qy,torch.stack(history),times,loss,budget)
