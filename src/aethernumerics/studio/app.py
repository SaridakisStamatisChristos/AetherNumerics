"""Loopback-only editor API with bounded request bodies and revision checks."""
from contextlib import asynccontextmanager
from importlib.resources import files
from pathlib import Path
import json
import os
import re
import secrets
import tempfile
import threading
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import HTMLResponse,JSONResponse,FileResponse,Response
from ..core import Problem,canonical
from ..sdk import capabilities,validate
from ..gallery import gallery,template,VARIANTS
from ..storage import load_bundle
from ..experiments import ExperimentPlan
from .jobs import Jobs

SLUG=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
JOB=re.compile(r"^[0-9a-f]{32}$")
MAX_BODY=2*1024*1024

def error(status,code,message,field_path=None,details=None):
    return HTTPException(status,detail={"code":code,"message":message,"field_path":field_path,"details":details or {}})

class Guard:
    def __init__(self,app,token,port):
        self.app=app;self.token=token;self.host=f"127.0.0.1:{port}";self.origin="http://"+self.host
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        headers=dict(scope["headers"])
        async def reject(status,message):
            await JSONResponse({"code":"request_rejected","message":message,"field_path":None},status_code=status)(scope,receive,send)
        if headers.get(b"host",b"").decode("latin1")!=self.host:return await reject(403,"invalid Host")
        origin=headers.get(b"origin")
        if origin is not None and origin.decode("latin1")!=self.origin:return await reject(403,"invalid Origin")
        if scope["path"].startswith("/api/"):
            if not secrets.compare_digest(headers.get(b"x-numerics-token",b"").decode("latin1"),self.token):return await reject(403,"invalid session token")
        if scope["method"] in ("POST","PUT","PATCH"):
            data=bytearray()
            while True:
                msg=await receive()
                if msg["type"]=="http.disconnect":return
                data.extend(msg.get("body",b""))
                if len(data)>MAX_BODY:return await reject(413,"request exceeds size limit")
                if not msg.get("more_body"):break
            sent=False
            async def buffered():
                nonlocal sent
                if sent:return await receive()
                sent=True;return {"type":"http.request","body":bytes(data),"more_body":False}
            return await self.app(scope,buffered,send)
        return await self.app(scope,receive,send)

