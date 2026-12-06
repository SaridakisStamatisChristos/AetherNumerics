import math
from ..sdk import register
from .common import fail,outcome,scalar_eval

@register("derivative","central","forward","backward","second","richardson")
def derivative(p,c):
    q=p.inputs;m=p.method.id;f=scalar_eval(q.function,c)
    x=q.point
    def stencil(h,kind):
        a,b=x-h,x+h
        if not math.isfinite(a) or not math.isfinite(b):fail("nonfinite stencil")
        if kind in ("central","second") and (a==x or b==x or abs((x-a)-(b-x))>8*math.ulp(h)):
            # Use explicit actual spacing, reject unequal central stencil.
            if a==x or b==x or x-a!=b-x:fail("unrepresentable or asymmetric central stencil")
        points=([x,b] if kind=="forward" else [a,x] if kind=="backward" else [a,x,b] if kind=="second" else [a,b])
        if len(set(points))!=len(points):fail("unrepresentable step")
        if q.domain and any(not q.domain[0]<=t<=q.domain[1] for t in points):fail("stencil outside declared domain")
        vals=[f(t) for t in points]
        if kind=="second":
            v=(vals[0]-2*vals[1]+vals[2])/((b-x)**2)
        else:v=(vals[-1]-vals[0])/(points[-1]-points[0])
        return v,points,vals
    if m=="richardson":
        if not q.smooth_assumption:fail("Richardson requires declared smooth regime")
        d1,_,_=stencil(q.step,"central");d2,pts,vals=stencil(q.step/2,"central")
        v=(4*d2-d1)/3;diag={"estimated_error":abs(v-d2),"certificate":False}
    else:v,pts,vals=stencil(q.step,m);diag={"certificate":False,"smooth_assumption":q.smooth_assumption}
    diag["actual_stencil"]=pts
    return outcome({"value":v,"nodes":pts,"values":vals},diag,acceptance="estimate_only")
