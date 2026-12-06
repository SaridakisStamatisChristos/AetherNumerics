import hashlib
import json
import math
import numpy as np
import pytest
from aethernumerics import solve, trusted_problem,read_array,load_project,validate
from aethernumerics.arrays import scientific_hash
from aethernumerics.gallery import template
from aethernumerics.expressions import evaluate_samples,compile_expression
from aethernumerics.core import Expression

def ref(tmp,a,mask,fmt="npz",units="1"):
    path=tmp/("array."+fmt)
    if fmt=="npz":np.savez(path,data=a,mask=mask)
    else:path.write_text("value,valid\n"+"\n".join(f"{x},{int(v)}" for x,v in zip(a.flat,mask.flat)),encoding="utf-8")
    return {"path":path.name,"format":fmt,"dtype":"float64","shape":list(a.shape),"units":units,
            "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"scientific_hash":scientific_hash(a,mask,units)}

@pytest.mark.parametrize("fmt",["npz","csv"])
def test_array_import(tmp_path,fmt):
    a=np.array([0.,1.,2.]);mask=np.ones(a.shape,dtype=bool);q=ref(tmp_path,a,mask,fmt)
    b,m=read_array(tmp_path,q);assert np.array_equal(a,b) and m.all() and not b.flags.writeable
    raw={"id":"array","kind":"sampled_quadrature","method":{"id":"trapezoid"},"inputs":{"nodes":{"$array":q},"values":[0,1,2]}}
    p=tmp_path/"project.json";p.write_text(json.dumps(raw))
    r=solve(load_project(p));assert r.outputs["value"]==2
    assert r.provenance["input_provenance"][0]["scientific_hash"]==q["scientific_hash"]
    with pytest.raises(ValueError):read_array(tmp_path,q|{"path":"../array."+fmt})
    with pytest.raises(ValueError):read_array(tmp_path,q|{"shape":[1,3]})
    with pytest.raises(ValueError):read_array(tmp_path,q,max_bytes=8)

def test_mask_reject(tmp_path):
    a=np.array([0.,1.,2.]);mask=np.array([True,False,True]);q=ref(tmp_path,a,mask)
    assert not read_array(tmp_path,q)[1][1]
    raw={"id":"array","kind":"sampled_quadrature","method":{"id":"trapezoid"},"inputs":{"nodes":{"$array":q},"values":[0,1,2]}}
    p=tmp_path/"project.json";p.write_text(json.dumps(raw))
    with pytest.raises(ValueError,match="missing input"):load_project(p)

def test_callback():
    p=trusted_problem(template("Q01"),{"function":lambda x:x*x})
    r=solve(p);assert r.outputs["value"]==pytest.approx(1/3,abs=.001)
    assert r.provenance["portable_problem"] is False
    with pytest.raises(ValueError):validate(p.problem.model_dump(mode="json",by_alias=True))
    bad=trusted_problem(template("Q01"),{"function":lambda x:float("nan")})
    assert solve(bad).termination=="invalid_domain"

def test_vector_expression():
    s=Expression(expr="1/x")
    r=evaluate_samples(s,[-1.,0.,1.])
    assert r["values"]==[-1.,None,1.] and r["validity"]==[True,False,True]
    rng=np.random.default_rng(42)
    for _ in range(100):
        a,b,c,x=rng.normal(size=4)
        spec=Expression(expr="a*x*x+b*x+c",parameters={"a":float(a),"b":float(b),"c":float(c)})
        assert compile_expression(spec)(x)==pytest.approx(a*x*x+b*x+c)
