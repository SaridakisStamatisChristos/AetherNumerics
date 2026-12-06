import math
import numpy as np
from scipy.optimize import root_scalar,root
from ..core import Stop
from ..sdk import register
from .common import arr,fail,outcome,scalar_eval,infnorm
from ..expressions import compile_expression

def opposite(a,b):return (a<0<b) or (b<0<a)

@register("scalar_root","bisection","brent","newton")
def scalar_root(p,c):
    q=p.inputs;t=p.tolerances;m=p.method.id
    f0=scalar_eval(q.function,c);history=[];brackets=[]
    def f(x):
        v=f0(x);history.append([float(x),v]);return v
    def result(x,converged,why):
        residual=abs(f(x))
        accepted=converged and residual<=t.residual_atol
        return outcome({"root":float(x),"evaluations":history,"brackets":brackets},
                       {"residual":residual,"residual_tolerance":t.residual_atol,"reason":why,"continuity_assumption":list(q.assumptions)},
                       {"kind":"observed_brackets" if m=="bisection" else "function_evaluations","observed":True,"completeness":"complete"},
                       termination="converged" if converged else "max_iterations",acceptance="residual_accepted" if accepted else "rejected")
    if m in ("bisection","brent"):
        if q.bracket is None:fail("bracket required")
        a,b=q.bracket
        if a>=b:fail("ordered bracket required")
        fa,fb=f(a),f(b)
        if fa==0:return result(a,True,"exact endpoint")
        if fb==0:return result(b,True,"exact endpoint")
        if not opposite(fa,fb):fail("no sign change; existence unresolved")
        if m=="brent":
            r=root_scalar(f,bracket=(a,b),method="brentq",xtol=t.x_atol or np.nextafter(0.,1.),
                          rtol=max(t.x_rtol,4*np.finfo(float).eps),maxiter=c.budget.max_iterations)
            return result(r.root,r.converged,r.flag)
        for _ in range(c.budget.max_iterations):
            c.check(iterations=1)
            x=a/2+b/2;fx=f(x);brackets.append([a,b,x,fx])
            if fx==0:return result(x,True,"exact evaluation")
            if x==a or x==b:return result(x,False,"adjacent float endpoints")
            if opposite(fa,fx):b,fb=x,fx
            else:a,fa=x,fx
            if b/2-a/2<=t.x_atol+t.x_rtol*abs(x) and abs(fx)<=t.residual_atol:
                return result(x,True,"bracket tolerance")
        return result(x,False,"iteration limit")
    if q.initial is None:fail("initial guess required")
    df=scalar_eval(q.derivative,c) if q.derivative else None
    x=q.initial
    for _ in range(c.budget.max_iterations):
        c.check(iterations=1)
        fx=f(x)
        if fx==0:return result(x,True,"exact evaluation")
        if df:grad=df(x)
        else:
            h=math.sqrt(np.finfo(float).eps)*max(1.,abs(x))
            grad=(f(x+h)-f(x-h))/((x+h)-(x-h))
        if grad==0:fail("zero derivative","breakdown")
        nxt=x-fx/grad
        if not math.isfinite(nxt):fail("nonfinite Newton step")
        if abs(nxt-x)<=t.x_atol+t.x_rtol*abs(nxt):
            return result(nxt,True,"step tolerance")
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
    history=[]
    def raw(x):return np.array([f(*x) for f in funcs])
    def fun(x):
        r=raw(x)/scales
        history.append(infnorm(r));return r
    c.check(memory=n*n*32)
    r=root(fun,q.initial,method="hybr",options={"maxfev":c.budget.max_evaluations,"xtol":max(p.tolerances.x_rtol,np.finfo(float).eps)})
    residual=raw(r.x);rn=infnorm(residual/scales)
    return outcome({"root":arr(r.x),"residual":arr(residual),"residual_history":history},
                   {"scaled_residual":rn,"backend_message":str(r.message)},
                   {"kind":"scaled_function_evaluation_residual","observed":True,"completeness":"complete"},
                   termination="converged" if r.success else "failed",
                   acceptance="residual_accepted" if r.success and rn<=p.tolerances.residual_atol else "rejected")
