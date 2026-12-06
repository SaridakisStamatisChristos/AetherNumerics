"""Neutral, checked Aether interoperability formats (not native consumer APIs)."""
from pathlib import Path
import tempfile
import shutil
import hashlib
import json
from .core import canonical
from .storage import load_bundle,read_member,array_payload

BASE={"manifest.json","result.json","arrays.npz","arrays.json","table.csv"}
DERIVED={"grid-table.json","mathstudio-series.json","scholar-evidence.json"}
def derive(r):
    arrays,meta=array_payload(r)
    units=dict(r.provenance.get("units",{}));o=r.outputs
    grid={"schema":"aether.grid.numeric-table/v1","result_digest":r.scientific_digest(),
          "table":"table.csv","array_metadata":"arrays.json","fields":list(meta.values()),
          "columns":["field","index","real","imag","valid","units"],"consumer_native":False}
    series=[]
    def add(x,y,role,xunit,yunit):
        if not isinstance(x,(list,tuple)) or not isinstance(y,(list,tuple)) or len(x)!=len(y):return
        if not all(type(v) in (float,int) or v is None for v in x) or not all(type(v) in (float,int) or v is None for v in y):return
        series.append({"x":list(x),"y":list(y),"validity":[a is not None and b is not None for a,b in zip(x,y)],"role":role,
                       "x_units":xunit,"y_units":yunit,"interpolation":"none","source":"result.json"})
    if "nodes" in o and "values" in o:add(o["nodes"],o["values"],"observed samples",units.get("x","unspecified"),units.get("f","unspecified"))
    if "queries" in o and "approximation" in o:add(o["queries"],o["approximation"],"approximation",units.get("x","unspecified"),units.get("f","unspecified"))
    if "nodes" in o and "solution" in o:add(o["nodes"],o["solution"],"field solution",units.get("x","unspecified"),units.get("solution","unspecified"))
    times=o.get("times",o.get("accepted_times"));states=o.get("states",o.get("accepted_states"))
    if times and states and "nodes" not in o:
        for i in range(len(states[0])):
            add(times,[row[i] for row in states],"state "+str(i),units.get("t","unspecified"),units.get("state "+str(i),"unspecified"))
    if o.get("evaluations"):
        add([row[0] for row in o["evaluations"]],[row[1] for row in o["evaluations"]],"observed function evaluations",units.get("x","unspecified"),units.get("f","unspecified"))
    if o.get("eigenvalues"):
        vals=o["eigenvalues"]
        add([v["re"] if isinstance(v,dict) else v for v in vals],[v["im"] if isinstance(v,dict) else 0 for v in vals],"complex eigenvalues","real part","imaginary part")
    fields=[]
    if o.get("nodes") and states and times:
        fields.append({"role":"recorded scalar field","x":o["nodes"],"time":times,"values":states,
                       "association":"time-major nodal values","shape":[len(times),len(o["nodes"])],
                       "x_units":units.get("x","unspecified"),"time_units":units.get("t","unspecified"),
                       "value_units":units.get("solution","unspecified"),"validity":[[v is not None for v in row] for row in states]})
    if "magnitude" in o:
        fields.append({"role":"sampled stability magnitude","x":o["real"],"y":o["imag"],"values":o["magnitude"],
                       "association":"row imaginary / column real","shape":[len(o["imag"]),len(o["real"])],
                       "x_units":units.get("real","unspecified"),"y_units":units.get("imag","unspecified"),
                       "value_units":units.get("magnitude","unspecified"),"validity":o["validity"]})
    if not series:
        for field in ("solution","history","residual_history","residual"):
            v=o.get(field)
            if isinstance(v,(list,tuple)):add(list(range(len(v))),v,field,"index",units.get(field,"unspecified"))
    mathstudio={"schema":"aether.mathstudio.numeric-series/v1","result_digest":r.scientific_digest(),"series":series,"fields":fields,
                "available_array_fields":list(meta.values()),"consumer_native":False,
                "limitations":["Neutral sampled series; consumer-specific scene compatibility not asserted."]}
    scholar={"schema":"aether.scholar.numeric-evidence/v1","result_digest":r.scientific_digest(),"problem_digest":r.problem_digest,
             "termination":r.termination,"acceptance":r.acceptance,"method":r.method,"diagnostics":r.diagnostics,
             "trace":r.trace,"provenance":r.provenance,"warnings":r.warnings,"limitations":r.limitations,"source":"result.json",
             "claim_scope":"Numerical observation and declared reference comparison; no mathematical certification",
             "consumer_native":False}
    return {"grid-table.json":grid,"mathstudio-series.json":mathstudio,"scholar-evidence.json":scholar}

def pack(bundle,out):
    source=Path(bundle);r=load_bundle(source);out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".exchange-",dir=out.parent))
    try:
        for name in sorted(BASE):shutil.copyfile(source/name,stage/name)
        for name,data in derive(r).items():(stage/name).write_bytes(canonical(data))
        result={"schema":"aether.numeric.exchange/v1","producer":"AetherNumerics","problem_digest":r.problem_digest,
                "result_digest":r.scientific_digest(),"method":r.method,"termination":r.termination,"acceptance":r.acceptance,"provenance":r.provenance,
                "consumer_hints":{"AetherGrid":"grid-table.json","AetherMathStudio":"mathstudio-series.json","AetherScholar":"scholar-evidence.json"},
                "native_integration":"unverified; neutral contracts only",
                "artifacts":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(stage.iterdir())}}
        (stage/"exchange.json").write_bytes(canonical(result))
        if out.exists():raise FileExistsError(out)
        stage.rename(out)
    finally:
        if stage.exists():shutil.rmtree(stage)
    return out

def verify_exchange(path):
    path=Path(path);m=json.loads(read_member(path,"exchange.json"))
    if m.get("schema")!="aether.numeric.exchange/v1":raise ValueError("unsupported exchange")
    expected=BASE|DERIVED
    if set(m.get("artifacts",{}))!=expected:raise ValueError("invalid exchange members")
    for name,d in m["artifacts"].items():
        if hashlib.sha256(read_member(path,name)).hexdigest()!=d:raise ValueError("exchange hash mismatch")
    r=load_bundle(path)
    if (r.problem_digest,r.scientific_digest(),r.method,r.termination,r.acceptance)!=(m["problem_digest"],m["result_digest"],m["method"],m["termination"],m["acceptance"]):
        raise ValueError("exchange semantic mismatch")
    for name,value in derive(r).items():
        if read_member(path,name)!=canonical(value):raise ValueError("derived consumer data mismatch")
    return r
