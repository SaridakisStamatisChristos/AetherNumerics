import numpy as np
from scipy.interpolate import PchipInterpolator,CubicSpline,BarycentricInterpolator
from numpy.polynomial import Chebyshev
from ..sdk import register
from .common import arr,fail,outcome,infnorm,array_input

@register("interpolation","linear","pchip","cubic","barycentric")
def interpolate(p,c):
    q=p.inputs;m=p.method.id
    x=array_input(q,c,"nodes");y=array_input(q,c,"values");z=array_input(q,c,"queries")
    c.check(memory=(len(x)+len(z))*48,iterations=len(z))
    if not q.extrapolate and (z.min()<x[0] or z.max()>x[-1]):fail("query outside interpolation support")
    span=x[-1]/2-x[0]/2
    spacing=np.diff(x)
    if not np.all(np.isfinite(spacing)) or not np.isfinite(span) or span<=0:fail("unrepresentable knot geometry")
    relative_spacing=float(np.min(spacing/2)/span)
    near=relative_spacing<=32*np.finfo(float).eps
    if m=="barycentric" and near:fail("near-duplicate knots: barycentric interpolation is ill-conditioned")
    if m=="linear":
        v=np.interp(z,x,y)
        if q.extrapolate:
            left=z<x[0];right=z>x[-1]
            v[left]=y[0]+(z[left]-x[0])*(y[1]-y[0])/(x[1]-x[0])
            v[right]=y[-1]+(z[right]-x[-1])*(y[-1]-y[-2])/(x[-1]-x[-2])
        nodal=y.copy()
    else:
        if m=="pchip":f=PchipInterpolator(x,y,extrapolate=q.extrapolate)
        elif m=="cubic":
            if q.boundary=="clamped":
                if q.endpoint_slopes is None:fail("clamped cubic requires explicit endpoint slopes")
                bc=((1,q.endpoint_slopes[0]),(1,q.endpoint_slopes[1]))
            elif q.boundary=="periodic":
                if y[0]!=y[-1]:fail("periodic cubic requires exact matching endpoint values")
                bc="periodic"
            else:bc=q.boundary
            f=CubicSpline(x,y,bc_type=bc,extrapolate=q.extrapolate)
        else:
            if len(x)>65:fail("barycentric degree cap")
            f=BarycentricInterpolator(x,y,random_state=0)
        v=f(z);nodal=f(x)
    diagnostics={"nodal_error":infnorm(nodal-y),"min_node_spacing":float(np.min(spacing)),"relative_min_node_spacing":relative_spacing,"near_duplicate_knots":bool(near),"extrapolation":q.extrapolate}
    if m=="cubic":diagnostics["endpoint_second_derivatives"]=arr(f([x[0],x[-1]],2))
    return outcome({"nodes":arr(x),"values":arr(y),"queries":arr(z),"approximation":arr(v)},diagnostics,warnings=("Near-duplicate knots; accuracy may be degraded.",) if near else ())

@register("approximation","chebyshev")
def approximate(p,c):
    q=p.inputs
    x=array_input(q,c,"nodes");y=array_input(q,c,"values");z=array_input(q,c,"queries")
    if q.degree>=len(x):fail("degree must be smaller than training count")
    if z.min()<x[0] or z.max()>x[-1]:fail("approximation query outside mapped domain")
    c.check(memory=(len(x)*(q.degree+1)+len(z))*16,iterations=len(z))
    poly=Chebyshev.fit(x,y,q.degree,domain=[x[0],x[-1]])
    return outcome({"nodes":arr(x),"values":arr(y),"queries":arr(z),"approximation":arr(poly(z)),"coefficients":arr(poly.coef),"domain":arr(poly.domain)},
                   {"training_error":infnorm(poly(x)-y),"basis":"Chebyshev","off_grid_reference_error":None})
