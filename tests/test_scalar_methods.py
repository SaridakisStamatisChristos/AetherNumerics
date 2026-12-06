import math
import numpy as np
import pytest
from aethernumerics import solve

def run(kind,method,inputs,**kwargs):
    return solve({"id":"fixture","kind":kind,"method":{"id":method},"inputs":inputs,**kwargs})

def q(expr,method,n=32,bounds=(0,1)):
    return run("quadrature",method,{"function":{"expr":expr},"bounds":bounds,"panels":n})

def test_quadrature():
    assert q("x*x","simpson").outputs["value"]==pytest.approx(1/3,abs=1e-14)
    for k in range(8):
        assert q(f"x**{k}","gauss-legendre",4).outputs["value"]==pytest.approx(1/(k+1),abs=1e-12)
    assert q("sin(x)","adaptive",bounds=(0,math.pi)).outputs["value"]==pytest.approx(2,abs=1e-10)
    assert q("x*x","simpson",bounds=(1,0)).outputs["value"]==pytest.approx(-1/3)
    assert q("1/x","trapezoid",bounds=(0,0)).outputs["value"]==0
    assert q("x*x","simpson",3).acceptance=="rejected"

def test_trapezoid_property():
    rng=np.random.default_rng(716)
    for _ in range(100):
        x=np.r_[0,np.sort(rng.uniform(0,1,7)),1];a,b=rng.normal(size=2)
        r=run("sampled_quadrature","trapezoid",{"nodes":x.tolist(),"values":(a*x+b).tolist()})
        assert r.outputs["value"]==pytest.approx(a/2+b,abs=1e-12)

def test_interpolation():
    x=[0,1,2,3];z=np.linspace(0,3,121)
    for m in ("linear","pchip","cubic","barycentric"):
        r=run("interpolation",m,{"nodes":x,"values":[1,3,5,7],"queries":z.tolist()})
        assert np.allclose(r.outputs["approximation"],2*z+1)
    r=run("interpolation","pchip",{"nodes":x,"values":[0,1,1.1,4],"queries":z.tolist()})
    assert np.min(np.diff(r.outputs["approximation"]))>=-1e-14
    r=run("interpolation","linear",{"nodes":x,"values":x,"queries":[-1]})
    assert r.acceptance=="rejected"

def test_root():
    for m in ("bisection","brent","newton"):
        r=run("scalar_root",m,{"function":{"expr":"x*x-2"},"bracket":[1,2],"initial":1.5})
        assert r.acceptance=="residual_accepted"
        assert r.outputs["root"]==pytest.approx(math.sqrt(2),abs=1e-9)
    r=run("scalar_root","bisection",{"function":{"expr":"1/x"},"bracket":[-1,1]})
    assert r.acceptance=="rejected"
    r=run("scalar_root","bisection",{"function":{"expr":"x*x-2"},"bracket":[1,2]},budget={"max_evaluations":2})
    assert r.termination=="budget_exhausted"

def test_derivative():
    r=run("derivative","central",{"function":{"expr":"sin(x)"},"point":.3,"step":1e-4})
    assert r.outputs["value"]==pytest.approx(math.cos(.3),abs=1e-7)
    r=run("derivative","central",{"function":{"expr":"sin(x)"},"point":1.,"step":2**-60})
    assert r.acceptance=="rejected"
