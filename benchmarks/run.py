"""Correctness-first timing with raw records and explicit allocation scope."""
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path
import numpy as np
import scipy
from scipy import linalg,sparse,integrate
from scipy.sparse.linalg import spsolve
from aethernumerics import solve,compare,validate
from aethernumerics.gallery import template
from aethernumerics.render import render
from aethernumerics.memory import peak_rss_bytes

OUT=Path(sys.argv[1]);OUT.parent.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(20261206)
records=[]
def bench(name,fn,check,*,samples=20,warmup=5,scope="SDK end-to-end",dimensions=None):
    rss_before=peak_rss_bytes()
    for _ in range(warmup):check(fn())
    raw=[]
    for _ in range(samples):
        t=time.perf_counter_ns();r=fn();elapsed=(time.perf_counter_ns()-t)/1e9;check(r);raw.append(elapsed)
    tracemalloc.start()
    try:
        r=fn();_,peak=tracemalloc.get_traced_memory();check(r)
    finally:tracemalloc.stop()
    records.append({"name":name,"scope":scope,"dimensions":dimensions,"samples":samples,"warmup":warmup,"raw_seconds":raw,
                    "median_seconds":statistics.median(raw),"p95_seconds":float(np.quantile(raw,.95)),
                    "min_seconds":min(raw),"max_seconds":max(raw),"python_tracemalloc_peak_bytes":peak,
                    "process_peak_rss_bytes":peak_rss_bytes(),"process_peak_rss_before_bytes":rss_before,
                    "memory_scope":"tracemalloc Python allocations; RSS cumulative process lifetime, not incremental workload peak","correctness":"passed independent checks"})
    print(name,records[-1]["median_seconds"],flush=True)
def accepted(r):
    assert r.acceptance!="rejected",r.model_dump()
def problem(kind,method,inputs,budget=None):
    p={"id":"bench","kind":kind,"method":{"id":method},"inputs":inputs}
    if budget:p["budget"]=budget
    return p
