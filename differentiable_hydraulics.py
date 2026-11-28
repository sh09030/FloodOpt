"""FloodOpt CPU float64 2D local-inertial surface hydraulic engine.

Legacy defaults retain fixed steps and component friction. Production studies can
select vector friction, active cells, edge boundaries and adaptive forward steps.
Rain/capacity: m/s; q: m2/s; stage/terrain/depth: m; volume: m3.
Adaptive controls are not differentiated: plan under no_grad, then replay the
returned schedule for gradients of that fixed discrete trajectory.
"""
from dataclasses import dataclass
import math
from typing import Any, List
import torch
from hydraulic_1d import G, flux

@dataclass(frozen=True)
class Boundary:
    """Edge condition. Discharge is outward-positive per unit width (m2/s).

    kind: closed, stage (absolute elevation), discharge, open (outflow only).
    value: finite scalar, edge vector, or callable(time)->scalar/vector.
    """
    kind: str = "closed"
    value: Any = 0.

@dataclass
class DifferentiableRun:
    depth: torch.Tensor
    flow_x: torch.Tensor
    flow_y: torch.Tensor
    history: torch.Tensor
    times: List[float]
    loss: torch.Tensor
    budget: list

    @property
    def schedule(self):
        return tuple(row["dt_s"] for row in self.budget)

def _field(value, like, name):
    value=torch.as_tensor(value,dtype=torch.float64,device="cpu")
    if value.ndim==0:
        value=value.expand_as(like)
    if value.shape!=like.shape or not bool(torch.isfinite(value).all()) or bool((value<0).any()):
        raise ValueError(name+" must be a finite nonnegative scalar or terrain-shaped field")
    return value

def _edge(value, size, time):
    value=value(time) if callable(value) else value
    value=torch.as_tensor(value,dtype=torch.float64,device="cpu")
    if value.ndim==0:
        value=value.expand(size)
    if value.shape!=(size,) or not bool(torch.isfinite(value).all()):
        raise ValueError("Boundary value must be a finite scalar or correctly sized edge vector")
    return value

def _average_x(a):
    return torch.cat((a[:,:1],(a[:,:-1]+a[:,1:])/2,a[:,-1:]),dim=1)

def _average_y(a):
    return torch.cat((a[:1],(a[:-1]+a[1:])/2,a[-1:]),dim=0)

def _vector_flux(el,er,zl,zr,old,cross,distance,dt,n,scheme,theta):
    hf=(torch.maximum(el,er)-torch.maximum(zl,zr)).clamp_min(0)
    history=old
    if scheme in ("centered","upwind"):
        minus=torch.cat((old[...,:1],old[...,:-1]),dim=-1)
        plus=torch.cat((old[...,1:],old[...,-1:]),dim=-1)
        other=(minus+plus)/2 if scheme=="centered" else torch.where(old>=0,minus,plus)
        history=theta*old+(1-theta)*other
    # vector_norm has a finite zero subgradient, unlike sqrt(qx*qx+qy*qy).
    norm=torch.linalg.vector_norm(torch.stack((old,cross)),dim=0)
    friction=G*n.square()*dt*norm
    power=torch.where((hf>0)&(friction!=0),hf.pow(7/3),torch.ones_like(hf))
    updated=(history-G*hf*dt*(er-el)/distance)/(1+friction/power)
    return torch.where(hf>0,updated,torch.zeros_like(updated))

