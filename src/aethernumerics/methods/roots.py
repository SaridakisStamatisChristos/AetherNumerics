import math
import numpy as np
from scipy.optimize import root_scalar,root
from ..core import Stop
from ..sdk import register
from .common import arr,fail,outcome,scalar_eval,infnorm
from ..expressions import compile_expression

def opposite(a,b):return (a<0<b) or (b<0<a)

def residual_gate(atol,rtol,scale):
    # Saturation is equivalent for finite residuals if the mathematical
    # threshold exceeds binary64 range. Never serialize an infinite threshold.
    value=atol+rtol*scale
    return (value,False) if math.isfinite(value) else (float(np.finfo(float).max),True)

@register("scalar_root","bisection","brent","newton","safeguarded")
def scalar_root(p,c):
    q=p.inputs;t=p.tolerances;m=p.method.id
    f0=scalar_eval(q.function,c);history=[];brackets=[]
    scale=None
    bracketed=m in ("bisection","brent","safeguarded")
    def partial(exc):
        exc.partial={**exc.partial,"outputs":{"evaluations":history,"brackets":brackets},
                     "trace":{"kind":"observed_before_failure","observed":True,"completeness":"partial"}}
        return exc
    def f(x):
        try:
            if q.domain and not q.domain[0]<=x<=q.domain[1]:fail("root evaluation outside declared domain")
            v=f0(x)
        except Stop as exc:raise partial(exc)
        history.append([float(x),v]);return v
    def iteration():
        try:c.check(iterations=1)
        except Stop as exc:raise partial(exc)
    def derivative(fn,x):
        try:return fn(x)
        except Stop as exc:raise partial(exc)
    def result(x,converged,why,observed=None):
        residual=abs(f(x) if observed is None else observed)
        width=None
        if m in ("bisection","safeguarded") and q.bracket:
            width=0. if residual==0 else b-a
            if not math.isfinite(width):width=None
        threshold,saturated=residual_gate(t.residual_atol,t.residual_rtol,scale)
        accepted=converged and residual<=threshold
        return outcome({"root":float(x),"evaluations":history,"brackets":brackets},
                       {"residual":residual,"residual_tolerance":threshold,"residual_scale":scale,
                        "residual_scale_source":"initial bracket endpoints" if bracketed else "initial Newton residual",
                        "residual_tolerance_saturated":saturated,
                        "reason":why,"continuity_assumption":list(q.assumptions),"bracket_width":width,
                        "bracket_width_status":"unrepresentable" if width is None and m in ("bisection","safeguarded") else "available" if width is not None else "not_exposed"},
                       {"kind":"observed_brackets" if m in ("bisection","safeguarded") else "function_evaluations","observed":True,"completeness":"complete"},
                       termination="converged" if converged else "max_iterations",acceptance="residual_accepted" if accepted else "rejected")
    if bracketed:
        if q.bracket is None:fail("bracket required")
        a,b=q.bracket
        if a>=b:fail("ordered bracket required")
        fa,fb=f(a),f(b)
        scale=max(abs(fa),abs(fb))
        threshold,_=residual_gate(t.residual_atol,t.residual_rtol,scale)
        if fa==0:return result(a,True,"exact endpoint",fa)
        if fb==0:return result(b,True,"exact endpoint",fb)
        if not opposite(fa,fb):fail("no sign change; existence unresolved")
        if m=="brent":
            effective=max(t.x_rtol,4*np.finfo(float).eps)
            r=root_scalar(f,bracket=(a,b),method="brentq",xtol=t.x_atol or np.nextafter(0.,1.),
                          rtol=effective,maxiter=c.budget.max_iterations)
            try:c.check(iterations=int(r.iterations))
            except Stop as exc:raise partial(exc)
            observed=next((v for x,v in reversed(history) if x==r.root),None)
            data=result(r.root,r.converged,r.flag,observed)
            data["diagnostics"]["effective_x_rtol"]=effective
            data["diagnostics"]["effective_x_atol"]=t.x_atol or float(np.nextafter(0.,1.))
            if effective!=t.x_rtol:data["warnings"]=("Brent relative tolerance raised to backend floor",)
            return data
        df=scalar_eval(q.derivative,c) if q.derivative and m=="safeguarded" else None
        for _ in range(c.budget.max_iterations):
            midpoint=a+(b-a)/2 if math.isfinite(b-a) else a/2+b/2
            # A confirmed sign bracket with no representable interior has
            # converged geometrically. Residual acceptance is a separate gate.
            if math.nextafter(a,b)==b or midpoint==a or midpoint==b:
                x,fx=(a,fa) if abs(fa)<=abs(fb) else (b,fb)
                return result(x,True,"adjacent float endpoints",fx)
            iteration()
            x=midpoint;fx=None
            if df:
                fm=f(midpoint);fx=fm
                if fm==0:
                    brackets.append([a,b,x,fm])
                    return result(x,True,"exact evaluation",fm)
                grad=derivative(df,midpoint)
                if grad:
                    trial=midpoint-fm/grad
                    # Keep bracket contraction bounded by requiring interior central half.
                    if a+(midpoint-a)/2<trial<b-(b-midpoint)/2 and trial!=midpoint:x=trial;fx=None
            if fx is None:fx=f(x)
            brackets.append([a,b,x,fx])
            if fx==0:return result(x,True,"exact evaluation",fx)
            if opposite(fa,fx):b,fb=x,fx
            else:a,fa=x,fx
            # Choose the best observed endpoint, not necessarily the most
            # recent one. This costs no extra function evaluation.
            best,bestf=(a,fa) if abs(fa)<=abs(fb) else (b,fb)
            if math.nextafter(a,b)==b:return result(best,True,"adjacent float endpoints",bestf)
            if (b-a)<=t.x_atol+t.x_rtol*abs(best) and abs(bestf)<=threshold:
                return result(best,True,"bracket tolerance",bestf)
        return result(best,False,"iteration limit",bestf)
    if q.initial is None:fail("initial guess required")
    df=scalar_eval(q.derivative,c) if q.derivative else None
    x=q.initial
    for _ in range(c.budget.max_iterations):
        iteration()
        fx=f(x)
        if scale is None:scale=abs(fx)
        if fx==0:return result(x,True,"exact evaluation",fx)
        if df:grad=derivative(df,x)
        else:
            h=math.sqrt(np.finfo(float).eps)*max(1.,abs(x))
            grad=(f(x+h)-f(x-h))/((x+h)-(x-h))
        if grad==0 or not math.isfinite(grad):fail("zero or nonfinite derivative","breakdown")
        nxt=x-fx/grad
        if not math.isfinite(nxt):fail("nonfinite Newton step")
        if abs(nxt-x)<=t.x_atol+t.x_rtol*abs(nxt):
            return result(nxt,True,"step tolerance",fx if nxt==x else None)
        if len(history)>2 and any(nxt==item[0] for item in history[:-1]):fail("Newton cycle","breakdown")
        x=nxt
    return result(x,False,"iteration limit")

