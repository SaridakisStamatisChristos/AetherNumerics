import math
from ..sdk import register
from .common import fail,outcome,scalar_eval

@register("derivative","central","forward","backward","second","richardson")
def derivative(p,c):
    q=p.inputs;m=p.method.id;f=scalar_eval(q.function,c);x=q.point
    def stencil(h,kind):
        a,b=x-h,x+h
        if not math.isfinite(a) or not math.isfinite(b):fail("nonfinite stencil")
        points=([x,b] if kind=="forward" else [a,x] if kind=="backward" else [a,x,b])
        if len(set(points))!=len(points):fail("unrepresentable step")
        if q.domain and any(not q.domain[0]<=t<=q.domain[1] for t in points):fail("stencil outside declared domain")
        vals=[f(t) for t in points]
        if kind in ("second","central"):
            ha,hb=x-a,b-x
            l=(vals[1]-vals[0])/ha;r=(vals[2]-vals[1])/hb
            # Nonuniform three-point weights use actual representable spacing.
            v=2*(r-l)/(ha+hb) if kind=="second" else (hb/(ha+hb))*l+(ha/(ha+hb))*r
        else:v=(vals[-1]-vals[0])/(points[-1]-points[0])
        return v,points,vals
    if m=="richardson":
        if not q.smooth_assumption:fail("Richardson requires declared smooth regime")
        d1,p1,_=stencil(q.step,"central");d2,pts,vals=stencil(q.step/2,"central")
        # Reject when float representability makes the requested ratio materially different.
        ratio=(p1[-1]-p1[0])/(pts[-1]-pts[0])
        if abs(ratio-2)>1e-8:fail("actual refinement ratio incompatible with Richardson")
        v=(ratio**2*d2-d1)/(ratio**2-1);diag={"estimated_error":abs(v-d2),"certificate":False}
    else:v,pts,vals=stencil(q.step,m);diag={"certificate":False,"smooth_assumption":q.smooth_assumption}
    diag.update({"actual_stencil":pts,"requested_step":q.step,"actual_spacings":[b-a for a,b in zip(pts,pts[1:])],
                 "differentiability_certified":False,"smooth_assumption":q.smooth_assumption})
    return outcome({"value":v,"nodes":pts,"values":vals},diag,acceptance="estimate_only")
