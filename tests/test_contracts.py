import math
import numpy as np
import pytest
from hypothesis import given,settings,strategies as st
from aethernumerics import Problem,solve,validate
from aethernumerics.gallery import template

def raw(id):return template(id).model_dump(mode="json",by_alias=True)

def test_immutable():
    p=template("Q01");r=solve(p)
    with pytest.raises(TypeError):p.units["x"]="m"
    with pytest.raises(TypeError):r.outputs["value"]=9
    with pytest.raises(TypeError):r.outputs["nodes"].append(3)

def test_invalid_input():
    p=raw("Q01");p["inputs"]["panels"]=True
    with pytest.raises(ValueError):validate(p)
    p=raw("Q01");p["inputs"]["function"]["expr"]="x**100000"
    with pytest.raises(ValueError):validate(p)
    p=raw("Q01");p["inputs"]["function"]["expr"]="x +"
    with pytest.raises(ValueError):validate(p)

def test_csr_duplicate():
    p={"id":"coo","kind":"sparse","method":{"id":"cg"},"inputs":{"shape":[2,2],"rows":[0,0,1],"columns":[0,0,1],
        "data":[1,1,3],"rhs":[2,3],"structure":"spd"}}
    r=solve(p);assert np.allclose(r.outputs["solution"],[1,1])

def test_clamped_cubic():
    p=raw("P02");p.pop("reference",None);p["method"]["id"]="cubic"
    p["inputs"]={"nodes":[0,1,2],"values":[0,1,8],"queries":[.5,1.5],"boundary":"clamped","endpoint_slopes":[0,12]}
    assert solve(p).outputs["approximation"]==pytest.approx([.125,3.375])

def test_fixed_stability_guard():
    p=raw("O01");p["method"]["id"]="euler";p["inputs"]["step"]=1
    p["inputs"]["test_lambda"]=-3;p["inputs"]["stability_guard"]=True
    assert solve(p).acceptance=="rejected"

def test_partial_pole():
    r=solve(template("R02"))
    assert r.acceptance=="rejected"
    assert len(r.outputs["evaluations"])==2

@settings(max_examples=100,deadline=None)
@given(st.floats(-10,10,allow_nan=False,allow_infinity=False),st.floats(-10,10,allow_nan=False,allow_infinity=False))
def test_affine_integration(a,b):
    p=raw("Q01");p.pop("reference",None);p["inputs"]["function"]={"expr":"a*x+b","parameters":{"a":a,"b":b}}
    r=solve(p)
    assert r.outputs["value"]==pytest.approx(a/2+b,abs=1e-11)

@settings(max_examples=100,deadline=None)
@given(st.integers(1,1000),st.integers(1,1000))
def test_diagonal_scale(a,b):
    p=raw("L01");p.pop("reference",None)
    p["inputs"]["matrix"]=[[a,0],[0,b]];p["inputs"]["rhs"]=[2*a,-3*b]
    assert solve(p).outputs["solution"]==pytest.approx([2,-3],abs=1e-12)

@settings(max_examples=100,deadline=None)
@given(st.floats(-1,1,allow_nan=False,allow_infinity=False))
def test_interpolation_affine(x):
    p=raw("P02");p["method"]["id"]="linear"
    p["inputs"]={"nodes":[-1,1],"values":[-1,3],"queries":[x]}
    assert solve(p).outputs["approximation"][0]==pytest.approx(2*x+1,abs=1e-12)
