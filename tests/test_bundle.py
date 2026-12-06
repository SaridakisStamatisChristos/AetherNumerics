import json
import pytest
from aethernumerics import solve,load_bundle
from aethernumerics.gallery import template

def test_bundle(tmp_path):
    r=solve(template("D01"))
    root=r.export(tmp_path/"result")
    s=load_bundle(root)
    assert r.model_dump()==s.model_dump()
    with pytest.raises(FileExistsError):r.export(root)
    m=json.loads((root/"manifest.json").read_bytes())
    assert set(m["files"])=={"result.json","table.csv","arrays.json","arrays.npz"}
    (root/"table.csv").write_text("corrupted")
    with pytest.raises(ValueError):load_bundle(root)
