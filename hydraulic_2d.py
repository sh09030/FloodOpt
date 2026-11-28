"""2D staggered-grid local-inertial flow. CPU float64, square cells, closed walls.

Friction is directionally decoupled as in the baseline Bates-style implementation.
A uniform prescribed left stage and nonnegative cell source rates are supported.
"""
from dataclasses import dataclass
import math

import torch

from hydraulic_1d import G, flux


@dataclass
class GridRun:
    depth: torch.Tensor
    flow_x: torch.Tensor
    flow_y: torch.Tensor
    budget: list


@torch.no_grad()
def simulate(bed, cell_size, n, duration, initial=None, left_stage=None,
             scheme="bates",theta=1.,cfl=.7,max_dt=30.,source=None):
    z=torch.as_tensor(bed,dtype=torch.float64)
    if z.ndim!=2 or z.numel()==0 or not torch.isfinite(z).all():
        raise ValueError("Require a finite 2D terrain")
    if (not all(math.isfinite(v) for v in (cell_size,n,duration,cfl,max_dt,theta))
            or cell_size<=0 or n<=0 or duration<=0 or max_dt<=0 or not 0<cfl<=1):
        raise ValueError("Invalid geometry, roughness, duration or CFL")
    if scheme not in ("bates","centered","upwind") or not 0<=theta<=1:
        raise ValueError("Invalid inertial scheme")
    ny,nx=z.shape
    h=torch.zeros_like(z) if initial is None else torch.as_tensor(initial,dtype=z.dtype).clone()
    if h.shape!=z.shape or torch.any(h<0) or not torch.isfinite(h).all():
        raise ValueError("Invalid initial water depth")
    qx=z.new_zeros((ny,nx+1)); qy=z.new_zeros((ny+1,nx))
    zleft=1.5*z[:,0]-.5*z[:,1] if nx>1 else z[:,0]
    zl=torch.cat((zleft[:,None],z),dim=1)
    zr=torch.cat((z,z[:,-1:]),dim=1)
    zb=torch.cat((z[:1],z),dim=0);zt=torch.cat((z,z[-1:]),dim=0)
    distance=z.new_full((ny,nx+1),cell_size);distance[:,0]=cell_size/2
    cell_area=cell_size**2
    initial_volume=h.sum().item()*cell_area
    time=net=supplied=0.
    logs=[]
    while time<duration:
        inlet=left_stage(time) if left_stage else 0.
        maxh=max(h.max().item(),float((inlet-zleft).clamp_min(0).max()) if left_stage else 0.)
        # sqrt(2) reduces the gravity-wave step for two active directions.
        dt=min(max_dt,duration-time,cfl*cell_size/math.sqrt(2*G*maxh) if maxh else 1.)
        src=torch.zeros_like(h) if source is None else torch.as_tensor(source(time+dt/2),dtype=z.dtype)
        if src.shape!=h.shape or not torch.isfinite(src).all() or torch.any(src<0):
            raise ValueError("Sources must be finite, nonnegative depth rates, shape (ny,nx)")
        for _ in range(8):
            stage_end=left_stage(time+dt) if left_stage else 0.
            stage_mid=left_stage(time+dt/2) if left_stage else 0.
            boundary=max(float((stage_end-zleft).clamp_min(0).max()),
                         float((stage_mid-zleft).clamp_min(0).max())) if left_stage else 0.
            bound=max((h+dt*src).max().item(),boundary)
            allowed=cfl*cell_size/math.sqrt(2*G*bound) if bound else dt
            if dt<=allowed*(1+1e-12):break
            dt=allowed
        else:raise RuntimeError("2D timestep bound did not settle")
        # Sources are sampled again at the actual midpoint after any reduction.
        src=torch.zeros_like(h) if source is None else torch.as_tensor(source(time+dt/2),dtype=z.dtype)
        if src.shape!=h.shape or not torch.isfinite(src).all() or torch.any(src<0):
            raise ValueError("Invalid source after timestep reduction")
        h_work=h+dt*src
        actual_bound=max(h_work.max().item(),boundary)
        if dt*math.sqrt(2*G*actual_bound)/cell_size>cfl+1e-10:
            raise RuntimeError("Source growth exceeds timestep bound")
        eta=z+h_work
        left=eta[:,0] if left_stage is None else torch.maximum(zleft,zleft.new_full(zleft.shape,left_stage(time+dt/2)))
        el=torch.cat((left[:,None],eta),dim=1);er=torch.cat((eta,eta[:,-1:]),dim=1)
        px=flux(el,er,zl,zr,qx,distance,dt,n,scheme,theta)
        eyb=torch.cat((eta[:1],eta),dim=0);eyt=torch.cat((eta,eta[-1:]),dim=0)
        py=flux(eyb.T,eyt.T,zb.T,zt.T,qy.T,cell_size,dt,n,scheme,theta).T
        if left_stage is None:px[:,0]=0.
        px[:,-1]=0.;py[[0,-1]]=0.
        outgoing=(px[:,1:].clamp_min(0)+(-px[:,:-1]).clamp_min(0)
                  +py[1:].clamp_min(0)+(-py[:-1]).clamp_min(0))/cell_size
        factors=(h_work/dt/torch.where(outgoing>0,outgoing,1.)).clamp(max=1.)
        ones_x=z.new_ones((ny,1));ones_y=z.new_ones((1,nx))
        donors_x=torch.where(px>=0,torch.cat((ones_x,factors),dim=1),torch.cat((factors,ones_x),dim=1))
        donors_y=torch.where(py>=0,torch.cat((ones_y,factors),dim=0),torch.cat((factors,ones_y),dim=0))
        qx,qy=px*donors_x,py*donors_y
        updated=h_work-dt/cell_size*(qx.diff(dim=1)+qy.diff(dim=0))
        if not torch.isfinite(updated).all() or updated.min() < -1e-12:
            raise RuntimeError("Invalid 2D state")
        correction=(-updated).clamp_min(0).sum().item()*cell_area
        h=updated.clamp_min(0)
        supplied+=dt*src.sum().item()*cell_area
        net+=dt*cell_size*(qx[:,0].sum()-qx[:,-1].sum()+qy[0].sum()-qy[-1].sum()).item()
        time=min(duration,time+dt)
        volume=h.sum().item()*cell_area
        logs.append(dict(time_s=time,dt_s=dt,volume_m3=volume,source_m3=supplied,
            net_boundary_m3=net,residual_m3=volume-initial_volume-supplied-net,
            cfl=dt*math.sqrt(2*G*actual_bound)/cell_size,
            min_depth_m=h.min().item(),limited_faces=int((donors_x<1).sum()+(donors_y<1).sum()),
            roundoff_m3=correction))
        if abs(logs[-1]["residual_m3"])>1e-9*max(1.,initial_volume,volume,net,supplied):
            raise RuntimeError("2D mass balance failed")
    return GridRun(h,qx,qy,logs)
