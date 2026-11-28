"""Independent NumPy full shallow-water reference for verification only.

First-order conservative unsplit Rusanov (local Lax-Friedrichs) flux, flat bed,
zero friction, closed reflective walls. This is not the historical Roe solver,
does not share FloodOpt update code, and is not a general terrain/sewer model.
Equations: U_t + F(U)_x + G(U)_y = 0, U=(h,hu,hv).
Reference background: https://www.clawpack.org/riemann_book/html/Shallow_water_approximate.html
"""
from dataclasses import dataclass
import math
import numpy as np

G=9.81

@dataclass
class ReferenceRun:
    depth: np.ndarray
    momentum_x: np.ndarray
    momentum_y: np.ndarray
    max_mass_residual_m3: float
    steps: int
    max_cfl: float
    roundoff_added_m3: float

def _flux(state,axis):
    h=state[0]
    u=np.divide(state[1],h,out=np.zeros_like(h),where=h>0)
    v=np.divide(state[2],h,out=np.zeros_like(h),where=h>0)
    if axis==0:
        f=np.stack((state[1],state[1]*u+.5*G*h*h,state[1]*v))
        speed=np.abs(u)+np.sqrt(G*h)
    else:
        f=np.stack((state[2],state[2]*u,state[2]*v+.5*G*h*h))
        speed=np.abs(v)+np.sqrt(G*h)
    return f,speed

def simulate(initial,cell_size,duration,cfl=.4):
    h=np.asarray(initial,dtype=np.float64)
    if h.ndim!=2 or h.size==0 or not np.isfinite(h).all() or (h<0).any():
        raise ValueError("Reference requires finite nonnegative 2D depths")
    if not all(math.isfinite(v) for v in (cell_size,duration,cfl)) or min(cell_size,duration)<=0 or not 0<cfl<=.45:
        raise ValueError("Invalid reference controls; use 0<CFL<=0.45")
    state=np.stack((h.copy(),np.zeros_like(h),np.zeros_like(h)))
    initial_volume=h.sum()*cell_size**2
    time=mass_error=correction_total=max_cfl=0.
    steps=0
    while time<duration:
        fx,sx=_flux(state,0);fy,sy=_flux(state,1)
        bound=sx.max()+sy.max()
        dt=min(duration-time,cfl*cell_size/bound if bound else duration-time)
        if dt<=0 or time+dt<=time:raise RuntimeError("Reference step cannot advance")
        ghost=np.pad(state,((0,0),(1,1),(1,1)),mode="edge")
        ghost[1,:,0]*=-1;ghost[1,:,-1]*=-1
        ghost[2,0,:]*=-1;ghost[2,-1,:]*=-1
        left,right=ghost[:,1:-1,:-1],ghost[:,1:-1,1:]
        fl,sl=_flux(left,0);fr,sr=_flux(right,0)
        flux_x=.5*(fl+fr)-.5*np.maximum(sl,sr)[None]*(right-left)
        bottom,top=ghost[:,:-1,1:-1],ghost[:,1:,1:-1]
        fb,sb=_flux(bottom,1);ft,st=_flux(top,1)
        flux_y=.5*(fb+ft)-.5*np.maximum(sb,st)[None]*(top-bottom)
        state=state-dt/cell_size*(np.diff(flux_x,axis=2)+np.diff(flux_y,axis=1))
        if not np.isfinite(state).all() or state[0].min() < -1e-12:
            raise RuntimeError("Reference lost finite/nonnegative state")
        correction_total+=np.maximum(-state[0],0).sum()*cell_size**2
        state[0]=np.maximum(state[0],0)
        state[1:]=np.where(state[0][None]>0,state[1:],0.)
        mass_error=max(mass_error,abs(state[0].sum()*cell_size**2-initial_volume-correction_total))
        max_cfl=max(max_cfl,dt*bound/cell_size)
        end=time+dt
        time=duration if abs(end-duration)<=1e-14*max(1.,duration) else end
        steps+=1
        if steps>500000:raise RuntimeError("Reference step budget exceeded")
    return ReferenceRun(state[0],state[1],state[2],float(mass_error),steps,float(max_cfl),float(correction_total))
