"""Installed, headless command-line interface."""
import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from .sdk import capabilities,solve,validate
from .core import Problem,Result,canonical
from .storage import load_bundle,read_member
from .gallery import gallery,template
from .experiments import ExperimentPlan,compare

def output(data):
    print(json.dumps(data,ensure_ascii=True,allow_nan=False))

def write_new(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:f.write(data)
    return path

def problem(path):
    from .arrays import load_project
    return load_project(path)

def main(argv=None):
    parser=argparse.ArgumentParser(prog="aethernumerics")
    sub=parser.add_subparsers(dest="command",required=True)
    doctor=sub.add_parser("doctor");doctor.add_argument("--json",action="store_true");doctor.add_argument("--require",choices=["video","studio"])
    gal=sub.add_parser("gallery");gal.add_argument("action",choices=["list"])
    new=sub.add_parser("new");new.add_argument("--template",required=True);new.add_argument("--out",required=True);new.add_argument("--variant",default="{}")
    for name in ("validate","solve"):
        cmd=sub.add_parser(name);cmd.add_argument("project")
        if name=="solve":
            cmd.add_argument("--out",required=True);cmd.add_argument("--compact",action="store_true",help="opt-in checked binary-linked result bundle")
    cp=sub.add_parser("compare");cp.add_argument("plan");cp.add_argument("--out",required=True);cp.add_argument("--resume",action="store_true")
    inspect=sub.add_parser("inspect");inspect.add_argument("bundle")
    rec=sub.add_parser("recover");rec.add_argument("target")
    ren=sub.add_parser("render");ren.add_argument("bundle");ren.add_argument("--format",choices=["svg","png"],required=True);ren.add_argument("--out",required=True);ren.add_argument("--theme",choices=["paper","dark"],default="paper")
    ani=sub.add_parser("animate");ani.add_argument("bundle");ani.add_argument("--plan");ani.add_argument("--out",required=True)
    vid=sub.add_parser("video");vid.add_argument("frames");vid.add_argument("--fps",type=int);vid.add_argument("--out",required=True)
    exp=sub.add_parser("export");exp.add_argument("bundle");exp.add_argument("--format",choices=["csv","json","npz"],required=True);exp.add_argument("--out",required=True)
    exc=sub.add_parser("exchange");exc.add_argument("action",choices=["pack","verify"]);exc.add_argument("bundle");exc.add_argument("--out")
    serve=sub.add_parser("serve");serve.add_argument("--workspace",default="workspace");serve.add_argument("--port",type=int,default=8777)
    pub=sub.add_parser("publish");pub.add_argument("bundle");pub.add_argument("--plan");pub.add_argument("--out",required=True);pub.add_argument("--study",action="store_true")
    rs=sub.add_parser("render-study");rs.add_argument("study");rs.add_argument("--out",required=True)
    lab=sub.add_parser("lab");lab.add_argument("kind",choices=["runge","conditioning","derivative-floor","heat-temporal","heat-spatial"]);lab.add_argument("--out",required=True)
    sch=sub.add_parser("schema");sch.add_argument("kind",choices=["problem","result","experiment","array","publication","exchange"]);sch.add_argument("--out")
    a=parser.parse_args(argv)
    try:
        if a.command=="recover":
            from .storage import recover_bundle_target
            output(recover_bundle_target(a.target));return 0
        if a.command=="doctor":
            caps=capabilities();caps["video"]=bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
            caps["cpu_only"]=True;output(caps)
            return 4 if a.require and not caps[a.require] else 0
        if a.command=="gallery":
            output([{"id":p.id,"title":p.title,"kind":p.kind,"method":p.method.id} for p in gallery()]);return 0
        if a.command=="new":
            write_new(a.out,canonical(template(a.template,**json.loads(a.variant)).model_dump(mode="json",by_alias=True)));return 0
        if a.command=="schema":
            from .schemas import schema_for
            data=schema_for(a.kind)
            if a.out:write_new(a.out,canonical(data))
            else:output(data)
            return 0
        if a.command=="serve":
            if not capabilities()["studio"]:raise ImportError("install the studio extra")
            if not 1024<=a.port<=65535:raise ValueError("port must be 1024–65535")
            import uvicorn
            from .studio.app import create_app
            uvicorn.run(create_app(a.workspace,a.port),host="127.0.0.1",port=a.port,access_log=False)
            return 0
        if a.command in ("publish","render-study"):
            from .publishing import publish,study_result,verify_publication
            if a.command=="render-study":
                from .render import render
                render(study_result(a.study),{},a.out);return 0
            r=study_result(a.bundle) if a.study else load_bundle(a.bundle)
            plan=json.loads(Path(a.plan).read_bytes()) if a.plan else None
            output(verify_publication(publish(r,a.out,plan),r,plan));return 0
        if a.command=="lab":
            from .laboratories import runge_study,conditioning_study,derivative_study,heat_refinement
            r={"runge":runge_study,"conditioning":conditioning_study,"derivative-floor":derivative_study,"heat-temporal":lambda:heat_refinement("temporal"),"heat-spatial":lambda:heat_refinement("spatial")}[a.kind]()
            write_new(a.out,canonical(r));return 0
        if a.command=="compare":
            plan=ExperimentPlan.model_validate_json(Path(a.plan).read_bytes())
            r=compare(plan,out=a.out,resume=a.resume);output(r);return 3 if r["failure_count"] else 0
        if a.command=="video":
            from .render import video
            if a.fps is not None and json.loads((Path(a.frames)/"manifest.json").read_bytes())["fps"]!=a.fps:raise ValueError("fps must match frame plan")
            output(video(a.frames,a.out));return 0
        if a.command=="exchange":
            from .exchange import pack,verify_exchange
            if a.action=="pack":
                if not a.out:raise ValueError("--out required for pack")
                pack(a.bundle,a.out);return 0
            output(verify_exchange(a.bundle).model_dump(mode="json",by_alias=True));return 0
        if a.command in ("inspect","render","animate","export"):
            r=load_bundle(a.bundle)
            if a.command=="inspect":output(r.model_dump(mode="json",by_alias=True));return 0
            if a.command=="export":
                name={"csv":"table.csv","json":"result.json","npz":"arrays.npz"}[a.format]
                manifest=json.loads(read_member(Path(a.bundle),"manifest.json"))
                data=canonical(r.model_dump(mode="json",by_alias=True)) if name=="result.json" and manifest["schema"]=="numerics.bundle/v2" else read_member(Path(a.bundle),name)
                write_new(a.out,data);return 0
            from .render import render,animate
            if a.command=="render":
                if Path(a.out).suffix.lower()!="."+a.format:raise ValueError("extension must match format")
                render(r,{"theme":a.theme},a.out);return 0
            options=json.loads(Path(a.plan).read_bytes()) if a.plan else {}
            if set(options)-{"frames","fps","width","height","theme"}:raise ValueError("unknown timeline option")
            animate(r,a.out,**options);return 0
        p=validate(problem(a.project))
        if a.command=="validate":output({"valid":True,"digest":p.digest()});return 0
        r=solve(p);r.export(a.out,compact=a.compact);output(r.model_dump(mode="json",by_alias=True))
        if r.termination=="cancelled":return 5
        if r.termination in ("unsupported","budget_exhausted"):return 4
        return 0 if r.termination in ("completed","converged") and r.acceptance!="rejected" else 3
    except KeyboardInterrupt:return 5
    except (ImportError,RuntimeError) as exc:print(str(exc),file=sys.stderr);return 4
    except OSError as exc:print(str(exc),file=sys.stderr);return 6
    except (ValueError,TypeError,KeyError) as exc:print(str(exc),file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
