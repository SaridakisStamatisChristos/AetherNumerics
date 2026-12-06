"""One-dimensional finite-difference laboratories, Dirichlet boundaries."""
import math
import numpy as np
from scipy.sparse import diags,eye
from scipy.sparse.linalg import spsolve,factorized
from ..sdk import register
from .common import arr,fail,outcome,scalar_eval,infnorm,finite

def grid(length,panels,c):
    n=panels-1;h=length/panels
    if h<=0 or h*h==0 or not math.isfinite(1/(h*h)):fail("unrepresentable grid spacing")
    c.check(memory=(n+2)*128)
    x=np.linspace(0,length,panels+1)
    if np.any(np.diff(x)<=0):fail("non-distinct nodes")
    A=diags([-np.ones(n-1),2*np.ones(n),-np.ones(n-1)],[-1,0,1],shape=(n,n),format="csc")/(h*h)
    return x,h,A

@register("poisson","finite-difference")
def poisson(p,c):
    q=p.inputs;x,h,A=grid(q.length,q.panels,c)
    f=scalar_eval(q.source,c);raw=np.asarray([f(t) for t in x[1:-1]])
    rhs=raw.copy();rhs[0]+=q.boundary[0]/h**2;rhs[-1]+=q.boundary[1]/h**2
    z=finite(spsolve(A,rhs));u=np.r_[q.boundary[0],z,q.boundary[1]]
    residual=(2*u[1:-1]-u[:-2]-u[2:])/h**2-raw
    rn=infnorm(residual);threshold=p.tolerances.residual_atol+p.tolerances.residual_rtol*infnorm(raw)
    return outcome({"nodes":arr(x),"solution":arr(u),"source":arr(raw),"residual":arr(residual)},
                   {"grid_spacing":h,"discrete_residual_inf":rn,"residual_tolerance":threshold,
                    "continuum_error":None,"boundary":"Dirichlet"},
                   acceptance="residual_accepted" if rn<=threshold else "rejected")

@register("heat","ftcs","backward-euler")
def heat(p,c):
    q=p.inputs;m=p.method.id;x,h,A=grid(q.length,q.panels,c)
    if q.final_time/q.step>c.budget.max_iterations:fail("step count exceeds budget","budget_exhausted")
    steps=math.ceil(q.final_time/q.step)
    c.check(memory=(steps//q.sampling_stride+3)*(len(x)+1)*64+(steps+2)*64)
    f=scalar_eval(q.initial,c);u=np.asarray([f(t) for t in x])
    if max(abs(u[0]),abs(u[-1]))>p.tolerances.atol:fail("initial function incompatible with homogeneous Dirichlet boundary")
    boundary_adjustment=max(abs(u[0]),abs(u[-1]));u[0]=u[-1]=0.
    mu=q.diffusivity*min(q.step,q.final_time)/h**2
    if m=="ftcs" and q.guarded and mu>.5:fail("FTCS stability guard: mu > 0.5")
    time=0.;times=[time];accepted_times=[time];states=[u.copy()];mus=[];residuals=[];cache={};k=0
    while time<q.final_time:
        c.check(iterations=1)
        k+=1;nxt=min(q.final_time,k*q.step);dt=nxt-time
        if nxt==time:fail("unrepresentable time step","breakdown")
        a=q.diffusivity*dt/h**2
        if m=="ftcs":
            z=u[1:-1]+a*(u[:-2]-2*u[1:-1]+u[2:])
            r=z-u[1:-1]+dt*q.diffusivity*(A@u[1:-1])
        else:
            if dt not in cache:
                cache.clear();cache[dt]=factorized(eye(A.shape[0],format="csc")+dt*q.diffusivity*A)
            z=cache[dt](u[1:-1]);r=z+dt*q.diffusivity*(A@z)-u[1:-1]
        u=finite(np.r_[0.,z,0.]);time=nxt;accepted_times.append(time);mus.append(a);residuals.append(infnorm(r))
        if k%q.sampling_stride==0 or time==q.final_time:times.append(time);states.append(u.copy())
    return outcome({"nodes":arr(x),"times":times,"accepted_times":accepted_times,"states":arr(states),"solution":arr(u),"mu_history":mus,"residual_history":residuals},
                   {"grid_spacing":h,"accepted_steps":len(accepted_times)-1,"sampling_stride":q.sampling_stride,"sampling_kind":"recorded step subset" if q.sampling_stride>1 else "all accepted steps","maximum_mu":max(mus,default=0.),"guarded":q.guarded,"boundary":"homogeneous Dirichlet",
                    "stability_claim":"linear test equation only","discrete_residual_inf":max(residuals,default=0.),"boundary_roundoff_adjustment":boundary_adjustment,"unstable_demonstration":m=="ftcs" and mu>.5},
                   {"kind":"accepted_time_steps","observed":True,"completeness":"complete"},
                   acceptance="candidate_only",warnings=("Unguarded unstable demonstration; not a qualified solution.",) if m=="ftcs" and mu>.5 else ())
