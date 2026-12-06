"""Neutral, checked Aether interoperability formats (not native consumer APIs)."""
from pathlib import Path
import tempfile
import shutil
import hashlib
import json
from .core import canonical,Contract
from typing import Literal,Annotated
from pydantic import Field,StrictStr
from .storage import load_bundle,read_member,array_payload

BASE={"manifest.json","result.json","arrays.npz","arrays.json","table.csv"}
DERIVED={"grid-table.json","mathstudio-series.json","scholar-evidence.json"}
class ExchangeManifest(Contract):
    schema_: Literal["aether.numeric.exchange/v1"]=Field(alias="schema")
    producer: Literal["AetherNumerics"]
    consumer_contract_revision: Literal[1,2,3]=1
    problem_digest: StrictStr
    result_digest: StrictStr
    method: StrictStr
    termination: StrictStr
    acceptance: StrictStr
    provenance: dict
    consumer_hints: dict[StrictStr,StrictStr]
    native_integration: Literal["unverified; neutral contracts only"]
    artifacts: dict[StrictStr,Annotated[StrictStr,Field(pattern=r"^[a-f0-9]{64}$")]]

def derive(r,revision=3):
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
    times=o.get("times",o.get("accepted_times") if revision>=2 else None);states=o.get("states",o.get("accepted_states") if revision>=2 else None)
    if times and states and "nodes" not in o:
        for i in range(len(states[0])):
            add(times,[row[i] for row in states],"state "+str(i),units.get("t","unspecified"),units.get("state "+str(i),"unspecified"))
    if revision>=2 and o.get("evaluations"):
        add([row[0] for row in o["evaluations"]],[row[1] for row in o["evaluations"]],"observed function evaluations",units.get("x","unspecified"),units.get("f","unspecified"))
    if revision>=2 and o.get("eigenvalues"):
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
    if revision==1:
        mathstudio.pop("fields");scholar.pop("claim_scope")
    if revision>=3:
        scholar["scientific_problem"]=r.provenance.get("scientific_problem")
        scholar["problem_specification_status"]="complete normalized portable problem" if r.provenance.get("scientific_problem") and r.provenance.get("portable_problem") else "opaque or unavailable for legacy result"
    return {"grid-table.json":grid,"mathstudio-series.json":mathstudio,"scholar-evidence.json":scholar}

def pack(bundle,out):
    source=Path(bundle);r=load_bundle(source);out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".exchange-",dir=out.parent))
    try:
        for name in sorted(BASE):shutil.copyfile(source/name,stage/name)
        manifest=json.loads((stage/"manifest.json").read_bytes())
        if manifest["schema"]=="numerics.bundle/v2":
            # Neutral consumer contracts retain standalone v1 JSON, even
            # when the local source used a compact binary-linked record.
            payload=canonical(r.model_dump(mode="json",by_alias=True))
            (stage/"result.json").write_bytes(payload)
            manifest["schema"]="numerics.bundle/v1";manifest["files"]["result.json"]=hashlib.sha256(payload).hexdigest()
            (stage/"manifest.json").write_bytes(canonical(manifest))
        for name,data in derive(r).items():(stage/name).write_bytes(canonical(data))
        result={"schema":"aether.numeric.exchange/v1","producer":"AetherNumerics","consumer_contract_revision":3,"problem_digest":r.problem_digest,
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
    record=ExchangeManifest.model_validate(m)
    if record.consumer_hints!={"AetherGrid":"grid-table.json","AetherMathStudio":"mathstudio-series.json","AetherScholar":"scholar-evidence.json"}:raise ValueError("exchange consumer contract mismatch")
    expected=BASE|DERIVED
    if set(m.get("artifacts",{}))!=expected:raise ValueError("invalid exchange members")
    for name,d in m["artifacts"].items():
        if hashlib.sha256(read_member(path,name)).hexdigest()!=d:raise ValueError("exchange hash mismatch")
    r=load_bundle(path)
    if (r.problem_digest,r.scientific_digest(),r.method,r.termination,r.acceptance)!=(m["problem_digest"],m["result_digest"],m["method"],m["termination"],m["acceptance"]):
        raise ValueError("exchange semantic mismatch")
    if m["provenance"]!=r.provenance:raise ValueError("exchange provenance mismatch")
    # Original v1 packets and the brief unversioned field-extension revision
    # both remain readable; each must match a complete historic derivation.
    revisions=(record.consumer_contract_revision,) if "consumer_contract_revision" in m else (1,2)
    if not any(all(read_member(path,name)==canonical(value) for name,value in derive(r,revision).items()) for revision in revisions):
        raise ValueError("derived consumer data mismatch")
    return r
