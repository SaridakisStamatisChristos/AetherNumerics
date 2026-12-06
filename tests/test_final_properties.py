import math
import numpy as np
import pytest
from hypothesis import given,settings,strategies as st
from aethernumerics import solve
from aethernumerics.gallery import template
from aethernumerics.schemas import schema_for

def raw(i):return template(i).model_dump(mode="json",by_alias=True)
@settings(max_examples=100,deadline=None)
@given(st.integers(1,100),st.integers(1,100))
def test_root_linear(a,b):
    p=raw("R01");p.pop("reference",None)
    root=b/a;p["inputs"]={"function":{"expr":"a*x-b","parameters":{"a":a,"b":b}},"bracket":[root-1,root+1]}
    r=solve(p);assert r.acceptance=="residual_accepted";assert r.outputs["root"]==pytest.approx(root,abs=1e-8)
@settings(max_examples=100,deadline=None)
@given(st.floats(-2,2,allow_nan=False,allow_infinity=False),st.floats(-2,2,allow_nan=False,allow_infinity=False))
def test_derivative_linear(a,x):
    p=raw("P04");p.pop("reference",None)
    p["inputs"]={"function":{"expr":"a*x+1","parameters":{"a":a}},"point":x,"step":1e-3}
    assert solve(p).outputs["value"]==pytest.approx(a,abs=1e-11)
@settings(max_examples=100,deadline=None)
@given(st.integers(1,20),st.floats(-3,3,allow_nan=False,allow_infinity=False))
def test_ivp_constant(n,a):
    p=raw("O01");p.pop("reference",None)
    p["inputs"]={"functions":[{"expr":"a","variables":["t","y"],"parameters":{"a":a}}],"initial":[1],"t_span":[0,1],"step":1/n}
    r=solve(p);assert r.outputs["states"][-1][0]==pytest.approx(1+a,abs=1e-12)
@settings(max_examples=100,deadline=None)
@given(st.integers(2,30),st.floats(-5,5,allow_nan=False,allow_infinity=False))
def test_poisson_linear(n,a):
    p=raw("D02");p.pop("reference",None);p["inputs"]={"source":{"expr":"0"},"panels":n,"boundary":[0,a]}
    r=solve(p);assert np.allclose(r.outputs["solution"],a*np.asarray(r.outputs["nodes"]),atol=1e-10)
@settings(max_examples=100,deadline=None)
@given(st.integers(1,50),st.booleans())
def test_schema_agreement(n,valid):
    import jsonschema
    from aethernumerics import Problem
    p=raw("Q01");p["inputs"]["panels"]=n if valid else "not a count"
    schema=schema_for("problem")
    if valid:
        jsonschema.validate(p,schema);Problem.model_validate(p)
    else:
        with pytest.raises(jsonschema.ValidationError):jsonschema.validate(p,schema)
        with pytest.raises(ValueError):Problem.model_validate(p)
@settings(max_examples=100,deadline=None)
@given(st.integers(1,40),st.floats(-3,3,allow_nan=False,allow_infinity=False))
def test_sparse_diagonal(n,a):
    p={"id":"s","kind":"sparse","method":{"id":"sparse-direct"},"inputs":{"shape":[n,n],"rowptr":list(range(n+1)),
        "indices":list(range(n)),"data":[2.]*n,"rhs":[2*a]*n}}
    r=solve(p);assert r.acceptance=="residual_accepted";assert r.outputs["solution"]==pytest.approx([a]*n)
