import hashlib
import io
import json
import subprocess
import sys
import zipfile
import numpy as np
import pytest
from aethernumerics import solve,compare,load_bundle
from aethernumerics.gallery import template
from aethernumerics.core import canonical
from aethernumerics.storage import recover_bundle_target
from aethernumerics.experiments import verify_study
from aethernumerics.exchange import pack,verify_exchange

def test_npz_header_preflight(tmp_path):
    r=solve(template("Q01"));root=r.export(tmp_path/"bundle")
    path=root/"arrays.npz";raw=path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        items={name:z.read(name) for name in z.namelist()}
    name=next(iter(items));buf=io.BytesIO()
    np.lib.format.write_array_header_1_0(buf,{"descr":"<f8","fortran_order":False,"shape":(10**10,)})
    items[name]=buf.getvalue()
    with zipfile.ZipFile(path,"w") as z:
        for key,value in items.items():z.writestr(key,value)
    m=json.loads((root/"manifest.json").read_bytes());m["files"]["arrays.npz"]=hashlib.sha256(path.read_bytes()).hexdigest()
    (root/"manifest.json").write_bytes(canonical(m))
    with pytest.raises(ValueError,match="NPY"):load_bundle(root)

def test_dead_writer_recovery(tmp_path):
    old=solve(template("Q01")).export(tmp_path/"old")
    target=tmp_path/"new"
    code="""import os,sys
from aethernumerics import solve
from aethernumerics.gallery import template
import aethernumerics.storage as s
original=s.write_checked
def crash(path,data):
    if path.name=="arrays.npz":os._exit(73)
    original(path,data)
s.write_checked=crash
solve(template("Q01")).export(sys.argv[1])
"""
    proc=subprocess.run([sys.executable,"-c",code,str(target)])
    assert proc.returncode==73 and not target.exists()
    result=recover_bundle_target(target);assert result["state"]=="quarantined"
    assert (tmp_path/result["quarantine"]).is_dir()
    assert load_bundle(old).outputs["value"]==solve(template("Q01")).outputs["value"]
    solve(template("Q01")).export(target);assert load_bundle(target).outputs["value"]==load_bundle(old).outputs["value"]

def test_tampered_study_summary(tmp_path):
    plan={"base":template("Q01"),"parameter":"panels","levels":[8,16,32],"reference":1/3}
    root=tmp_path/"study";compare(plan,out=root)
    assert verify_study(root,plan)["failure_count"]==0
    f=root/"experiment.json";raw=json.loads(f.read_bytes());raw["rows"][0]["error"]=0.01;f.write_bytes(canonical(raw))
    with pytest.raises(ValueError,match="child error"):verify_study(root,plan)

def test_exchange_semantic_check(tmp_path):
    r=solve(template("O01"));bundle=r.export(tmp_path/"bundle");root=pack(bundle,tmp_path/"exchange")
    assert verify_exchange(root).scientific_digest()==r.scientific_digest()
    data=json.loads((root/"mathstudio-series.json").read_bytes())
    assert data["series"][0]["x"]==r.outputs["times"]
    data["series"][0]["y"][0]=99
    f=root/"mathstudio-series.json";f.write_bytes(canonical(data))
    m=json.loads((root/"exchange.json").read_bytes());m["artifacts"][f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
    (root/"exchange.json").write_bytes(canonical(m))
    with pytest.raises(ValueError,match="derived consumer"):verify_exchange(root)
