"""Fixed-step and adaptive IVP methods. Accepted time nodes are never sampling nodes."""
import math
import numpy as np
from scipy.integrate import solve_ivp, RK45, DOP853, Radau, BDF
from ..core import Stop
from ..sdk import register
from ..expressions import compile_expression
from .common import arr,fail,outcome,finite

@register("ivp","euler","rk4","rk45","dop853","radau","bdf")
def ivp(p,c):
    q=p.inputs;m=p.method.id;t=p.tolerances
    y0=np.asarray(q.initial);n=len(y0);a,b=q.t_span
    direction=1 if b>=a else -1
    if len(q.functions)!=n or any(len(s.variables)!=n+1 for s in q.functions):fail("RHS dimension/arity mismatch")
    variables=q.functions[0].variables
    if any(s.variables!=variables for s in q.functions):fail("RHS expressions must share ordered time/state variables")
    funcs=[compile_expression(s,c) for s in q.functions]
    def rhs(time,y):return finite([f(time,*y) for f in funcs])
    sample=None if q.sampling is None else np.asarray(q.sampling)
    if sample is not None and (np.any(direction*np.diff(sample)<=0) or np.any(direction*(sample-a)<0) or np.any(direction*(b-sample)<0)):
        fail("sampling must be ordered within integration interval")
    c.check(memory=(n+1)*(1 if a==b else c.budget.max_iterations+1)*16+(0 if sample is None else sample.size*(n+1)*16))
    def stationary():
        return outcome({"times":[a],"states":[arr(y0)],"accepted_times":[a],"accepted_states":[arr(y0)],"events":[]},
                       {"accepted_steps":0,"sampling_kind":"initial_state","terminal_event":False},
                       {"kind":"accepted_steps","observed":True,"completeness":"complete"},
                       warnings=("Zero-duration interval: no event crossing observed.",) if q.events else ())
    if m in ("euler","rk4"):
        if q.events:fail("events require adaptive method","unsupported")
        if q.jacobian is not None or q.jacobian_sparsity is not None:fail("Jacobian supported for stiff methods only")
        if a==b:return stationary()
        time=a;y=y0.copy();times=[a];states=[y.copy()];k=0
        while direction*(b-time)>0:
            try:c.check(iterations=1)
            except Stop as exc:
                exc.partial={**exc.partial,"outputs":{"accepted_times":times,"accepted_states":arr(states)},
                             "trace":{"kind":"accepted_steps","observed":True,"completeness":"partial"}}
                raise
            k+=1
            # Derive the target from the integer step index; avoid accumulated tiny final steps.
            target=a+direction*k*q.step
            nxt=min(b,target) if direction>0 else max(b,target)
            h=nxt-time
            if nxt==time or not math.isfinite(h):fail("step not representable","breakdown")
            if q.stability_guard:
                if q.test_lambda is None:fail("stability guard requires declared scalar test lambda")
                from .stability import amplification
                if abs(amplification(h*q.test_lambda,m))>1:fail("fixed-step test-equation stability guard")
            k1=rhs(time,y)
            if m=="euler":y=finite(y+h*k1)
            else:
                k2=rhs(time+h/2,y+h*k1/2)
                k3=rhs(time+h/2,y+h*k2/2)
                k4=rhs(nxt,y+h*k3)
                y=finite(y+(h/6)*(k1+2*k2+2*k3+k4))
            time=nxt;times.append(time);states.append(y.copy())
        tt=np.asarray(times);yy=np.asarray(states)
        if sample is not None:
            # Piecewise-linear presentation sample, explicitly distinguished from solver steps.
            order=slice(None,None,direction)
            ss=np.column_stack([np.interp(sample,tt[order],yy[order,j]) for j in range(n)])
            sampling_kind="piecewise_linear"
        else:sample=tt;ss=yy;sampling_kind="accepted_steps"
        return outcome({"times":arr(sample),"states":arr(ss),"accepted_times":arr(tt),"accepted_states":arr(yy),"events":[]},
                       {"accepted_steps":len(tt)-1,"sampling_kind":sampling_kind},
                       {"kind":"accepted_steps","observed":True,"completeness":"complete"})
    events=[]
    for ev in q.events:
        if ev.function.variables!=variables:fail("event ordered time/state variables mismatch")
        evaluator=compile_expression(ev.function,c)
        def event(time,y,fn=evaluator):return fn(time,*y)
        event.direction=ev.direction;event.terminal=ev.terminal
        events.append(event)
    backend={"rk45":RK45,"dop853":DOP853,"radau":Radau,"bdf":BDF}[m]
    observed_times=[a];observed_states=[y0.copy()]
    class Budgeted(backend):
        def step(self):
            c.check(iterations=1,memory=(len(observed_times)+2)*(n+1)*16)
            message=super().step()
            if self.status!="failed":
                observed_times.append(float(self.t));observed_states.append(finite(self.y).copy())
            return message
    if t.rtol<100*np.finfo(float).eps:fail("rtol below supported adaptive floor")
    options={}
    if q.atol_vector is not None and (len(q.atol_vector)!=n or any(v<=0 for v in q.atol_vector)):fail("invalid atol vector")
    if q.jacobian is not None:
        if m not in ("radau","bdf"):fail("Jacobian supported for stiff methods only")
        if len(q.jacobian)!=n or any(len(row)!=n for row in q.jacobian) or any(e.variables!=variables for row in q.jacobian for e in row):fail("Jacobian shape/arity mismatch")
        jf=[[compile_expression(e,c) for e in row] for row in q.jacobian]
        options["jac"]=lambda time,y:finite([[f(time,*y) for f in row] for row in jf])
    if q.jacobian_sparsity is not None:
        if m not in ("radau","bdf") or q.jacobian is not None:fail("sparsity only for finite-difference stiff Jacobian")
        sp=np.asarray(q.jacobian_sparsity)
        if sp.shape!=(n,n):fail("Jacobian sparsity shape mismatch")
        options["jac_sparsity"]=sp
    if a==b:return stationary()
    try:
        sol=solve_ivp(rhs,(a,b),y0,method=Budgeted,rtol=t.rtol,atol=t.atol if q.atol_vector is None else q.atol_vector,max_step=q.max_step,
                      events=events or None,dense_output=sample is not None,**options)
    except Stop as exc:
        # With events, the backend may have stepped past a terminal root before
        # event localization; do not expose that unclassified step as accepted.
        if not events:
            exc.partial={**exc.partial,"outputs":{"accepted_times":observed_times,"accepted_states":arr(observed_states)},
                         "trace":{"kind":"accepted_steps","observed":True,"completeness":"partial"}}
        raise
    c.check(memory=sol.y.nbytes+sol.t.nbytes)
    if sample is not None:
        sample=sample[direction*(sol.t[-1]-sample)>=0]
        ss=sol.sol(sample).T if sample.size else np.empty((0,n))
        sampling_kind="backend_dense_output"
    else:sample=sol.t;ss=sol.y.T;sampling_kind="accepted_steps"
    found=[{"event_index":j,"times":arr(et),"states":arr(ey)} for j,(et,ey) in enumerate(zip(sol.t_events or [],sol.y_events or []))]
    # Report endpoint coincidences separately: no direction or root-localization
    # evidence exists for an event omitted by SciPy after a terminal event.
    endpoint_candidates=[]
    if sol.status==1:
        for j,event in enumerate(events):
            if not any(t==sol.t[-1] for t in found[j]["times"]):
                value=event(float(sol.t[-1]),sol.y[:,-1])
                # Backend localization is authoritative. A small endpoint value
                # alone cannot establish a second directional crossing.
                if value==0.:endpoint_candidates.append({"event_index":j,"time":float(sol.t[-1]),"event_value":0.,"state":arr(sol.y[:,-1]),"direction_verified":False})
    return outcome({"times":arr(sample),"states":arr(ss),"accepted_times":arr(sol.t),"accepted_states":arr(sol.y.T),"events":found},
                   {"accepted_steps":len(sol.t)-1,"sampling_kind":sampling_kind,"nfev":sol.nfev,"njev":sol.njev,"nlu":sol.nlu,
                    "terminal_event":sol.status==1,"terminal_endpoint_coincidences":endpoint_candidates,"backend_message":str(sol.message),"global_error_bound":False,
                    "effective_atol":t.atol if q.atol_vector is None else list(q.atol_vector),"effective_rtol":t.rtol},
                   {"kind":"accepted_steps","observed":True,"completeness":"complete"},
                   termination="completed" if sol.success else "failed",acceptance="estimate_only" if sol.success else "rejected",
                   warnings=("Event roots inside a single step and tangencies can be missed.",) if events else ())
