import json
import subprocess
import sys
import pytest
from aethernumerics.gallery import template
from aethernumerics import solve,compare
from aethernumerics.cli import main
from aethernumerics.exchange import pack,verify_exchange

def test_cli(tmp_path):
    p=tmp_path/"project with spaces.json";bundle=tmp_path/"result with spaces"
    assert main(["new","--template","Q01","--out",str(p)])==0
    assert main(["validate",str(p)])==0
    assert main(["solve",str(p),"--out",str(bundle)])==0
    assert main(["inspect",str(bundle)])==0
    assert main(["export",str(bundle),"--format","csv","--out",str(tmp_path/"table.csv")])==0
    assert main(["exchange","pack",str(bundle),"--out",str(tmp_path/"portable")])==0
    assert verify_exchange(tmp_path/"portable").problem_digest==solve(template("Q01")).problem_digest
    bad=tmp_path/"bad.json";assert main(["new","--template","R02","--out",str(bad)])==0
    assert main(["solve",str(bad),"--out",str(tmp_path/"rejected")])==3
    bad.write_text("{}")
    assert main(["validate",str(bad)])==2

def test_sweep_resume(tmp_path):
    plan={"base":template("Q01"),"parameter":"panels","levels":[8,16,32],"reference":1/3}
    r=compare(plan,out=tmp_path/"study")
    assert r["slope"]==pytest.approx(2,abs=1e-10)
    r2=compare(plan,out=tmp_path/"study",resume=True)
    assert all(row["resumed"] for row in r2["rows"])
    key=r2["rows"][0]["key"]
    (tmp_path/"study"/key/"result.json").write_text("bad")
    r3=compare(plan,out=tmp_path/"study",resume=True)
    assert not r3["rows"][0].get("resumed") and r3["rows"][1]["resumed"]
    assert list((tmp_path/"study").glob("*.invalid-*"))
