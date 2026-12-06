"""Verified publishing bundles built only from stored numerical results."""
import hashlib
import io
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import shutil
import zipfile
from pydantic import StrictBool
from .core import Contract,Result,canonical
from .render import FramePlan,animate,verify_frames,video,render,frame_sequence
from .storage import load_bundle
from .experiments import verify_study

class PublicationPlan(Contract):
    timeline: FramePlan=FramePlan(frames=90,fps=30)
    encode_video: StrictBool=False

def study_result(root):
    root=Path(root);plan=json.loads((root/"plan.json").read_bytes())["plan"]
    study=verify_study(root,plan)
    if len(study["h"])!=len(study["rows"]) or not study["h"]:raise ValueError("one-dimensional study required for convergence plate")
    return Result(problem_digest=study["identity"],method="convergence-study",termination="completed",acceptance="not_applicable",
                  outputs={"convergence_h":study["h"],"convergence_error":[r["error"] for r in study["rows"]]},
                  diagnostics={"slope":study["slope"],"slope_window":study["slope_window"],"failure_count":study["failure_count"],"norm":study["norm"]},
                  trace={"kind":"recorded_refinements","observed":True,"completeness":"complete"},
                  provenance={"study_identity":study["identity"],"child_digests":[row.get("result",{}).get("problem_digest") for row in study["rows"]],
                              "derived_from_verified_study":True})

def _sha(f):
    with f.open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()

