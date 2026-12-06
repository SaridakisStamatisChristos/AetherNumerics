import pytest
from aethernumerics import solve
from aethernumerics.gallery import gallery

def test_gallery():
    cases=gallery()
    assert len(cases)==22
    for p in cases:
        r=solve(p)
        if p.id=="R02":assert r.acceptance=="rejected"
        else:assert r.termination in ("converged","completed") and r.acceptance!="rejected",(p.id,r.model_dump())
        if p.reference and p.id!="R02":assert r.diagnostics.get("reference_status")=="compared",(p.id,r.diagnostics)

def test_edit_reference():
    p=next(p for p in gallery() if p.id=="Q01")
    q=p.model_dump(mode="json",by_alias=True)
    r=solve(q);q["inputs"]["panels"]=32;s=solve(q)
    assert r.outputs["value"]!=s.outputs["value"]
    assert s.diagnostics["reference_error_inf"]<r.diagnostics["reference_error_inf"]
    q["inputs"]["function"]["expr"]="x"
    assert solve(q).diagnostics["reference_status"].startswith("edited")
