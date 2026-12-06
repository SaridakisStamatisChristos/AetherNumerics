"""Linux-only 2-logical-CPU / 4-GiB address-space smoke; limits reported explicitly."""
import os
import resource
import sys
import json
from pathlib import Path
allowed=sorted(os.sched_getaffinity(0))
if len(allowed)<2:raise RuntimeError("two CPU affinity slots required")
os.sched_setaffinity(0,set(allowed[:2]))
limit=4*1024**3
resource.setrlimit(resource.RLIMIT_AS,(limit,limit))
for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):os.environ[k]="1"
from aethernumerics import solve
from aethernumerics.gallery import template
from aethernumerics.memory import peak_rss_bytes
records=[]
for id in ("Q01","L02","L04","O04","D01","D02"):
    r=solve(template(id))
    assert r.acceptance!="rejected",(id,r.warnings)
    records.append({"id":id,"termination":r.termination,"acceptance":r.acceptance,"scientific_digest":r.scientific_digest()})
Path(sys.argv[1]).write_text(json.dumps({"scope":"Linux two logical CPU affinity, 4 GiB RLIMIT_AS (virtual address space, not physical RAM)","cpus":sorted(os.sched_getaffinity(0)),
    "address_space_limit_bytes":resource.getrlimit(resource.RLIMIT_AS)[0],"peak_rss_bytes":peak_rss_bytes(),"records":records},indent=2),encoding="utf-8")
