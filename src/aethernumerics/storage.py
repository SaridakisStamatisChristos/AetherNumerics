"""Atomic publication of a new immutable result directory."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import shutil
from .core import Result,canonical

def export_bundle(result,path):
    target=Path(path).absolute()
    if target.exists():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".numerics-",dir=target.parent))
    try:
        payload=canonical(result.model_dump(mode="json",by_alias=True))
        manifest=canonical({"schema":"numerics.bundle/v1","files":{"result.json":hashlib.sha256(payload).hexdigest()}})
        for name,data in (("result.json",payload),("manifest.json",manifest)):
            with (stage/name).open("xb") as f:
                f.write(data);f.flush();os.fsync(f.fileno())
        if target.exists(): raise FileExistsError(target)
        stage.rename(target)
    finally:
        if stage.exists(): shutil.rmtree(stage)
    return target

def load_bundle(path,verify=True):
    root=Path(path)
    for name in ("manifest.json","result.json"):
        f=root/name
        if f.is_symlink() or not f.is_file() or f.stat().st_size>64*1024*1024:
            raise ValueError("invalid bundle member")
    m=json.loads((root/"manifest.json").read_bytes())
    payload=(root/"result.json").read_bytes()
    if m.get("schema")!="numerics.bundle/v1" or set(m.get("files",{}))!={"result.json"}:
        raise ValueError("unknown bundle manifest")
    if verify and hashlib.sha256(payload).hexdigest()!=m["files"]["result.json"]:
        raise ValueError("result digest mismatch")
    return Result.model_validate_json(payload)
