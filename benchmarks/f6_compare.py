"""Same-host baseline/candidate A/B test, with original cold SDK semantics.

Both source revisions run in separate interpreters with identical installed
dependencies. Alternate order by repeat; enforce equality of scientific
digests and an independent exact-affine integral before reporting timings.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

BASE="9c845dc0d226878fb87ca1528504773f91a95da7"
ROOT=Path(__file__).resolve().parents[1]
def worker():
    import numpy as np
    import scipy
    import aethernumerics
    from aethernumerics import solve,validate
    expected_root=Path(os.environ["F6_SOURCE_ROOT"]).resolve()/"src"
    assert Path(aethernumerics.__file__).resolve().is_relative_to(expected_root),aethernumerics.__file__
    x=np.linspace(0,1,100000);y=2*x+1
    p={"id":"bench","kind":"sampled_quadrature","method":{"id":"trapezoid"},"inputs":{"nodes":x.tolist(),"values":y.tolist()},"budget":{"max_iterations":100000}}
    expected=np.diff(x)*(y[1:]/2+y[:-1]/2)
    t=time.perf_counter_ns();prepared=validate(p);validate_seconds=(time.perf_counter_ns()-t)/1e9
    try:
        from aethernumerics import prepare_arrays
    except ImportError:
        binary=prepared;binary_prepare_seconds=None
    else:
        t=time.perf_counter_ns();binary=prepare_arrays(prepared);binary_prepare_seconds=(time.perf_counter_ns()-t)/1e9
    print(json.dumps({"validate_seconds":validate_seconds,"binary_prepare_seconds":binary_prepare_seconds,"source":str(Path(aethernumerics.__file__).resolve()),"numpy":np.__version__,"scipy":scipy.__version__}),flush=True)
    def run(q):
        start=time.perf_counter_ns();r=solve(q);seconds=(time.perf_counter_ns()-start)/1e9
        assert r.acceptance!="rejected" and abs(r.outputs["value"]-2)<1e-12
        assert r.outputs["nodes"]==p["inputs"]["nodes"] and r.outputs["values"]==p["inputs"]["values"]
        assert r.outputs["contributions"]==expected.tolist()
        return {"seconds":seconds,"problem":r.problem_digest,"result":r.scientific_digest()}
    for line in sys.stdin:
        mode=line.strip()
        if mode=="quit":break
        print(json.dumps(run(binary if mode=="binary" else prepared if mode=="prepared" else p)),flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--worker",action="store_true")
    parser.add_argument("--baseline",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--samples",type=int,default=20)
    a=parser.parse_args()
    if a.worker:return worker()
    if a.samples<20:raise ValueError("20 or more repeats required")
    if a.baseline is None or a.out is None:parser.error("--baseline and --out are required")
    roots={"baseline":a.baseline.resolve(),"candidate":ROOT}
    children={}
    results={mode:{k:[] for k in roots} for mode in ("raw","prepared","binary")}
    try:
        for name,root in roots.items():
            env=os.environ.copy();env["PYTHONPATH"]=str(root/"src");env["F6_SOURCE_ROOT"]=str(root)
            children[name]=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),"--worker"],cwd=root,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        setup={n:json.loads(p.stdout.readline()) for n,p in children.items()}
        assert setup["baseline"]["numpy"]==setup["candidate"]["numpy"] and setup["baseline"]["scipy"]==setup["candidate"]["scipy"]
        def run(name,mode):
            p=children[name];p.stdin.write(mode+"\n");p.stdin.flush()
            return json.loads(p.stdout.readline())
        for mode in results:
            for i in range(-5,a.samples):
                names=list(roots) if i%2==0 else list(reversed(roots))
                pair={n:run(n,mode) for n in names}
                for key in ("problem","result"):assert pair["baseline"][key]==pair["candidate"][key],(mode,key,pair)
                if i>=0:
                    for n,v in pair.items():results[mode][n].append(v["seconds"])
            print(mode, {k:statistics.median(v) for k,v in results[mode].items()},flush=True)
        summary={}
        for mode,record in results.items():
            med={k:statistics.median(v) for k,v in record.items()}
            summary[mode]={"median_seconds":med,"speedup":med["baseline"]/med["candidate"],
                           "p95_seconds":{k:sorted(v)[int(.95*(len(v)-1))] for k,v in record.items()},
                           "target_met":med["candidate"]<.25,"raw_seconds":record}
        report={"baseline":BASE,"candidate":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                "workload":{"nodes":100000,"values":"2*x+1","warmups":5,"samples":a.samples},"platform":platform.platform(),"python":sys.version,
                "binary_scope":"candidate prepared binary snapshot vs baseline validated Problem; both preparation costs excluded","preparation":setup,"same_host":True,"hash_parity":"all timed and warmup results matched","summary":summary}
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2))
    finally:
        for p in children.values():
            if p.poll() is None:p.stdin.write("quit\n");p.stdin.flush();p.wait(timeout=10)

if __name__=="__main__":main()