with tempfile.TemporaryDirectory(prefix="numerical benchmark ") as tmp:
    root=Path(tmp)
    bench("root",lambda:solve(template("R01")),lambda r:(accepted(r),np.testing.assert_allclose(r.outputs["root"],math.sqrt(2),atol=1e-9)),dimensions={"equation":"x²-2"})
    nodes=np.linspace(0,1,100000);values=2*nodes+1
    p=problem("sampled_quadrature","trapezoid",{"nodes":nodes.tolist(),"values":values.tolist()},budget={"max_iterations":100000})
    bench("trapezoid-100k",lambda:solve(p),lambda r:(accepted(r),np.testing.assert_allclose(r.outputs["value"],2.,atol=1e-12)),dimensions={"nodes":100000})
    from aethernumerics.core import canonical
    from aethernumerics.methods.quadrature import fixed
    bench("trapezoid-validation",lambda:validate(p),lambda q:None if len(q.inputs.nodes)==100000 else (_ for _ in ()).throw(AssertionError()),scope="typed validation only",dimensions={"nodes":100000})
    bench("trapezoid-kernel",lambda:fixed(nodes,values,"trapezoid"),lambda a:np.testing.assert_allclose(math.fsum(a),2.,atol=1e-12),scope="array contribution kernel only",dimensions={"nodes":100000})
    result=solve(p)
    bench("trapezoid-postcheck",lambda:math.fsum(result.outputs["contributions"]),lambda v:np.testing.assert_allclose(v,2.,atol=1e-12),scope="independent stored contribution sum",dimensions={"nodes":100000})
    bench("trapezoid-serialization",lambda:canonical(result.model_dump(mode="json",by_alias=True)),lambda b:None if len(b)>100000 else (_ for _ in ()).throw(AssertionError()),scope="canonical result serialization only",dimensions={"nodes":100000})
    nodes=np.linspace(0,1,10000);query=np.linspace(0,1,100000)
    p=problem("interpolation","pchip",{"nodes":nodes.tolist(),"values":(2*nodes+1).tolist(),"queries":query.tolist()},budget={"max_iterations":100000})
    bench("pchip-10k-100k",lambda:solve(p),lambda r:(accepted(r),np.testing.assert_allclose(r.outputs["approximation"],2*query+1,atol=1e-12)),dimensions={"nodes":10000,"queries":100000},samples=5,warmup=1)
    n=256;M=rng.normal(size=(n,n));A=M.T@M+np.eye(n);x=rng.normal(size=n);b=A@x
    p=problem("dense","solve",{"matrix":A.tolist(),"rhs":b.tolist(),"structure":"spd"})
    bench("dense-256",lambda:solve(p),lambda r:(accepted(r),np.testing.assert_allclose(r.outputs["solution"],x,atol=1e-10)),dimensions={"n":n})
    bench("dense-256-scipy",lambda:linalg.solve(A,b,assume_a="pos"),lambda r:np.testing.assert_allclose(r,x,atol=1e-10),scope="backend only; excludes schema, conditioning and provenance",dimensions={"n":n})
    n=10000;A=sparse.diags([-np.ones(n-1),4*np.ones(n),-np.ones(n-1)],[-1,0,1],format="csr");x=rng.normal(size=n);b=A@x
    p=problem("sparse","sparse-direct",{"shape":[n,n],"rowptr":A.indptr.tolist(),"indices":A.indices.tolist(),"data":A.data.tolist(),"rhs":b.tolist(),"structure":"spd"})
    bench("sparse-tridiagonal-10000",lambda:solve(p),lambda r:(accepted(r),np.testing.assert_allclose(r.outputs["solution"],x,atol=1e-10)),dimensions={"n":n,"nnz":A.nnz})
    bench("sparse-10000-scipy",lambda:spsolve(A,b),lambda r:np.testing.assert_allclose(r,x,atol=1e-10),scope="backend only; different direct factorization, no provenance",dimensions={"n":n})
    p=template("O02").model_dump(mode="json",by_alias=True);p["method"]["id"]="rk45";p["inputs"]["sampling"]=np.linspace(0,2*math.pi,10000).tolist()
    bench("oscillator-10000",lambda:solve(p),lambda r:(accepted(r),np.testing.assert_allclose(np.asarray(r.outputs["states"])[:,0],np.cos(r.outputs["times"]),atol=1e-6)),dimensions={"output_samples":10000})
    bench("oscillator-scipy",lambda:integrate.solve_ivp(lambda t,y:[y[1],-y[0]],(0,2*math.pi),[1,0],rtol=1e-8,atol=1e-10,max_step=.1,t_eval=np.linspace(0,2*math.pi,10000)),lambda r:np.testing.assert_allclose(r.y[0],np.cos(r.t),atol=1e-6),scope="backend only; sampled output, no provenance",dimensions={"output_samples":10000})
    p=template("D01").model_dump(mode="json",by_alias=True);p["inputs"].update(panels=256,step=.000005,final_time=.005,sampling_stride=10)
    def heat_check(r):
        accepted(r);assert r.diagnostics["accepted_steps"]==1000 and len(r.outputs["times"])==101
        x=np.asarray(r.outputs["nodes"]);lam=4*256**2*np.sin(np.pi/(2*256))**2
        expected=np.sin(np.pi*x)*(1-.000005*lam)**1000
        np.testing.assert_allclose(r.outputs["solution"],expected,atol=1e-10)
    bench("heat-256-1000",lambda:solve(p),heat_check,samples=5,warmup=1,dimensions={"panels":256,"steps":1000,"recorded_stride":10})
    plan={"base":template("Q01"),"parameter":"panels","levels":list(range(8,38)),"reference":1/3}
    bench("sweep-30",lambda:compare(plan),lambda r:None if len(r["rows"])==30 and not r["failure_count"] else (_ for _ in ()).throw(AssertionError(r["failure_count"])),samples=5,warmup=1,dimensions={"children":30})
    r=solve(template("D02"));i=0
    def draw():
        global i
        i+=1
        return render(r,{"width":1920,"height":1080},root/(f"plot{i}.png"))
    bench("render-1080p",draw,lambda p:None if p.read_bytes()[:8]==b"\x89PNG\r\n\x1a\n" else (_ for _ in ()).throw(AssertionError()),samples=5,warmup=1,dimensions={"width":1920,"height":1080})
    bench("worker-cold-import",lambda:subprocess.run([sys.executable,"-c","from aethernumerics import capabilities; assert capabilities()['methods']"],check=True,capture_output=True),lambda r:None,samples=5,warmup=1,scope="fresh process import and registry readiness")
def hardware():
    result={"cpu_model":platform.processor(),"logical_cpu_count":os.cpu_count()}
    if sys.platform.startswith("linux"):
        result["cpu_model"]=next((line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),result["cpu_model"])
        result["ram_bytes"]=int(next(line for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal:")).split()[1])*1024
        result["allowed_cpu_count"]=len(os.sched_getaffinity(0))
    return result

targets={"root":.1,"trapezoid-100k":.25,"pchip-10k-100k":1.,"dense-256":1.,"sparse-tridiagonal-10000":1.,"oscillator-10000":2.,"heat-256-1000":3.,"sweep-30":20.,"render-1080p":2.}
for rec in records:
    if rec["name"] in targets:rec.update(proposed_target_seconds=targets[rec["name"]],target_met_on_this_host=rec["median_seconds"]<targets[rec["name"]])
environment={"hardware":hardware(),"numpy_build":np.show_config(mode="dicts"),"platform":platform.platform(),"python":sys.version,"numpy":np.__version__,"scipy":scipy.__version__,
             "processor":platform.processor(),"logical_cpu_count":os.cpu_count(),"blas_threads":{k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")},
             "seed":20261206,"timing":"perf_counter_ns; correctness outside timed interval; small-sample p95 for long tasks"}
OUT.write_text(json.dumps({"environment":environment,"records":records},indent=2),encoding="utf-8")
