import math
import warnings
import numpy as np
from scipy import integrate
from scipy.special import roots_legendre
from ..sdk import register
from ..core import Stop
from .common import arr,fail,outcome,scalar_eval,ref_scalar,array_input

def fixed(x,y,method):
    dx=np.diff(x)
    if method=="trapezoid":
        return dx*(y[1:]/2+y[:-1]/2)
    if len(dx)%2 or not np.allclose(dx,dx[0],rtol=1e-12,atol=0):
        fail("composite Simpson requires uniform nodes and even panel count")
    return dx[0]/3*(y[:-2:2]+4*y[1:-1:2]+y[2::2])

@register("sampled_quadrature","trapezoid","simpson")
@register("quadrature","trapezoid","simpson","gauss-legendre","adaptive")
def quadrature(p,c):
    q=p.inputs;m=p.method.id;sign=1.
    if p.kind=="sampled_quadrature":
        x=array_input(q,c,"nodes");y=array_input(q,c,"values")
        c.check(memory=x.size*40,iterations=x.size-1)
        contributions=fixed(x,y,m)
    else:
        a,b=q.bounds
        if a==b:return outcome({"value":0.,"nodes":[],"values":[]},{"exact_zero_interval":True},acceptance="not_applicable")
        if a>b:a,b=b,a;sign=-1.
        f=scalar_eval(q.function,c)
        if m=="adaptive":
            pts=list(q.breakpoints)
            if any(not a<t<b for t in pts) or any(x>=y for x,y in zip(pts,pts[1:])):
                fail("breakpoints must be sorted strictly inside interval")
            samples=[];values=[]
            c.check(memory=min(c.budget.max_evaluations,10000000)*48)
            def observed(t):
                try:v=f(t)
                except Stop as exc:
                    exc.partial={**exc.partial,"outputs":{"nodes":samples,"values":values},"trace":{"kind":"function_evaluations","observed":True,"completeness":"partial"}}
                    raise
                samples.append(t);values.append(v);return v
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                raw=integrate.quad(observed,a,b,epsabs=p.tolerances.atol,epsrel=p.tolerances.rtol,
                                   points=pts or None,limit=min(c.budget.max_iterations,10000),full_output=1)
            val,err,info=raw[:3]
            c.check(iterations=int(info["last"]))
            messages=[str(w.message) for w in caught if issubclass(w.category,integrate.IntegrationWarning)]+([str(raw[3])] if len(raw)>3 else [])
            other=[{"category":w.category.__name__,"message":str(w.message)} for w in caught if not issubclass(w.category,integrate.IntegrationWarning)]
            return outcome({"value":sign*val,"nodes":samples,"values":values},
                           {"estimated_absolute_error":err,"backend_evaluations":info["neval"],"certificate":False,"non_integration_warnings":other},
                           {"kind":"function_evaluations","observed":True,"completeness":"complete"},
                           termination="failed" if messages else "completed",acceptance="rejected" if messages else "estimate_only",
                           warnings=messages)
        if q.breakpoints:fail("breakpoints only supported by adaptive quadrature")
        n=q.panels;c.check(memory=(n+1)*40,iterations=n)
        weights=None
        if m=="gauss-legendre":
            if n>1024:fail("Gauss order cap")
            z,w=roots_legendre(n)
            x=a/2+b/2+(b/2-a/2)*z
            y=np.array([f(t) for t in x]);weights=(b/2-a/2)*w;contributions=weights*y
        else:
            x=np.linspace(a,b,n+1)
            if np.any(np.diff(x)<=0):fail("unrepresentable grid")
            y=np.array([f(t) for t in x]);contributions=fixed(x,y,m)
    val=sign*math.fsum(contributions)
    output={"value":val,"nodes":arr(x),"values":arr(y),"contributions":arr(sign*contributions)}
    if p.kind=="quadrature" and m=="gauss-legendre":output["weights"]=arr(sign*weights)
    return outcome(output,
                   {"signed":True,"certificate":False},{"kind":"fixed_nodes","observed":True,"completeness":"complete"})
