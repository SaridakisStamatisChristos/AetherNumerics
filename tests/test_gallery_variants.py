import pytest
import numpy as np
from aethernumerics import solve
from aethernumerics.gallery import template

@pytest.mark.parametrize("id,params",[("Q04",{"degree":5}),("P01",{"degree":12,"family":"chebyshev-lobatto"}),("P03",{"samples":20}),("L01",{"perturbation":.01}),("L02",{"n":6}),("L04",{"n":31}),("O02",{"omega":2}),("O03",{"level":1.5}),("O04",{"rate":50})])
def test_variant(id,params):
    p=template(id,**params);r=solve(p);old=solve(template(id))
    assert p.digest()!=template(id).digest()
    assert r.acceptance!="rejected",(id,r.warnings,r.diagnostics)
    assert r.diagnostics["reference_status"]=="compared",(id,r.diagnostics)
    assert r.outputs!=old.outputs
    if id=="Q04":assert r.outputs["value"]==pytest.approx(1/6,abs=1e-12)
    if id=="O03":assert r.outputs["accepted_times"][-1]==pytest.approx(1.5,abs=1e-8)
    if id=="L02":assert len(r.outputs["solution"])==6

def test_invalid_variant():
    with pytest.raises(ValueError):template("P01",degree=2.5)
    with pytest.raises(ValueError):template("L04",n=500000)
    with pytest.raises(ValueError):template("Q04",other=1)
