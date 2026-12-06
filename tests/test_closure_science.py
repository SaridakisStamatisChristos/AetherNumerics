import math
import numpy as np
import pytest
from aethernumerics import solve,compare
from aethernumerics.gallery import template
from aethernumerics.laboratories import runge_study,conditioning_study,derivative_study,heat_refinement

def raw(i):return template(i).model_dump(mode="json",by_alias=True)

def test_runge_and_conditioning():
    s=runge_study()
    assert len(s["rows"])==2 and s["rows"][1]["error_inf"]<s["rows"][0]["error_inf"]
    assert s["rows"][0]["result"]["diagnostics"]["nodal_error"]<1e-12
    c=conditioning_study(8)
    a,b=c["rows"]
    assert b["forward_error_inf_vs_original"]>a["forward_error_inf_vs_original"]
    assert b["backward_error"]<1e-12
    d=derivative_study()
    assert d["minimum_observed_error_level"] is not None
    assert d["study"]["slope"]==pytest.approx(2,abs=.02)
    assert d["study"]["failure_count"]>=1

def test_heat_temporal_spatial():
    s=heat_refinement("temporal")["study"]
    assert s["failure_count"]==0 and s["slope"]==pytest.approx(1,abs=.1)
    s=heat_refinement("spatial")["study"]
    assert s["failure_count"]==0 and s["slope"]==pytest.approx(2,abs=.2)

def test_live_adaptive_iteration_budget():
    p=raw("O01");p["method"]["id"]="rk45";p["budget"]["max_iterations"]=2
    r=solve(p)
    assert r.termination=="budget_exhausted"
    assert len(r.outputs["accepted_times"])==3
    assert r.trace["completeness"]=="partial"

def test_reverse_and_events():
    p=raw("O03");p["reference"]=None;p["inputs"]["initial"]=[4];p["inputs"]["t_span"]=[4,0];p["inputs"]["events"][0]["direction"]=-1
    r=solve(p);assert r.diagnostics["terminal_event"] and r.outputs["accepted_times"][-1]==pytest.approx(2,abs=1e-8)
    p["inputs"]["events"][0]["direction"]=1
    assert not solve(p).diagnostics["terminal_event"]
    p=raw("O01");p["inputs"]["t_span"]=[1,0];p["inputs"]["step"]=.3
    r=solve(p);assert r.outputs["accepted_times"][-1]==0
    assert r.outputs["states"][-1][0]==pytest.approx(math.e,abs=.001)

def test_least_squares_wide_and_inconsistent():
    p={"id":"wide","kind":"dense","method":{"id":"least-squares"},"inputs":{"matrix":[[1,1,0],[0,0,1]],"rhs":[2,3]}}
    r=solve(p);assert r.acceptance=="residual_accepted";assert np.allclose(r.outputs["solution"],[1,1,3])
    assert r.diagnostics["nullspace_projection_inf"]<1e-12
    p["inputs"]={"matrix":[[1],[1]],"rhs":[1,3]}
    r=solve(p);assert r.acceptance=="residual_accepted";assert np.linalg.norm(r.outputs["residual"])>1
    assert r.diagnostics["normal_residual_inf"]<1e-12

def test_tolerance_axis():
    p=raw("O01");p["method"]["id"]="rk45"
    p["inputs"]["max_step"]=1
    r=compare({"base":p,"parameter":"tolerances.rtol","levels":[1e-3,1e-5,1e-7],"norm":"linf","refinement":"level"})
    assert not r["failure_count"]
    assert r["rows"][0]["result"]["provenance"]["tolerances"]["rtol"]==1e-3

def test_run_identity():
    p=template("Q01");a=solve(p);b=solve(p)
    assert a.run_id!=b.run_id
    assert a.scientific_digest()==b.scientific_digest()
