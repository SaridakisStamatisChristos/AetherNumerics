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

def test_all_gallery_portable_roundtrip(tmp_path):
    from aethernumerics import load_bundle
    from aethernumerics.core import Problem
    for p in gallery():
        r=solve(p);root=r.export(tmp_path/p.id)
        assert load_bundle(root).scientific_digest()==r.scientific_digest()
        raw=p.model_dump(mode="json",by_alias=True)
        raw["title"]="Edited "+p.id
        edited=Problem.model_validate(raw)
        assert edited.digest()==p.digest()
        assert edited.presentation_digest()!=p.presentation_digest()

def test_every_gallery_scientific_edit(tmp_path):
    """Edit numerical inputs, not merely title, and prove bundle roundtrip."""
    from aethernumerics import load_bundle
    from aethernumerics.gallery import template
    from aethernumerics.core import Problem
    variants={"Q04":{"degree":5},"P01":{"degree":12},"P03":{"samples":20},"L01":{"perturbation":.01},
              "L02":{"n":6},"L04":{"n":31},"O02":{"omega":2},"O03":{"level":1.5},"O04":{"rate":50}}
    edits={"D01":("panels",24),"D02":("panels",24),"L03":("rhs",[4,8]),"O01":("step",.05),
           "P02":("values",[0,1.2,1.4,4]),"P04":("point",.6),"Q01":("panels",32),
           "Q02":("panels",16),"Q03":("bounds",[0,1]),"R01":("bracket",[-2,-1]),
           "R02":("bracket",[-2,2]),"R03":("initial",[-1,-1]),"S01":("points",81)}
    assert set(variants)|set(edits)=={p.id for p in gallery()}
    for original in gallery():
        old=solve(original)
        if original.id in variants:edited=template(original.id,**variants[original.id])
        else:
            q=original.model_dump(mode="json",by_alias=True);key,value=edits[original.id];q["inputs"][key]=value
            edited=Problem.model_validate(q)
        r=solve(edited)
        assert edited.digest()!=original.digest() and r.outputs!=old.outputs,original.id
        if original.id=="R02":assert r.acceptance=="rejected"
        else:assert r.termination in ("completed","converged") and r.acceptance!="rejected",(original.id,r.warnings)
        root=r.export(tmp_path/original.id)
        assert load_bundle(root).scientific_digest()==r.scientific_digest()
