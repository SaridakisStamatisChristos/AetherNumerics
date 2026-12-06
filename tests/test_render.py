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

def test_partial_trajectory_publication(tmp_path):
    from aethernumerics.render import render,animate,verify_frames,plot_series
    p=template("O01").model_dump(mode="json",by_alias=True)
    p["method"]["id"]="rk45";p["budget"]["max_iterations"]=2
    r=solve(p);assert r.termination=="budget_exhausted"
    data=plot_series(r,"trajectory")
    assert data[0]["x"]==r.outputs["accepted_times"]
    assert data[0]["field"]=="accepted_states"
    render(r,{"width":640,"height":480},tmp_path/"partial.png")
    dest=animate(r,tmp_path/"partial",frames=3,fps=3,width=640,height=480)
    assert verify_frames(dest,r)["source_kind"]=="observed_accepted_steps"

def test_single_requested_sample_animation_uses_accepted_steps():
    from aethernumerics.render import figure,frame_sequence
    p=template("O01").model_dump(mode="json",by_alias=True)
    p["method"]["id"]="rk45";p["inputs"]["sampling"]=[0]
    r=solve(p);kind,count=frame_sequence(r)
    assert kind=="observed_accepted_steps" and count>1
    fig=figure(r,{"width":640,"height":480,"frame":count-1})
    try:assert list(fig.axes[0].lines[0].get_xdata())==r.outputs["accepted_times"]
    finally:fig.clear()
