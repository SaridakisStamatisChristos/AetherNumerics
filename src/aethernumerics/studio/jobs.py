"""Isolated subprocess execution. Only a verified terminal bundle is published."""
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import threading
import time
from ..core import Problem,canonical
from ..storage import load_bundle
from ..experiments import ExperimentPlan,verify_study

class Jobs:
    def __init__(self,workspace):
        self.root=Path(workspace).resolve()
        self.scratch=self.root/"scratch";self.results=self.root/"results";self.studies=self.root/"studies"
        for p in (self.scratch,self.results,self.studies):p.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock();self.records={};self.processes={};self.closed=False
    def start(self,p):
        return self._start(Problem.model_validate(p),False)
    def start_comparison(self,plan):
        return self._start(ExperimentPlan.model_validate(plan),True)
    def _start(self,p,study):
        with self.lock:
            if self.closed:raise RuntimeError("job manager closed")
            if self.processes:raise RuntimeError("one active job allowed")
            ident=secrets.token_hex(16);folder=self.scratch/ident;folder.mkdir()
            source=folder/"problem.json";source.write_bytes(canonical(p.model_dump(mode="json",by_alias=True)))
            env={k:v for k,v in os.environ.items() if k.upper() in {"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","HOME","USERPROFILE","SYSTEMDRIVE","COMSPEC","LD_LIBRARY_PATH","LANG","LC_ALL"}}
            env.update({"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1","PYTHONUTF8":"1","PYTHONNOUSERSITE":"1"})
            command=[sys.executable,"-m","aethernumerics.worker"]+(["--compare"] if study else [])+[str(source),str(folder/"bundle")]
            try:proc=subprocess.Popen(command,cwd=folder,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except OSError:
                shutil.rmtree(folder);raise
            self.records[ident]={"id":ident,"state":"running","kind":"comparison" if study else "solve","problem_digest":p.base.digest() if study else p.digest()}
            self.processes[ident]=proc
            threading.Thread(target=self._monitor,args=(ident,p,proc,folder,study),daemon=True).start()
            return dict(self.records[ident])
    def _monitor(self,ident,p,proc,folder,study):
        try:
            timeout=min(600,(p.base.budget.wall_seconds+2)*p.max_jobs) if study else p.budget.wall_seconds+2
            try:code=proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait()
                with self.lock:self.records[ident].update(state="budget_exhausted",message="worker wall timeout")
                return
            with self.lock:
                rec=self.records[ident]
                if rec["state"]=="cancelling":
                    rec.update(state="cancelled");return
                if code!=0:
                    rec.update(state="failed",message="worker exited without verified terminal result");return
                if study:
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
            with self.lock:self.records[ident].update(state="failed",message="result verification failed: "+str(exc))
        finally:
            shutil.rmtree(folder,ignore_errors=True)
            with self.lock:self.processes.pop(ident,None)
    def get(self,ident):
        with self.lock:
            if ident not in self.records:raise KeyError(ident)
            return dict(self.records[ident])
    def cancel(self,ident):
        with self.lock:
            rec=self.get(ident);proc=self.processes.get(ident)
            if proc and rec["state"]=="running":
                self.records[ident]["state"]="cancelling";proc.kill()
            return self.get(ident)
    def close(self):
        with self.lock:
            self.closed=True
            for ident in list(self.processes):self.cancel(ident)