def create_app(workspace,port=8777,token=None):
    token=token or secrets.token_hex(32)
    root=Path(workspace).resolve();projects=root/"projects"
    if projects.is_symlink():raise ValueError("workspace projects directory is a symlink")
    projects.mkdir(parents=True,exist_ok=True)
    jobs=Jobs(root);lock=threading.RLock()
    @asynccontextmanager
    async def lifespan(app):
        yield
        jobs.close()
    app=FastAPI(title="AetherNumerics local studio",docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    app.add_middleware(Guard,token=token,port=port)
    static=files("aethernumerics").joinpath("studio","static")
    def project_path(ident):
        if not SLUG.fullmatch(ident):raise error(400,"invalid_id","invalid project id")
        f=projects/(ident+".json")
        if f.is_symlink():raise error(400,"invalid_path","symlink not allowed")
        return f
    def load(ident):
        f=project_path(ident)
        if not f.exists():raise error(404,"not_found","project not found")
        if f.stat().st_size>MAX_BODY:raise error(400,"invalid_project","stored project too large")
        return Problem.model_validate_json(f.read_bytes())
    def save(p):
        dest=project_path(p.id)
        with tempfile.NamedTemporaryFile(dir=projects,delete=False) as f:
            tmp=Path(f.name);f.write(canonical(p.model_dump(mode="json",by_alias=True)));f.flush();os.fsync(f.fileno())
        try:tmp.replace(dest)
        finally:tmp.unlink(missing_ok=True)
    def parse(raw):
        try:return validate(raw)
        except ValueError as exc:raise error(422,"invalid_problem",str(exc),getattr(exc,"field_path",None))
    def job_record(ident):
        if not JOB.fullmatch(ident):raise error(400,"invalid_id","invalid job id")
        try:return jobs.get(ident)
        except KeyError:raise error(404,"not_found","job not found")
    def result_path(ident):
        if not JOB.fullmatch(ident):raise error(400,"invalid_id","invalid result id")
        p=jobs.results/ident
        if p.is_symlink() or not p.is_dir():raise error(404,"not_found","result not found")
        try:load_bundle(p)
        except (OSError,ValueError):raise error(409,"corrupt_result","result manifest verification failed")
        return p
    @app.get("/")
    def index():
        body=static.joinpath("index.html").read_text(encoding="utf-8").replace("__SESSION_TOKEN__",token)
        return HTMLResponse(body,headers={"Cache-Control":"no-store","Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"})
    @app.get("/assets/{name}")
    def asset(name:str):
        if name not in ("studio.js","plots.js","style.css"):raise error(404,"not_found","asset not found")
        return Response(static.joinpath(name).read_bytes(),media_type="text/javascript" if name.endswith(".js") else "text/css")
    @app.get("/api/v1/capabilities")
    def caps():return capabilities()
    @app.get("/api/v1/gallery")
    def examples():return [p.model_dump(mode="json",by_alias=True) for p in gallery()]
    @app.get("/api/v1/gallery/variants")
    def variants():return VARIANTS
    @app.post("/api/v1/gallery/{ident}/variant")
    def variant(ident:str,raw:dict):
        try:return template(ident,**raw).model_dump(mode="json",by_alias=True)
        except (ValueError,TypeError) as exc:raise error(422,"invalid_variant",str(exc))
    @app.get("/api/v1/projects")
    def list_projects():
        records=[]
        for path in sorted(projects.glob("*.json")):
            if not SLUG.fullmatch(path.stem) or path.is_symlink() or not path.is_file():continue
            try:
                p=load(path.stem)
                if p.id==path.stem:records.append(p.model_dump(mode="json",by_alias=True))
            except (HTTPException,OSError,ValueError):
                # A damaged or foreign file must not hide valid projects.
                # Explicit retrieval still reports the underlying error.
                continue
        return records
    @app.post("/api/v1/projects",status_code=201)
    def create(raw:dict):
        p=parse(raw)
        with lock:
            if project_path(p.id).exists():raise error(409,"revision_conflict","project already exists")
            p=Problem.model_validate(p.model_dump(mode="json",by_alias=True)|{"revision":1});save(p)
        return p.model_dump(mode="json",by_alias=True)
    @app.get("/api/v1/projects/{ident}")
    def get(ident:str):return load(ident).model_dump(mode="json",by_alias=True)
    @app.put("/api/v1/projects/{ident}")
    def update(ident:str,raw:dict):
        p=parse(raw)
        if p.id!=ident:raise error(400,"id_mismatch","project id mismatch")
        with lock:
            old=load(ident)
            if old.revision!=p.revision:raise error(409,"revision_conflict","reload or clone before saving")
            p=Problem.model_validate(p.model_dump(mode="json",by_alias=True)|{"revision":p.revision+1});save(p)
        return p.model_dump(mode="json",by_alias=True)
    @app.post("/api/v1/validate")
    def validation(raw:dict):
        p=parse(raw);return {"valid":True,"digest":p.digest()}
    @app.post("/api/v1/jobs",status_code=202)
    def run(raw:dict):
        p=parse(raw)
        try:return jobs.start(p)
        except RuntimeError as exc:raise error(409,"busy",str(exc))
    @app.post("/api/v1/experiments",status_code=202)
    def experiment(raw:dict):
        try:return jobs.start_comparison(ExperimentPlan.model_validate(raw))
        except ValueError as exc:raise error(422,"invalid_experiment",str(exc))
        except RuntimeError as exc:raise error(409,"busy",str(exc))
    @app.get("/api/v1/studies/{ident}")
    def study(ident:str):
        if not JOB.fullmatch(ident):raise error(400,"invalid_id","invalid study id")
        root=jobs.studies/ident
        if not root.is_dir() or root.is_symlink():raise error(404,"not_found","study not found")
        from ..experiments import verify_study
        try:
            plan=json.loads((root/"plan.json").read_bytes())["plan"]
            return verify_study(root,plan)
        except (ValueError,OSError,KeyError):raise error(409,"corrupt_study","study integrity verification failed")
    @app.get("/api/v1/jobs/{ident}")
    def status(ident:str):return job_record(ident)
    @app.post("/api/v1/jobs/{ident}/cancel")
    def cancel(ident:str):
        job_record(ident);return jobs.cancel(ident)
    @app.get("/api/v1/results/{ident}/manifest")
    def manifest(ident:str):return json.loads((result_path(ident)/"manifest.json").read_bytes())
    @app.get("/api/v1/results/{ident}/artifact/{name}")
    def artifact(ident:str,name:str):
        if name not in ("result.json","arrays.npz","arrays.json","table.csv","manifest.json"):raise error(400,"invalid_artifact","artifact not allowed")
        f=result_path(ident)/name
        return FileResponse(f,filename=name)
    def publication_path(ident):
        if not JOB.fullmatch(ident):raise error(400,"invalid_id","invalid publication id")
        p=jobs.publications/ident
        if p.is_symlink() or not p.is_dir():raise error(404,"not_found","publication not found")
        from ..publishing import verify_publication
        try:m=verify_publication(p)
        except (ValueError,OSError,KeyError):raise error(409,"corrupt_publication","publication integrity check failed")
        return p,m
    @app.post("/api/v1/results/{ident}/publish",status_code=202)
    def start_publish(ident:str,raw:dict):
        p=result_path(ident)
        try:return jobs.start_publication(p,raw)
        except ValueError as exc:raise error(422,"invalid_publication",str(exc))
        except RuntimeError as exc:raise error(409,"busy",str(exc))
    @app.post("/api/v1/studies/{ident}/publish",status_code=202)
    def publish_study(ident:str,raw:dict):
        if not JOB.fullmatch(ident):raise error(400,"invalid_id","invalid study id")
        root=jobs.studies/ident
        if root.is_symlink() or not root.is_dir():raise error(404,"not_found","study not found")
        try:return jobs.start_publication(root,raw,study=True)
        except ValueError as exc:raise error(422,"invalid_publication",str(exc))
        except RuntimeError as exc:raise error(409,"busy",str(exc))
    @app.get("/api/v1/publications/{ident}")
    def publication(ident:str):return publication_path(ident)[1]
    @app.get("/api/v1/publications/{ident}/artifact/{name}")
    def publication_artifact(ident:str,name:str):
        p,m=publication_path(ident)
        if name!="publication.json" and name not in m["artifacts"]:raise error(400,"invalid_artifact","artifact not allowed")
        return FileResponse(p/name,filename=name)
    @app.get("/api/v1/results/{ident}/figure")
    def plot(ident:str,theme:str="paper",view:str="overview",format:str="svg"):
        from ..render import figure
        import io
        r=load_bundle(result_path(ident))
        if format not in ("png","svg"):raise error(400,"invalid_format","figure must be PNG or SVG")
        try:fig=figure(r,{"theme":theme,"width":1280,"height":720,"view":view})
        except ValueError as exc:raise error(422,"invalid_render",str(exc))
        buf=io.BytesIO();fig.savefig(buf,format=format,metadata={"Date":None} if format=="svg" else {"Software":"AetherNumerics"});fig.clear()
        return Response(buf.getvalue(),media_type="image/svg+xml" if format=="svg" else "image/png")
    return app
