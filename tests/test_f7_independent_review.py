"""Independent review reproducers. Numerical acceptance and stop reason are separate."""
import copy
import hashlib
import io
import json
import math
import warnings
import numpy as np
import pytest
from aethernumerics import Result, solve, load_bundle
from aethernumerics.core import Budget,Counter,Stop,canonical
from aethernumerics.gallery import template

def problem(kind,method,inputs,**kwargs):
    return {"id":"review","kind":kind,"method":{"id":method},"inputs":inputs,**kwargs}

def root(method,expr,**kwargs):
    inputs={"function":{"expr":expr}}
    if method=="newton":inputs["initial"]=1.5
    else:inputs["bracket"]=[1.,2.]
    if method=="safeguarded":inputs["derivative"]={"expr":"2*x"}
    return problem("scalar_root",method,inputs,**kwargs)

@pytest.mark.parametrize("method",["bisection","brent","newton","safeguarded"])
@pytest.mark.parametrize("factor",[1.,1e9,1e-9])
def test_root_scale_gate(method,factor):
    p=root(method,f"{factor}*(x*x-2)")
    if method=="safeguarded":p["inputs"]["derivative"]={"expr":f"{factor}*2*x"}
    r=solve(p)
    assert r.termination=="converged" and r.acceptance=="residual_accepted"
    assert r.outputs["root"]==pytest.approx(math.sqrt(2),abs=1e-8)
    expected=abs(factor*(1.5**2-2)) if method=="newton" else 2*abs(factor)
    assert r.diagnostics["residual_scale"]==expected
    assert r.diagnostics["residual_tolerance"]==pytest.approx(1e-9+1e-9*expected)
    assert r.diagnostics["residual"]<=r.diagnostics["residual_tolerance"]

def test_adjacent_bracket_convergence_and_separate_residual_gate():
    lo=math.sqrt(2);hi=math.nextafter(lo,0.)
    # sqrt(2) rounded up; its lower neighbour lies on the other side.
    a,b=sorted((lo,hi))
    p=root("bisection","1e9*(x*x-2)",tolerances={"x_atol":0,"x_rtol":0,"residual_atol":0,"residual_rtol":0})
    p["inputs"]["bracket"]=[a,b]
    r=solve(p)
    assert r.termination=="converged" and r.diagnostics["reason"]=="adjacent float endpoints"
    assert r.acceptance=="rejected" and r.resources["iterations"]==0 and r.resources["evaluations"]==2
    assert r.diagnostics["bracket_width"]==b-a
    # Wider initial scale allows a legitimate residual acceptance even at
    # the floating-point limit; zero position tolerance forces that stop.
    p["inputs"]["bracket"]=[1.,2.];p["tolerances"]["residual_rtol"]=1e-9
    r=solve(p)
    assert r.termination=="converged" and r.acceptance=="residual_accepted"
    assert r.diagnostics["reason"]=="adjacent float endpoints"
    assert r.diagnostics["residual"]<=r.diagnostics["residual_tolerance"]
    p["budget"]={"max_iterations":1}
    r=solve(p);assert r.termination=="max_iterations"

def test_root_discontinuity_and_overflow_scale():
    p=root("bisection","1/x");p["inputs"]["bracket"]=[-1.,1.]
    r=solve(p);assert r.acceptance=="rejected"
    p=root("bisection","a*x",tolerances={"residual_rtol":1e308})
    p["inputs"]["function"]["parameters"]={"a":1e308}
    p["inputs"]["bracket"]=[-1.,1.]
    r=solve(p);assert r.acceptance=="residual_accepted"
    assert r.diagnostics["residual_tolerance_saturated"] and math.isfinite(r.diagnostics["residual_tolerance"])

def test_safeguarded_reuses_rejected_midpoint():
    p=root("safeguarded","x*x-2",budget={"max_iterations":1,"max_evaluations":4})
    p["inputs"]["derivative"]={"expr":".0001"}
    r=solve(p)
    assert r.termination=="max_iterations"
    assert [x for x,_ in r.outputs["evaluations"]]==[1.,2.,1.5]
    assert r.resources["evaluations"]==4 # endpoints, midpoint, derivative
    assert r.outputs["brackets"]==[[1.,2.,1.5,.25]]