def publish(result,out,plan=None,*,cancel=None,progress=None):
    from PIL import Image,ImageOps,ImageDraw
    r=Result.model_validate(result);p=PublicationPlan.model_validate(plan or {})
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".publish-",dir=out.parent))
    try:
        frames=animate(r,stage/"frames",**p.timeline.model_dump(),cancel=cancel,progress=progress)
        manifest=verify_frames(frames,r)
        (stage/"timeline.json").write_bytes(canonical(manifest))
        render(r,{"width":1920,"height":1080,"theme":p.timeline.theme},stage/"plate.png")
        render(r,{"width":1080,"height":1920,"theme":p.timeline.theme},stage/"portrait.png")
        render(r,{"width":1920,"height":1080,"theme":p.timeline.theme},stage/"plate.svg")
        sheet=Image.new("RGB",(960,210),"white");draw=ImageDraw.Draw(sheet)
        for j,i in enumerate((0,p.timeline.frames//2,p.timeline.frames-1)):
            with Image.open(frames/f"frame-{i:06}.png") as im:
                sheet.paste(ImageOps.contain(im.convert("RGB"),(320,180)),(j*320,0))
            draw.text((j*320+10,185),f"Frame {i} / source {manifest['records'][i]['source_index']}",fill="black")
        sheet.save(stage/"contact-sheet.png")
        if cancel and cancel():raise InterruptedError("publication cancelled")
        if p.encode_video:
            probe=video(frames,stage/"study.mp4")
            probe.pop("path",None)
            (stage/"video-probe.json").write_bytes(canonical(probe))
        with zipfile.ZipFile(stage/"frames.zip","w",compression=zipfile.ZIP_STORED) as z:
            for f in sorted(frames.iterdir()):z.write(f,f.name)
        shutil.rmtree(frames)
        parts={f.name:{"sha256":_sha(f),"bytes":f.stat().st_size} for f in sorted(stage.iterdir())}
        payload={"schema":"numerics.publication/v1","result_digest":r.scientific_digest(),"problem_digest":r.problem_digest,
                 "plan":p.model_dump(mode="json"),"source_kind":manifest["source_kind"],"artifacts":parts,
                 "caption":"Recorded numerical observations; repeated frames hold recorded data, never invented solver steps."}
        (stage/"publication.json").write_bytes(canonical(payload))
        if out.exists():raise FileExistsError(out)
        verify_publication(stage,r,p)
        stage.rename(out)
    finally:
        if stage.exists():shutil.rmtree(stage)
    return out

def verify_publication(path,result=None,plan=None):
    path=Path(path);f=path/"publication.json"
    if path.is_symlink() or f.is_symlink() or f.stat().st_size>2*1024*1024:raise ValueError("invalid publication manifest")
    m=json.loads(f.read_bytes());p=PublicationPlan.model_validate(m["plan"])
    if m["schema"]!="numerics.publication/v1" or (plan is not None and p!=PublicationPlan.model_validate(plan)):
        raise ValueError("publication plan mismatch")
    if result is not None:
        r=Result.model_validate(result)
        if m["result_digest"]!=r.scientific_digest() or m["problem_digest"]!=r.problem_digest:raise ValueError("publication source mismatch")
    required={"timeline.json","plate.png","portrait.png","plate.svg","contact-sheet.png","frames.zip"}
    if p.encode_video:required|={"study.mp4","video-probe.json"}
    if set(m["artifacts"])!=required or {f.name for f in path.iterdir()}!=required|{"publication.json"}:raise ValueError("publication member mismatch")
    for name,rec in m["artifacts"].items():
        f=path/name
        if f.is_symlink() or f.stat().st_size!=rec["bytes"] or _sha(f)!=rec["sha256"]:raise ValueError("publication artifact hash mismatch")
    timeline=json.loads((path/"timeline.json").read_bytes())
    if (timeline.get("schema")!="numerics.frames/v1" or timeline["result_digest"]!=m["result_digest"] or
        timeline["problem_digest"]!=m["problem_digest"] or timeline["source_kind"]!=m["source_kind"] or
        any(timeline[k]!=getattr(p.timeline,k) for k in ("frames","fps","width","height","theme")) or
        timeline["duration"]!=str(Fraction(p.timeline.frames,p.timeline.fps)) or
        timeline.get("interpolation")!="none; recorded samples held"):
        raise ValueError("publication timeline mismatch")
    count=timeline["source_count"]
    if type(count) is not int or count<2 or len(timeline["records"])!=p.timeline.frames:
        raise ValueError("publication frame count mismatch")
    if result is not None:
        kind,expected=frame_sequence(r)
        if count!=expected or timeline["source_kind"]!=kind:raise ValueError("publication scientific source mismatch")
    from PIL import Image
    def validate_png(data,dimensions):
        with Image.open(data) as image:
            if image.format!="PNG" or image.size!=dimensions:raise ValueError("publication PNG dimensions or format mismatch")
            image.verify()
    for name,dimensions in (("plate.png",(1920,1080)),("portrait.png",(1080,1920)),("contact-sheet.png",(960,210))):
        validate_png(path/name,dimensions)
    if p.encode_video:
        probe=json.loads((path/"video-probe.json").read_bytes())
        if (probe["frames"]!=p.timeline.frames or probe["width"]!=p.timeline.width or probe["height"]!=p.timeline.height or
            not abs(probe["duration"]-p.timeline.frames/p.timeline.fps)<=1/p.timeline.fps):
            raise ValueError("publication video probe mismatch")
    with zipfile.ZipFile(path/"frames.zip") as z:
        if sum(v.file_size for v in z.infolist())>1024**3+2*1024*1024:raise ValueError("publication archive exceeds disk budget")
        names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!={"manifest.json"}|{f"frame-{i:06}.png" for i in range(p.timeline.frames)}:
            raise ValueError("publication frame member mismatch")
        if z.read("manifest.json")!=(path/"timeline.json").read_bytes():raise ValueError("archive timeline mismatch")
        size=0
        for i,rec in enumerate(timeline["records"]):
            expected=i*(count-1)//max(p.timeline.frames-1,1)
            name=f"frame-{i:06}.png"
            if rec["index"]!=i or rec["source_index"]!=expected or rec["file"]!=name:
                raise ValueError("publication frame observation mismatch")
            info=z.getinfo(name)
            if info.file_size>32*1024*1024:raise ValueError("archive frame exceeds size cap")
            data=z.read(name);size+=len(data)
            if hashlib.sha256(data).hexdigest()!=rec["sha256"]:raise ValueError("archive frame hash mismatch")
            validate_png(io.BytesIO(data),(p.timeline.width,p.timeline.height))
        if timeline["frame_bytes"]!=size:raise ValueError("publication frame bytes mismatch")
    return m
