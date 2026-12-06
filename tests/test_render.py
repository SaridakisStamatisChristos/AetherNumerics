import pytest
from aethernumerics.gallery import gallery,template
from aethernumerics import solve

def test_all_figures(tmp_path):
    pytest.importorskip("matplotlib")
    from aethernumerics.render import render
    for p in gallery():
        r=solve(p)
        for ext in ("svg","png"):
            f=render(r,{"width":640,"height":480},tmp_path/(p.id+"."+ext))
            assert f.stat().st_size>500
            if ext=="svg":assert "<svg" in f.read_text(encoding="utf-8")
            else:assert f.read_bytes().startswith(b"\x89PNG")

def test_animation(tmp_path):
    pytest.importorskip("matplotlib")
    import json
    from aethernumerics.render import animate
    r=solve(template("R01"))
    root=animate(r,tmp_path/"frames",frames=5,fps=10,width=640,height=480)
    m=json.loads((root/"manifest.json").read_bytes())
    assert m["frames"]==5
    assert len(list(root.glob("*.png")))==5
    assert m["records"][0]["source_index"]==0
    assert m["records"][-1]["source_index"]==len(r.outputs["brackets"])-1