@pytest.mark.parametrize("a",[[[1,1],[0,1]],[[1e200,1e200],[0,1e200]],[[1,1],[0,1+1e-12]]])
def test_ill_conditioned_eigenbasis_not_accepted(a):
    r=solve(problem("dense","eig",{"matrix":a}))
    assert r.termination=="completed" and r.acceptance=="candidate_only"
    d=r.diagnostics
    assert d["individual_eigenpair_residuals_accepted"] and not d["eigenvector_basis_accepted"]
    assert d["eigenvector_condition_2"] is None or d["eigenvector_condition_2"]>d["eigenvector_condition_limit"]
    assert not d["diagonalizability_certified"]

@pytest.mark.parametrize("method,a",[("eig",[[1,0],[0,1]]),("eig",[[0,-1],[1,0]]),("eigh",[[2,1],[1,2]])])
def test_independent_eigenbasis_retains_acceptance(method,a):
    r=solve(problem("dense",method,{"matrix":a}))
    assert r.acceptance=="residual_accepted"
    assert r.diagnostics["eigenvector_basis_accepted"]
    assert r.diagnostics["eigenvector_condition_2"]==pytest.approx(1.)

def test_project_listing_isolated_files(tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from aethernumerics.studio.app import create_app
    app=create_app(tmp_path,token="test-token")
    folder=tmp_path/"projects";headers={"X-Numerics-Token":"test-token"}
    (folder/"my project.json").write_text("{}")
    (folder/"broken.json").write_text("{")
    (folder/"wrong.json").write_bytes(canonical(template("Q02").model_dump(mode="json",by_alias=True)))
    (folder/"folder.json").mkdir()
    with TestClient(app,base_url="http://127.0.0.1:8777") as client:
        assert client.post("/api/v1/projects",json=template("Q01").model_dump(mode="json",by_alias=True),headers=headers).status_code==201
        r=client.get("/api/v1/projects",headers=headers)
        assert r.status_code==200 and [x["id"] for x in r.json()]==["Q01"]
        assert client.get("/api/v1/projects/my%20project",headers=headers).status_code==400

def test_adaptive_warnings_distinguished(monkeypatch):
    from scipy import integrate
    real=integrate.quad
    p=problem("quadrature","adaptive",{"function":{"expr":"x*x"},"bounds":[0,1]})
    def unrelated(*a,**k):
        warnings.warn("unrelated API warning",DeprecationWarning)
        return real(*a,**k)
    monkeypatch.setattr(integrate,"quad",unrelated)
    r=solve(p)
    assert r.termination=="completed" and r.outputs["value"]==pytest.approx(1/3)
    assert r.diagnostics["non_integration_warnings"]==[{"category":"DeprecationWarning","message":"unrelated API warning"}]
    def numerical(*a,**k):
        warnings.warn("numerical convergence warning",integrate.IntegrationWarning)
        return real(*a,**k)
    monkeypatch.setattr(integrate,"quad",numerical)
    r=solve(p);assert r.termination=="failed" and r.acceptance=="rejected"
    assert "numerical convergence warning" in r.warnings

def large_sample():
    x=np.linspace(0,1,100000);y=2*x+1;y[0]=-0.
    return problem("sampled_quadrature","trapezoid",{"nodes":x.tolist(),"values":y.tolist()})

def test_budget_named_limit_and_unchanged_default():
    p=large_sample();r=solve(p)
    assert r.termination=="budget_exhausted"
    assert "max_iterations" in r.warnings[0] and "99999" in r.warnings[0] and "10000" in r.warnings[0]
    assert r.diagnostics["budget_exceeded"]==[{"limit":"max_iterations","required":99999,"allowed":10000}]
    for budget,kwargs,name in [(Budget(max_evaluations=1),{"evaluations":2},"max_evaluations"),(Budget(max_memory_bytes=1024),{"memory":1025},"max_memory_bytes")]:
        with pytest.raises(Stop,match=name) as exc:Counter(budget).check(**kwargs)
        assert exc.value.partial["diagnostics"]["budget_exceeded"][0]["limit"]==name
    c=Counter(Budget(wall_seconds=1));c.start-=2
    with pytest.raises(Stop,match="wall_seconds"):c.check()
    p=root("bisection","x*x-2",budget={"max_evaluations":2})
    r=solve(p)
    assert r.diagnostics["budget_exceeded"][0]["limit"]=="max_evaluations" and len(r.outputs["evaluations"])==2

def test_compact_large_bundle_roundtrip_and_size(tmp_path):
    from aethernumerics.cli import main
    p=large_sample();p["budget"]={"max_iterations":100000}
    r=solve(p)
    a=r.export(tmp_path/"legacy")
    b=r.export(tmp_path/"compact",compact=True)
    full=(a/"result.json").stat().st_size;small=(b/"result.json").stat().st_size
    assert full>5_000_000 and small<full*.01
    print(f"F7 compact result JSON: {full} -> {small} bytes; complete bundle: {sum(x.stat().st_size for x in a.iterdir())} -> {sum(x.stat().st_size for x in b.iterdir())} bytes")
    raw=json.loads((b/"result.json").read_bytes())
    assert set(raw["array_links"]["inputs"])=={"nodes","values"}
    assert set(raw["array_links"]["outputs"])=={"nodes","values","contributions"}
    loaded=load_bundle(b)
    assert loaded.scientific_digest()==load_bundle(a).scientific_digest()==r.scientific_digest()
    assert canonical(loaded.provenance)==canonical(r.provenance)
    assert math.copysign(1,loaded.outputs["values"][0])==-1
    assert main(["export",str(b),"--format","json","--out",str(tmp_path/"expanded.json")])==0
    assert Result.model_validate_json((tmp_path/"expanded.json").read_bytes()).scientific_digest()==r.scientific_digest()

def test_compact_tampering_and_exchange(tmp_path):
    from aethernumerics.exchange import pack,verify_exchange
    x=np.linspace(0,1,1024).tolist()
    p=problem("interpolation","linear",{"nodes":x,"values":x,"queries":x})
    r=solve(p);a=r.export(tmp_path/"compact",compact=True)
    packet=pack(a,tmp_path/"exchange")
    assert json.loads((packet/"manifest.json").read_bytes())["schema"]=="numerics.bundle/v1"
    assert verify_exchange(packet).scientific_digest()==r.scientific_digest()
    original=json.loads((a/"result.json").read_bytes())
    manifest=json.loads((a/"manifest.json").read_bytes())
    def change(raw):
        data=canonical(raw);(a/"result.json").write_bytes(data)
        m=copy.deepcopy(manifest);m["files"]["result.json"]=hashlib.sha256(data).hexdigest()
        (a/"manifest.json").write_bytes(canonical(m))
    raw=copy.deepcopy(original);raw["array_links"]["inputs"]["nodes"]="../../outside"
    change(raw)
    with pytest.raises(ValueError):load_bundle(a)
    raw=copy.deepcopy(original);raw["array_links"]["outputs"]["nodes"]="a9999999"
    change(raw)
    with pytest.raises(ValueError):load_bundle(a)
    change(original)
    # Even after rehashing the NPZ at the manifest level, corrupted
    # referenced values must fail the original scientific digest check.
    with np.load(a/"arrays.npz",allow_pickle=False) as z:arrays={key:z[key] for key in z.files}
    key=original["array_links"]["outputs"]["nodes"];arrays[key][0]=.123
    np.savez(a/"arrays.npz",**arrays)
    m=json.loads((a/"manifest.json").read_bytes());m["files"]["arrays.npz"]=hashlib.sha256((a/"arrays.npz").read_bytes()).hexdigest()
    (a/"manifest.json").write_bytes(canonical(m))
    with pytest.raises(ValueError):load_bundle(a)
