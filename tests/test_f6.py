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

def test_binary_snapshot_is_immutable_and_preserves_every_digest(tmp_path):
    from aethernumerics import prepare_arrays,load_bundle
    x=np.linspace(0,1,100000);y=2*x+1;y[0]=-0.
    p=problem(x.tolist(),y.tolist())
    expected=solve(p)
    snapshot=prepare_arrays(problem(x,y))
    assert snapshot.buffer_bytes==1600000
    assert snapshot.problem_digest==expected.problem_digest
    assert snapshot.to_problem().digest()==expected.problem_digest
    x[:]=99;y[:]=88
    with pytest.raises(ValueError):snapshot.array("nodes").setflags(write=True)
    view=snapshot.array("nodes");view.shape=(100,1000)
    assert snapshot.array("nodes").shape==(100000,)
    r=solve(snapshot)
    assert r.scientific_digest()==expected.scientific_digest()
    assert r.outputs==expected.outputs
    assert load_bundle(r.export(tmp_path/"bundle")).scientific_digest()==expected.scientific_digest()
    assert solve(snapshot,cancel=lambda:True).termination=="cancelled"
    raw=r.model_dump(mode="json",by_alias=True)
    raw["provenance"]["scientific_problem"]["inputs"]["values"][0]=0.
    with pytest.raises(ValueError,match="provenance"):Result.model_validate(raw)
    with pytest.raises(ValueError,match="byte mismatch"):snapshot._verify_provenance(raw["provenance"]["scientific_problem"])

@pytest.mark.parametrize("kind,method",[
    ("sampled_quadrature","simpson"),("interpolation","linear"),("interpolation","pchip"),
    ("interpolation","cubic"),("interpolation","barycentric"),("approximation","chebyshev")])
def test_prepared_method_family_parity(kind,method):
    from aethernumerics import prepare_arrays
    x=np.linspace(0,1,9);y=x*x
    q=problem(x.tolist(),y.tolist());q["kind"]=kind;q["method"]["id"]=method
    if kind!="sampled_quadrature":q["inputs"]["queries"]=[0.,.1,.7,1.]
    a=solve(q);b=solve(prepare_arrays(q))
    assert a.acceptance!="rejected"
    assert a.scientific_digest()==b.scientific_digest()
    assert a.outputs==b.outputs

@pytest.mark.parametrize("v",[np.array([0,1]),np.array([0.,1.],dtype=np.float32),np.array([0.,np.inf]),np.ones((2,2)),np.ma.array([0.,1.],mask=[False,True])])
def test_prepared_rejects_nonbinary64_or_invalid_array(v):
    from aethernumerics import prepare_arrays
    with pytest.raises(ValueError):prepare_arrays(problem(v,[0.,1.]))

def test_prepared_strided_endian_and_budget():
    from aethernumerics import prepare_arrays
    x=np.arange(20,dtype=">f8")[::2];y=x*x
    q=problem(x,y);q["budget"]["max_iterations"]=1
    a=prepare_arrays(q)
    assert a.array("nodes").tolist()==x.tolist()
    assert solve(a).termination=="budget_exhausted"

def test_prepared_identity_diagnostic():
    from aethernumerics import prepare_arrays
    q=problem([0.,.5,1.],[1.,2.,3.])
    a=solve(q);b=solve(prepare_arrays(q))
    A=a.model_dump(mode="json",by_alias=True,exclude={"resources","run_id","started_utc","finished_utc"})
    B=b.model_dump(mode="json",by_alias=True,exclude={"resources","run_id","started_utc","finished_utc"})
    A["provenance"].pop("presentation_digest",None);B["provenance"].pop("presentation_digest",None)
    assert A==B
    assert canonical(A)==canonical(B)
    assert a.scientific_digest()==b.scientific_digest()

@pytest.mark.parametrize("explicit",[None,30,30.0,12.5])
def test_prepared_preserves_default_and_explicit_numeric_encoding(explicit):
    from aethernumerics import prepare_arrays
    q=problem([0.,.5,1.],[1.,2.,3.])
    if explicit is not None:q["budget"]["wall_seconds"]=explicit
    for p in (q,validate(q)):
        a=solve(p);b=solve(prepare_arrays(p))
        assert a.problem_digest==b.problem_digest
        assert canonical(a.provenance["scientific_problem"])==canonical(b.provenance["scientific_problem"])
        assert a.scientific_digest()==b.scientific_digest()