def simulate(bed, initial=None, cell_size=5., duration=10., dt=.1,
             capacity=0., source=0., n=.03, scheme="bates", theta=1.,
             cfl=.7, truncate_every=None, boundaries=None, adaptive=False,
             timestep_schedule=None, active=None, initial_flow=None,
             friction_mode="component", output_times=(), store_history=True):
    """Integrate routing, rain and a local water-limited sink.

    Missing edges are closed. Stage edges can exchange either direction;
    open edges extrapolate internal discharge but prohibit inflow. Stage forcing
    uses half-cell pressure gradients and midpoint time samples. Active=False
    cells are impermeable; rain/capacity apply only to active cells, and initial
    water there is rejected. n may be scalar or spatial (arithmetic face mean).

    dt is the fixed/max adaptive step. CFL checks use sqrt(2*g*h), including
    sampled stage, rain and routed depth before drainage. Adaptive trials halve
    until accepted. Discontinuities should be included in output_times.

    loss is the time-averaged spatial mean squared post-step active-cell depth,
    m2. Hard wet/dry and donor switches remain piecewise differentiable.
    truncate_every intentionally drops cross-chunk sensitivities only.
    """
    controls=(cell_size,duration,dt,cfl,theta)
    if (not all(math.isfinite(v) for v in controls) or min(cell_size,duration,dt)<=0
            or not 0<cfl<=1 or not 0<=theta<=1):
        raise ValueError("Invalid geometry, time controls, CFL or theta")
    if scheme not in ("bates","centered","upwind") or friction_mode not in ("component","vector"):
        raise ValueError("Invalid inertial scheme or friction mode")
    if truncate_every is not None and (isinstance(truncate_every,bool)
            or not isinstance(truncate_every,int) or truncate_every<1):
        raise ValueError("truncate_every must be a positive integer or None")
    if adaptive and timestep_schedule is not None:
        raise ValueError("Adaptive planning and frozen replay are mutually exclusive")
    if not adaptive and timestep_schedule is None and duration/dt>100000:
        raise ValueError("Event exceeds the 100000-step limit")
    z=torch.as_tensor(bed,dtype=torch.float64,device="cpu")
    if z.ndim!=2 or z.numel()==0 or not bool(torch.isfinite(z).all()):
        raise ValueError("Require finite nonempty 2D terrain")
    mask=torch.ones_like(z,dtype=torch.bool) if active is None else torch.as_tensor(active,device="cpu")
    if mask.shape!=z.shape or not bool(((mask==0)|(mask==1)).all()) or not bool(mask.any()):
        raise ValueError("Active mask must match terrain, contain only zero/one, and have an active cell")
    mask=mask.bool()
    h=torch.zeros_like(z) if initial is None else _field(initial,z,"Initial depth").clone()
    if bool((h[~mask]>0).any()):
        raise ValueError("Inactive cells cannot contain initial water")
    c=_field(capacity,z,"Capacity")*mask
    rough=_field(n,z,"Roughness")
    bc={side:Boundary() for side in ("left","right","bottom","top")}
    for side,condition in (boundaries or {}).items():
        if side not in bc or not isinstance(condition,Boundary) or condition.kind not in ("closed","stage","discharge","open"):
            raise ValueError("Invalid edge or Boundary kind")
        bc[side]=condition
    events=[]
    for value in output_times:
        if not math.isfinite(value) or not 0<value<=duration:
            raise ValueError("Output times must lie in (0,duration]")
        events.append(float(value))
    events=sorted(set(events+[duration]))
    schedule=None
    if timestep_schedule is not None:
        schedule=tuple(float(v) for v in timestep_schedule)
        if (not schedule or len(schedule)>100000 or any(not math.isfinite(v) or v<=0 for v in schedule)
                or not math.isclose(math.fsum(schedule),duration,rel_tol=1e-12,abs_tol=1e-14)):
            raise ValueError("Replay schedule needs positive finite steps covering the event")
        if output_times:
            raise ValueError("Replay already defines event times; omit output_times")
    ny,nx=z.shape
    qx,qy=z.new_zeros((ny,nx+1)),z.new_zeros((ny+1,nx))
    if initial_flow is not None:
        if not isinstance(initial_flow,(tuple,list)) or len(initial_flow)!=2:
            raise ValueError("Initial flow must be (qx,qy)")
        qx,qy=[torch.as_tensor(v,dtype=z.dtype,device="cpu").clone() for v in initial_flow]
        if qx.shape!=(ny,nx+1) or qy.shape!=(ny+1,nx) or not bool(torch.isfinite(qx).all() and torch.isfinite(qy).all()):
            raise ValueError("Initial face-flow shapes or values are invalid")
    mx=torch.cat((mask[:,:1],mask[:,:-1]&mask[:,1:],mask[:,-1:]),1)
    my=torch.cat((mask[:1],mask[:-1]&mask[1:],mask[-1:]),0)
    qx,qy=qx*mx,qy*my
    # Closed-wall seeds must not leak into neighbor averaging or cross friction.
    qx=torch.cat((torch.zeros_like(qx[:,:1]) if bc["left"].kind=="closed" else qx[:,:1],
                  qx[:,1:-1],
                  torch.zeros_like(qx[:,-1:]) if bc["right"].kind=="closed" else qx[:,-1:]),1)
    qy=torch.cat((torch.zeros_like(qy[:1]) if bc["bottom"].kind=="closed" else qy[:1],
                  qy[1:-1],
                  torch.zeros_like(qy[-1:]) if bc["top"].kind=="closed" else qy[-1:]),0)
    if adaptive and torch.is_grad_enabled() and any(t.requires_grad for t in (z,h,c,rough,qx,qy)):
        raise ValueError("Plan adaptive steps under torch.no_grad(), then replay schedule for gradients")
    zleft=1.5*z[:,0]-.5*z[:,1] if nx>1 else z[:,0]
    zright=1.5*z[:,-1]-.5*z[:,-2] if nx>1 else z[:,-1]
    zbottom=1.5*z[0]-.5*z[1] if ny>1 else z[0]
    ztop=1.5*z[-1]-.5*z[-2] if ny>1 else z[-1]
    zl,zr=torch.cat((zleft[:,None],z),1),torch.cat((z,zright[:,None]),1)
    zb,zt=torch.cat((zbottom[None],z),0),torch.cat((z,ztop[None]),0)
    dxs=z.new_full((ny,nx+1),cell_size);dxs[:,[0,-1]]=cell_size/2
    dys=z.new_full((ny+1,nx),cell_size);dys[[0,-1]]=cell_size/2
    nxf,nyf=_average_x(rough),_average_y(rough)
    area=cell_size**2;initial_volume=float(h.detach().sum())*area
    supplied=drained=net=corrections=0.
    loss=h.sum()*0.;history=[h];times=[0.];budget=[];time=0.
    onesx=z.new_ones((ny,1));onesy=z.new_ones((1,nx))

    def trial(step):
        rain=_field(source(time+step/2) if callable(source) else source,z,"Rainfall")*mask
        values={}
        boundary_depth=0.
        for side,size,edge_z in (("left",ny,zleft),("right",ny,zright),("bottom",nx,zbottom),("top",nx,ztop)):
            cond=bc[side]
            if cond.kind in ("stage","discharge"):
                values[side]=_edge(cond.value,size,time+step/2)
                if adaptive and torch.is_grad_enabled() and values[side].requires_grad:
                    raise ValueError("Adaptive boundary gradients require no_grad planning and frozen replay")
                if cond.kind=="stage":
                    samples=[values[side],_edge(cond.value,size,time),_edge(cond.value,size,time+step)]
                    edge_mask={"left":mask[:,0],"right":mask[:,-1],"bottom":mask[0],"top":mask[-1]}[side]
                    boundary_depth=max(boundary_depth,max(float(torch.where(edge_mask,
                        (v-edge_z).clamp_min(0),torch.zeros_like(v)).detach().max()) for v in samples))
        if adaptive and torch.is_grad_enabled() and rain.requires_grad:
            raise ValueError("Adaptive rainfall gradients require no_grad planning and frozen replay")
        available=h+step*rain
        bound=max(float(available.detach().max()),boundary_depth)
        courant=step*math.sqrt(2*G*bound)/cell_size
        if courant>cfl+1e-12:
            return None,courant
        eta=z+available
        left=torch.maximum(values["left"],zleft) if bc["left"].kind=="stage" else eta[:,0]
        right=torch.maximum(values["right"],zright) if bc["right"].kind=="stage" else eta[:,-1]
        bottom=torch.maximum(values["bottom"],zbottom) if bc["bottom"].kind=="stage" else eta[0]
        top=torch.maximum(values["top"],ztop) if bc["top"].kind=="stage" else eta[-1]
        el,er=torch.cat((left[:,None],eta),1),torch.cat((eta,right[:,None]),1)
        eb,et=torch.cat((bottom[None],eta),0),torch.cat((eta,top[None]),0)
        if friction_mode=="component":
            px=flux(el,er,zl,zr,qx,dxs,step,nxf,scheme,theta)
            py=flux(eb.T,et.T,zb.T,zt.T,qy.T,dys.T,step,nyf.T,scheme,theta).T
        else:
            cross_x=_average_x((qy[:-1]+qy[1:])/2)
            cross_y=_average_y((qx[:,:-1]+qx[:,1:])/2)
            px=_vector_flux(el,er,zl,zr,qx,cross_x,dxs,step,nxf,scheme,theta)
            py=_vector_flux(eb.T,et.T,zb.T,zt.T,qy.T,cross_y.T,dys.T,step,nyf.T,scheme,theta).T
        def face(side,raw,adjacent,sign):
            cond=bc[side]
            if cond.kind=="closed":return torch.zeros_like(raw)
            if cond.kind=="stage":return raw
            if cond.kind=="discharge":return sign*values[side]
            return sign*(sign*adjacent).clamp_min(0)
        lx=face("left",px[:,0],px[:,1] if nx>1 else qx[:,0],-1)
        rx=face("right",px[:,-1],px[:,-2] if nx>1 else qx[:,-1],1)
        by=face("bottom",py[0],py[1] if ny>1 else qy[0],-1)
        ty=face("top",py[-1],py[-2] if ny>1 else qy[-1],1)
        px=torch.cat((lx[:,None],px[:,1:-1],rx[:,None]),1)*mx
        py=torch.cat((by[None],py[1:-1],ty[None]),0)*my
        outgoing=(px[:,1:].clamp_min(0)+(-px[:,:-1]).clamp_min(0)
                 +py[1:].clamp_min(0)+(-py[:-1]).clamp_min(0))/cell_size
        factors=(available/step/torch.where(outgoing>0,outgoing,torch.ones_like(outgoing))).clamp(max=1)
        donorsx=torch.where(px>=0,torch.cat((onesx,factors),1),torch.cat((factors,onesx),1))
        donorsy=torch.where(py>=0,torch.cat((onesy,factors),0),torch.cat((factors,onesy),0))
        fx,fy=px*donorsx,py*donorsy
        routed=available-step/cell_size*(fx.diff(dim=1)+fy.diff(dim=0))
        if not bool(torch.isfinite(routed).all()) or float(routed.detach().min()) < -1e-12:
            raise RuntimeError("Nonfinite or negative routed state")
        correction=float((-routed).clamp_min(0).detach().sum())*area
        routed=routed.clamp_min(0)
        courant=max(courant,step*math.sqrt(2*G*float(routed.detach().max()))/cell_size)
        if courant>cfl+1e-12:
            return None,courant
        removed=torch.minimum(step*c,routed)
        updated=routed-removed
        return (updated,fx,fy,rain,removed,correction,
                int((donorsx<1).sum()+(donorsy<1).sum()),int((step*c>routed).sum())),courant

    while time<duration:
        k=len(budget)
        if k>=100000:
            raise RuntimeError("Event exceeds the 100000-step limit")
        if schedule is not None:
            if k>=len(schedule):raise ValueError("Replay schedule ended early")
            step=schedule[k]
            end=duration if k==len(schedule)-1 else time+step
            if end>duration+1e-12:raise ValueError("Replay step exceeds event")
            step=end-time
        else:
            target=next(t for t in events if t>time)
            step=min(dt,target-time)
            end=time+step
        if step<=0 or time+step<=time:
            raise ValueError("Timestep cannot advance floating-point time")
        for retry in range(60):
            result,courant=trial(step)
            if result is not None:break
            if not adaptive:
                raise ValueError("Fixed/replayed step exceeds the 2D gravity-wave CFL limit")
            step*=.5
            if step<=0 or time+step<=time:raise RuntimeError("Adaptive timestep cannot advance")
        else:raise RuntimeError("Adaptive timestep retries exhausted")
        updated,qx,qy,rain,removed,correction,limited,water_limited=result
        h=updated
        end=time+step
        if schedule is not None and k==len(schedule)-1:
            end=duration
        elif schedule is None and abs(end-target)<=1e-14*max(1.,abs(target)):
            end=target
        loss=loss+step/duration*h[mask].square().mean()
        time=end
        if store_history:history.append(h);times.append(time)
        supplied+=step*float(rain.detach().sum())*area
        drained+=float(removed.detach().sum())*area
        net+=step*cell_size*float((qx[:,0].sum()-qx[:,-1].sum()+qy[0].sum()-qy[-1].sum()).detach())
        corrections+=correction
        volume=float(h.detach().sum())*area
        residual=volume-initial_volume-supplied+drained-net-corrections
        if abs(residual)>1e-10*max(1.,initial_volume,volume,supplied,drained,abs(net)):
            raise RuntimeError("Water balance failed")
        budget.append(dict(time_s=time,dt_s=step,volume_m3=volume,rainfall_m3=supplied,
            drained_m3=drained,net_boundary_m3=net,roundoff_added_m3=corrections,
            residual_m3=residual,raw_residual_m3=residual+corrections,
            max_cfl=courant,min_depth_m=float(h.detach().min()),limited_faces=limited,
            water_limited_cells=water_limited))
        if truncate_every is not None and (k+1)%truncate_every==0 and time<duration:
            h,qx,qy=h.detach(),qx.detach(),qy.detach()
    if not store_history:
        history.append(h);times.append(time)
    return DifferentiableRun(h,qx,qy,torch.stack(history),times,loss,budget)
