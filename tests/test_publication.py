import json
import pytest
import numpy as np
from aethernumerics import solve,compare
from aethernumerics.gallery import template

@pytest.mark.parametrize("id",["R01","Q01","Q03","P01","O01","D01","D02","S01"])
def test_frame_families(tmp_path,id):
    from aethernumerics.render import animate,verify_frames,frame_sequence
    r=solve(template(id));kind,count=frame_sequence(r)
    path=animate(r,tmp_path/id,frames=3,fps=3,width=640,height=480)
    m=verify_frames(path,r)
    assert m["source_kind"]==kind and m["records"][0]["source_index"]==0 and m["records"][-1]["source_index"]==count-1
    assert m["records"][0]["sha256"]!=m["records"][-1]["sha256"],id

def test_publish_and_study(tmp_path):
    from aethernumerics.publishing import publish,verify_publication,study_result
    from aethernumerics.render import plot_series
    p={"base":template("Q01"),"parameter":"panels","levels":[8,16,32],"reference":1/3}
    compare(p,out=tmp_path/"study")
    r=study_result(tmp_path/"study")
    plan={"timeline":{"frames":3,"fps":3,"width":640,"height":480}}
    path=publish(r,tmp_path/"pub",plan)
    m=verify_publication(path,r,plan)
    assert m["source_kind"]=="recorded_refinements"
    (path/"plate.svg").write_text("tampered")
    with pytest.raises(ValueError):verify_publication(path,r,plan)
    s=solve(template("O01"));series=plot_series(s,"trajectory")
    assert np.array_equal(series[0]["x"],s.outputs["times"])
    assert np.array_equal(series[0]["y"],np.asarray(s.outputs["states"])[:,0])

def test_cancel_animation(tmp_path):
    from aethernumerics.render import animate,verify_frames
    r=solve(template("R01"));target=tmp_path/"frames";calls=[]
    with pytest.raises(InterruptedError):
        animate(r,target,frames=3,width=640,height=480,cancel=lambda:bool(calls),progress=lambda x:calls.append(x))
    assert not target.exists() and not list(tmp_path.iterdir())
    animate(r,target,frames=3,width=640,height=480);assert verify_frames(target,r)["frames"]==3
