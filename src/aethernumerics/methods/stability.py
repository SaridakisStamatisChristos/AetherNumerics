import numpy as np
from ..sdk import register
from .common import arr,fail,outcome

def amplification(z,method):
    z=np.asarray(z)
    if method=="euler":return 1+z
    if method=="rk4":return 1+z+z*z/2+z**3/6+z**4/24
    if method=="backward-euler":
        with np.errstate(divide="ignore",invalid="ignore"):return 1/(1-z)
    raise ValueError("unknown stability method")

@register("stability","euler","rk4","backward-euler")
def stability(p,c):
    q=p.inputs
    if q.real[0]>=q.real[1] or q.imag[0]>=q.imag[1]:fail("invalid stability domain")
    c.check(memory=q.points*q.points*64)
    x=np.linspace(*q.real,q.points);y=np.linspace(*q.imag,q.points)
    z=x[None,:]+1j*y[:,None];mag=abs(amplification(z,p.method.id));valid=np.isfinite(mag)
    values=[[float(v) if ok else None for v,ok in zip(row,mask)] for row,mask in zip(mag,valid)]
    return outcome({"real":arr(x),"imag":arr(y),"magnitude":values,"validity":valid.tolist(),"stable":(valid&(mag<=1)).tolist()},
                   {"boundary":"|R(z)|=1","scope":"linear scalar test equation","invalid_count":int(np.count_nonzero(~valid))})
