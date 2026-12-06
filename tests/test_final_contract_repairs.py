import math
import numpy as np
import pytest
from aethernumerics import solve,compare
from aethernumerics.gallery import template
from aethernumerics.experiments import ExperimentPlan,child_error,summarize
from aethernumerics.core import Result
from aethernumerics.methods.stability import amplification

def raw(i):return template(i).model_dump(mode="json",by_alias=True)

def test_common_grid_terminal_truncation_not_comparable():
    p=raw("O03")
    plan=ExperimentPlan(base=p,parameter="max_step",levels=[.1,.2,.3],norm="linf",error_scope="common_grid",common_grid=[0,1,2,3,4],refinement="level")
    study=compare(plan)
    assert study["failure_count"]==3 and study["slope"] is None
    assert all(row["result"]["diagnostics"]["terminal_event"] for row in study["rows"])
    assert all(row["result"]["outputs"]["times"][-1]<=2 for row in study["rows"])

def test_final_time_cannot_compare_early_terminal_state():
    p=raw("O03")
    plan=ExperimentPlan(base=p,parameter="max_step",levels=[.1,.2,.3],norm="linf",error_scope="final_time",refinement="level")
    assert child_error(plan,solve(p)) is None

def test_convergence_window_and_analytic_contour():
    plan=ExperimentPlan(base=raw("Q01"),parameter="panels",levels=[8,16,32,64],reference=1/3,slope_window=[0,3])
    rows=[{"error":(1/n)**3} for n in [8,16,32,64]]
    assert summarize(plan,rows)["slope"]==pytest.approx(3)
    rows[1]["error"]=0
    assert summarize(plan,rows)["slope"] is None
    for theta in np.linspace(0,2*np.pi,100):
        z=-1+np.exp(1j*theta)
        assert abs(amplification(z,"euler"))==pytest.approx(1,abs=1e-14)
        z=1+np.exp(1j*theta)
        assert abs(amplification(z,"backward-euler"))==pytest.approx(1,abs=1e-14)

def test_near_duplicate_barycentric():
    p=raw("P01");p["reference"]=None
    p["inputs"].update(nodes=[0,1e-17,1],values=[0,1e-17,1],queries=[.5])
    assert solve(p).acceptance=="rejected"
    p["method"]["id"]="linear"
    r=solve(p);assert r.outputs["approximation"]==[.5] and r.diagnostics["near_duplicate_knots"]

def test_ordered_state_variables_and_root_variables():
    p=raw("O02");p["inputs"]["functions"][1]["variables"]=["t","v","x"]
    assert solve(p).acceptance=="rejected"
    p=raw("R03");p["inputs"]["functions"][1]["variables"]=["y","x"]
    assert solve(p).acceptance=="rejected"

def test_simultaneous_terminal_endpoint_metadata():
    p=raw("O03");p["reference"]=None
    p["inputs"]["events"].append({"function":{"expr":"y-2","variables":["t","y"]},"direction":1,"terminal":True})
    r=solve(p);assert r.diagnostics["terminal_event"]
    assert r.outputs["accepted_times"][-1]==pytest.approx(2,abs=1e-8)
    assert all(t<=r.outputs["accepted_times"][-1] for e in r.outputs["events"] for t in e["times"])
    for item in r.diagnostics["terminal_endpoint_coincidences"]:
        assert not item["direction_verified"] and item["time"]==r.outputs["accepted_times"][-1]

def test_event_render_uses_actual_event_coordinates(tmp_path):
    from aethernumerics.render import plot_series,render
    r=solve(template("O03"))
    series=plot_series(r,"events")
    events=[s for s in series if s.get("scatter")]
    assert len(events)==1
    assert events[0]["x"]==r.outputs["events"][0]["times"]
    assert events[0]["y"]==[v[0] for v in r.outputs["events"][0]["states"]]
    render(r,{"width":640,"height":480,"view":"events"},tmp_path/"events.svg")