@register("vector_root","hybr")
def vector_root(p,c):
    q=p.inputs;n=len(q.initial)
    if n!=len(q.functions):fail("square root system required")
    scales=np.ones(n) if q.scales is None else np.asarray(q.scales)
    if scales.shape!=(n,) or np.any(scales<=0):fail("positive residual scales required")
    funcs=[compile_expression(s,c) for s in q.functions]
    if any(len(s.variables)!=n for s in q.functions):fail("function arity mismatch")
    if any(s.variables!=q.functions[0].variables for s in q.functions):fail("root expressions must share ordered variables")
    xscales=np.ones(n) if q.variable_scales is None else np.asarray(q.variable_scales)
    if xscales.shape!=(n,) or np.any(xscales<=0):fail("positive variable scales required")
    history=[];points=[]
    from .common import finite
    def raw(x):return finite([f(*x) for f in funcs])
    def fun(x):
        c.backend_checkpoint()
        c.check(memory=n*n*32+(len(history)+1)*(n+1)*16)
        r=finite(raw(x)/scales)
        history.append(infnorm(r));points.append(arr(x));return r
    effective=max(p.tolerances.x_rtol,np.finfo(float).eps)
    diag=finite(1/xscales)
    c.check(memory=n*n*32)
    try:
        r=root(fun,q.initial,method="hybr",options={"maxfev":c.budget.max_evaluations,"xtol":effective,"diag":diag})
        residual=raw(r.x);rn=infnorm(residual/scales)
    except Stop as exc:
        exc.partial={**exc.partial,"outputs":{"residual_history":history,"evaluation_points":points},
                     "diagnostics":{**exc.partial.get("diagnostics",{}),"effective_x_rtol":float(effective),"iteration_count":"not exposed by hybr"},
                     "trace":{"kind":"scaled_function_evaluation_residual","observed":True,"completeness":"partial"}}
        raise
    return outcome({"root":arr(r.x),"residual":arr(residual),"residual_history":history,"evaluation_points":points},
                   {"scaled_residual":rn,"residual_scales":arr(scales),"variable_scales":arr(xscales),"effective_x_rtol":float(effective),"backend_message":str(r.message),"backend_function_calls":int(r.nfev),"iteration_count":"not exposed by hybr"},
                   {"kind":"scaled_function_evaluation_residual","observed":True,"completeness":"complete"},
                   termination="converged" if r.success else "budget_exhausted" if r.status==2 else "breakdown",
                   acceptance="residual_accepted" if r.success and rn<=p.tolerances.residual_atol else "rejected")
