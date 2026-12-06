import math
import numpy as np
import pytest
from aethernumerics import Result,solve,validate
from aethernumerics.core import canonical,check_json

def problem(x,y):
    return {"id":"f6","kind":"sampled_quadrature","method":{"id":"trapezoid"},"inputs":{"nodes":x,"values":y},"budget":{"max_iterations":100000}}

def test_full_trace_and_identity():
    x=np.linspace(0,1,100000);y=2*x+1
    p=validate(problem(x.tolist(),y.tolist()))
    r=solve(p)
    assert r.problem_digest==p.digest()
    assert r.outputs["nodes"]==x.tolist()
    assert r.outputs["values"]==y.tolist()
    assert r.outputs["contributions"]==(np.diff(x)*(y[1:]/2+y[:-1]/2)).tolist()
    assert r.outputs["value"]==pytest.approx(2,abs=1e-12)
    restored=Result.model_validate_json(canonical(r.model_dump(mode="json",by_alias=True)))
    assert restored.scientific_digest()==r.scientific_digest()
    with pytest.raises(TypeError):r.outputs["nodes"][0]=9
    raw=r.model_dump(mode="json",by_alias=True)
    raw["provenance"]["scientific_problem"]["inputs"]["values"][0]=9
    with pytest.raises(ValueError,match="provenance"):Result.model_validate(raw)

@pytest.mark.parametrize("bad",[True,"1",float("nan"),float("inf"),2**53+1,np.float64(1)])
def test_fast_path_does_not_coerce(bad):
    x=[float(i) for i in range(100)];y=x.copy();y[50]=bad
    with pytest.raises(ValueError):validate(problem(x,y))

def test_guard_equivalence_and_signed_zero():
    for value in ({"a":[0.,-0.,1e-300]*100},[1,True,None,{"x":"α"}],{"nested":[{"a":1.}]}):
        check_json(value);canonical(value)
    for value in ([1.]*100+[float("nan")],{"bad":chr(0xd800)},[float("inf")]):
        with pytest.raises(ValueError):check_json(value)
    r=solve(problem([0.,1.],[-0.,1.]))
    assert math.copysign(1,r.outputs["values"][0])==-1