def test_complex_rhs_provenance_and_presentation_identity():
    from aethernumerics.core import Problem
    p={"id":"complex-rhs","kind":"dense","method":{"id":"solve"},"inputs":{"matrix":[[2]],"rhs":[{"re":2,"im":4}]}}
    a=solve(p);assert a.provenance["dtype"]=="complex128"
    p["title"]="Display only";b=solve(p)
    assert a.scientific_digest()==b.scientific_digest()
    assert a.provenance["presentation_digest"]!=b.provenance["presentation_digest"]

def test_neutral_fields_events_and_spectral_exchange():
    from aethernumerics.exchange import derive
    r=solve(template("D01"))
    f=derive(r)["mathstudio-series.json"]["fields"][0]
    assert f["values"]==r.outputs["states"] and f["time"]==r.outputs["times"]
    assert f["shape"]==[len(r.outputs["times"]),len(r.outputs["nodes"])]
    r=solve(template("S01"))
    f=derive(r)["mathstudio-series.json"]["fields"][0]
    assert f["validity"]==r.outputs["validity"] and f["values"]==r.outputs["magnitude"]
    r=solve(template("R01"))
    assert any(v["role"]=="observed function evaluations" for v in derive(r)["mathstudio-series.json"]["series"])

def test_structural_preflight_rejects_mismatched_shapes_before_solver():
    from aethernumerics import validate
    from aethernumerics.validation import StructuralError
    p=raw("L01");p["inputs"]["rhs"]=[1]
    with pytest.raises(StructuralError,match="inputs.rhs"):validate(p)
    r=solve(p);assert r.termination=="invalid_domain" and r.diagnostics["field_path"]=="inputs.rhs"
    p=raw("O04");p["inputs"]["jacobian_sparsity"]=[[True]]
    with pytest.raises(StructuralError,match="inputs.jacobian_sparsity"):validate(p)
    assert solve(p).termination=="invalid_domain"
    p=raw("L04");p["inputs"]["indices"][0]=1000
    with pytest.raises(StructuralError,match="inputs.indices"):validate(p)
    assert solve(p).acceptance=="rejected"

def test_schema_and_runtime_reject_unknown_method_options():
    import jsonschema
    from aethernumerics import validate
    from aethernumerics.schemas import schema_for
    p=raw("Q01");p["method"]["options"]={"hidden":True}
    with pytest.raises(jsonschema.ValidationError):jsonschema.validate(p,schema_for("problem"))
    with pytest.raises(ValueError):validate(p)

def test_scholar_packet_has_hash_bound_original_problem(tmp_path):
    import hashlib,json
    from aethernumerics.core import canonical
    from aethernumerics.exchange import pack,verify_exchange
    p=template("Q01");r=solve(p)
    root=pack(r.export(tmp_path/"bundle"),tmp_path/"exchange")
    s=json.loads((root/"scholar-evidence.json").read_bytes())
    assert s["scientific_problem"]["inputs"]["function"]["expr"]=="x*x"
    assert hashlib.sha256(canonical(s["scientific_problem"])).hexdigest()==r.problem_digest
    assert verify_exchange(root).scientific_digest()==r.scientific_digest()

def test_legacy_exchange_consumer_revision(tmp_path):
    import json,hashlib
    from aethernumerics.core import canonical
    from aethernumerics.exchange import pack,verify_exchange,derive
    r=solve(template("R01"));root=pack(r.export(tmp_path/"bundle"),tmp_path/"exchange")
    m=json.loads((root/"exchange.json").read_bytes());m.pop("consumer_contract_revision")
    for name,value in derive(r,1).items():
        data=canonical(value);(root/name).write_bytes(data);m["artifacts"][name]=hashlib.sha256(data).hexdigest()
    (root/"exchange.json").write_bytes(canonical(m))
    assert verify_exchange(root).scientific_digest()==r.scientific_digest()
