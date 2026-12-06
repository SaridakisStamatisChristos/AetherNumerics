"""Neutral Aether interchange, never claims an untested consumer-native API."""
from pathlib import Path
import tempfile
import shutil
import hashlib
import json
from .core import canonical
from .storage import load_bundle,read_member

def pack(bundle,out):
    source=Path(bundle);r=load_bundle(source);out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".exchange-",dir=out.parent))
    try:
        manifest=json.loads(read_member(source,"manifest.json"))
        for name in sorted(manifest["files"]|{"manifest.json":None}):
            shutil.copyfile(source/name,stage/name)
        result={"schema":"aether.numeric.exchange/v1","producer":"AetherNumerics","problem_digest":r.problem_digest,
                "method":r.method,"termination":r.termination,"acceptance":r.acceptance,"provenance":r.provenance,
                "consumer_hints":{"AetherGrid":"table.csv with arrays.json sidecar",
                                  "AetherMathStudio":"numeric sampled arrays; native scene mapping unqualified",
                                  "AetherScholar":"result.json with scientific diagnostics and provenance"},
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
    expected={"manifest.json","result.json","arrays.npz","arrays.json","table.csv"}
    if set(m.get("artifacts",{}))!=expected:raise ValueError("invalid exchange members")
    for name,d in m["artifacts"].items():
        if hashlib.sha256(read_member(path,name)).hexdigest()!=d:raise ValueError("exchange hash mismatch")
    r=load_bundle(path)
    if (r.problem_digest,r.method,r.termination,r.acceptance)!=(m["problem_digest"],m["method"],m["termination"],m["acceptance"]):
        raise ValueError("exchange semantic mismatch")
    return r
