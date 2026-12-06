"""Isolated subprocess execution; publish only verified terminal artifacts."""
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
from ..core import Problem,canonical
from ..storage import load_bundle
from ..experiments import ExperimentPlan,verify_study

def terminate_tree(proc):
    if proc.poll() is not None:return
    try:
        if os.name=="nt":
            # Kill descendants as well as the Python worker (e.g. FFmpeg).
            subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
        else:os.killpg(proc.pid,signal.SIGKILL)
    except (OSError,subprocess.TimeoutExpired):pass
    if proc.poll() is None:proc.kill()

class Jobs:
    def __init__(self,workspace):
        self.root=Path(workspace).resolve()
        self.scratch=self.root/"scratch";self.results=self.root/"results";self.studies=self.root/"studies";self.publications=self.root/"publications"
        for p in (self.scratch,self.results,self.studies,self.publications):
            if p.is_symlink():raise ValueError("workspace member is a symlink")
            p.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock();self.records={};self.processes={};self.closed=False
    def start(self,p):
        p=Problem.model_validate(p);return self._start(p,"solve",p.digest(),p.budget.wall_seconds+2)
    def start_comparison(self,plan):
        p=ExperimentPlan.model_validate(plan)
        return self._start(p,"comparison",p.base.digest(),min(600,(p.base.budget.wall_seconds+2)*p.max_jobs))
    def start_publication(self,source,plan,study=False):
        from ..publishing import PublicationPlan,study_result
        p=PublicationPlan.model_validate(plan)
        source=Path(source).resolve(strict=True)
        if source.parent!=(self.studies if study else self.results):raise ValueError("publication source outside workspace")
        r=study_result(source) if study else load_bundle(source)
        from ..render import frame_sequence
        frame_sequence(r)
        if p.encode_video and not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            raise ValueError("video requires installed FFmpeg/ffprobe; choose frame-only publication")
        return self._start(p,"publication-study" if study else "publication",r.problem_digest,600,source=source,result=r)
    def _start(self,p,kind,digest,timeout,source=None,result=None):
        with self.lock:
            if self.closed:raise RuntimeError("job manager closed")
            if self.processes:raise RuntimeError("one active job allowed")
            ident=secrets.token_hex(16);folder=self.scratch/ident;folder.mkdir()
            config=folder/"problem.json";config.write_bytes(canonical(p.model_dump(mode="json",by_alias=True)))
            env={k:v for k,v in os.environ.items() if k.upper() in {"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","HOME","USERPROFILE","SYSTEMDRIVE","COMSPEC","LD_LIBRARY_PATH","LANG","LC_ALL"}}
            env.update({"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1","PYTHONUTF8":"1","PYTHONNOUSERSITE":"1"})
            command=[sys.executable,"-m","aethernumerics.worker"]
            if kind=="comparison":command+=["--compare"]
            elif kind.startswith("publication"):command+=["--publish-study" if kind.endswith("study") else "--publish",str(source)]
            command += [str(config),str(folder/"bundle")]
            try:
                proc=subprocess.Popen(command,cwd=folder,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                      start_new_session=os.name!="nt",creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name=="nt" else 0)
            except OSError:
                shutil.rmtree(folder);raise
            self.records[ident]={"id":ident,"state":"running","kind":kind,"problem_digest":digest}
            self.processes[ident]=proc
            threading.Thread(target=self._monitor,args=(ident,p,proc,folder,kind,timeout,result),daemon=True).start()
            return dict(self.records[ident])
    def _monitor(self,ident,p,proc,folder,kind,timeout,result):
        try:
            try:code=proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                terminate_tree(proc);proc.wait()
                with self.lock:
                    rec=self.records[ident]
                    if rec["state"]=="cancelling":rec.update(state="cancelled")
                    else:rec.update(state="budget_exhausted",message="worker wall timeout")
                return
            with self.lock:
                rec=self.records[ident]
                if rec["state"]=="cancelling":
                    rec.update(state="cancelled");return
                if code!=0:
                    rec.update(state="failed",message="worker exited without verified terminal result");return
                if kind.startswith("publication"):
                    from ..publishing import verify_publication
                    verify_publication(folder/"bundle",result,p)
                    (folder/"bundle").rename(self.publications/ident)
                    rec.update(state="completed",publication_id=ident)
                    return
                if kind=="comparison":
                    r=verify_study(folder/"bundle",p)
                    (folder/"bundle").rename(self.studies/ident)
                    rec.update(state="completed" if not r["failure_count"] else "rejected",study_id=ident,failure_count=r["failure_count"])
                    return
                r=load_bundle(folder/"bundle")
                if r.problem_digest!=p.digest():raise ValueError("worker problem mismatch")
                dest=self.results/ident
                (folder/"bundle").rename(dest)
                state="rejected" if r.acceptance=="rejected" else "completed"
                rec.update(state=state,termination=r.termination,acceptance=r.acceptance,result_id=ident)
        except Exception as exc:
            with self.lock:self.records[ident].update(state="failed",message="artifact verification failed: "+type(exc).__name__)
        finally:
            shutil.rmtree(folder,ignore_errors=True)
            with self.lock:self.processes.pop(ident,None)
    def get(self,ident):
        with self.lock:
            if ident not in self.records:raise KeyError(ident)
            rec=dict(self.records[ident])
            if ident in self.processes and rec["state"] not in ("running","cancelling"):
                return {"id":ident,"state":"running","kind":rec["kind"],"problem_digest":rec["problem_digest"],"message":"finalizing verified worker artifacts"}
            if rec["state"]=="running":
                f=self.scratch/ident/"progress.json"
                if f.is_file() and not f.is_symlink() and f.stat().st_size<=4096:
                    try:
                        import json
                        rec["progress"]=json.loads(f.read_bytes())
                    except (OSError,ValueError):pass
            return rec
    def cancel(self,ident):
        with self.lock:
            rec=self.get(ident);proc=self.processes.get(ident)
            if proc and rec["state"]=="running":
                self.records[ident]["state"]="cancelling";terminate_tree(proc)
            return self.get(ident)
    def close(self):
        with self.lock:
            self.closed=True
            for ident in list(self.processes):self.cancel(ident)
