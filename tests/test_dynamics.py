import math
import numpy as np
import pytest
from aethernumerics import solve
from aethernumerics.methods.stability import amplification
from aethernumerics.experiments import observed_orders,compare

def run(kind,method,inputs):
    return solve({"id":"dynamics","kind":kind,"method":{"id":method},"inputs":inputs})

def test_fixed_orders():
    for method,expected in [("euler",1),("rk4",4)]:
        errors=[];hs=[.1,.05,.025,.0125]
        for h in hs:
            r=run("ivp",method,{"functions":[{"expr":"-y","variables":["t","y"]}],"initial":[1],"t_span":[0,1],"step":h})
            assert r.outputs["accepted_times"][-1]==1
            errors.append(abs(r.outputs["states"][-1][0]-math.exp(-1)))
        assert observed_orders(hs,errors)[-1]==pytest.approx(expected,abs=.1)

def test_event():
    r=run("ivp","rk45",{"functions":[{"expr":"1","variables":["t","y"]}],"initial":[0],"t_span":[0,4],
        "sampling":[0,1,2,3,4],"events":[{"function":{"expr":"y-2","variables":["t","y"]},"direction":1,"terminal":True}]})
    assert r.diagnostics["terminal_event"]
    assert r.outputs["accepted_times"][-1]==pytest.approx(2,abs=1e-8)
    assert max(r.outputs["times"])<=r.outputs["accepted_times"][-1]
    assert len(r.outputs["accepted_times"])!=len(r.outputs["times"])

def test_stiff():
    r=run("ivp","radau",{"functions":[{"expr":"-y","variables":["t","y","z"]},{"expr":"-100*z","variables":["t","y","z"]}],
                         "initial":[1,1],"t_span":[0,1],"sampling":[0,.1,.2,1]})
    assert r.acceptance!="rejected"
    assert np.allclose(r.outputs["states"],np.exp(-np.outer(r.outputs["times"],[1,100])),atol=1e-6)

def test_poisson_order_and_boundary():
    errs=[]
    for n in (16,32,64):
        r=run("poisson","finite-difference",{"source":{"expr":"pi*pi*sin(pi*x)","parameters":{"pi":math.pi}},"panels":n})
        assert r.acceptance=="residual_accepted"
        errs.append(np.max(np.abs(np.asarray(r.outputs["solution"])-np.sin(math.pi*np.asarray(r.outputs["nodes"])))))
    assert observed_orders([1/16,1/32,1/64],errs)[-1]==pytest.approx(2,abs=.02)
    r=run("poisson","finite-difference",{"source":{"expr":"0"},"boundary":[1,3]})
    assert np.allclose(r.outputs["solution"],1+2*np.asarray(r.outputs["nodes"]))

def test_heat():
    base={"initial":{"expr":"sin(pi*x)","parameters":{"pi":math.pi}},"panels":16,"step":.001,"final_time":.003}
    for m in ("ftcs","backward-euler"):
        r=run("heat",m,base)
        assert r.outputs["times"][-1]==.003
        lam=4*16**2*math.sin(math.pi/32)**2
        amp=1-.001*lam if m=="ftcs" else 1/(1+.001*lam)
        assert np.allclose(r.outputs["solution"],np.sin(math.pi*np.asarray(r.outputs["nodes"]))*amp**3,atol=1e-12)
    assert run("heat","ftcs",base|{"step":.003}).acceptance=="rejected"

def test_stability():
    assert abs(amplification(-3,"euler"))==2
    assert amplification(-2,"rk4")==pytest.approx(1/3)
    assert amplification(-3,"backward-euler")==.25
    assert observed_orders([1,.5,.25],[1,.25,.0625])==[2,2]
    assert observed_orders([1,.5],[1,0])==[None]

def test_comparison():
    p={"id":"q","kind":"quadrature","method":{"id":"trapezoid"},"inputs":{"function":{"expr":"x*x"},"bounds":[0,1],"panels":8}}
    r=compare({"base":p,"parameter":"panels","levels":[8,16,32],"reference":1/3})
    assert r["slope"]==pytest.approx(2,abs=1e-9)
