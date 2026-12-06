"""Atomic, content-checked portable result bundles with binary and tabular data."""
import csv
import hashlib
import io
import json
import os
import socket
import uuid
import re
from pathlib import Path
import tempfile
import shutil
import zipfile
import numpy as np
from .core import Result,canonical

LIMIT=64*1024*1024
MEMBERS={"result.json","arrays.npz","arrays.json","table.csv"}

def digest(data):return hashlib.sha256(data).hexdigest()

def array_payload(result,*,legacy=False):
    arrays={};meta={}
    def decode(v):
        if isinstance(v,dict) and set(v)=={"re","im"}:return complex(v["re"],v["im"])
        if isinstance(v,(list,tuple)):return [decode(x) for x in v]
        return v
    def visit(name,v):
        if isinstance(v,dict) and set(v)!={"re","im"}:
            for k,x in sorted(v.items()):visit(name+"."+k if name else k,x)
            return
        if not legacy and isinstance(v,(list,tuple)) and v and all(isinstance(x,dict) and set(x)!={"re","im"} for x in v):
            for i,x in enumerate(v):visit(name+"."+str(i),x)
            return
        try:
            a=np.asarray(decode(v))
            if a.dtype.kind=="O":
                raw=np.asarray(decode(v),dtype=object)
                mask=np.vectorize(lambda x:x is not None,otypes=[bool])(raw)
                a=np.asarray(np.where(mask,raw,0),dtype=float)
            elif a.dtype.kind in "biufc":
                mask=np.ones(a.shape,dtype=bool)
            else:return
        except (ValueError,TypeError):
            return
        if not np.all(np.isfinite(a)):raise ValueError("nonfinite array")
        if a.nbytes>LIMIT:raise ValueError("array exceeds bundle budget")
        key="a"+str(len(meta));a=np.array(a,dtype=a.dtype.newbyteorder("<"),order="C",copy=True)
        mask=np.array(mask,dtype=bool,order="C",copy=True)
        arrays[key]=a;arrays[key+"_mask"]=mask
        unit=result.provenance.get("units",{}).get(name,"unspecified")
        descriptor={"field":name,"dtype":a.dtype.str,"shape":list(a.shape),"units":unit,"order":"C","mask":key+"_mask"}
        descriptor["scientific_hash"]=digest(canonical(descriptor)+a.tobytes(order="C")+mask.tobytes(order="C"))
        meta[key]=descriptor
    for name,value in sorted(result.outputs.items()):visit(name,value)
    return arrays,meta

def table_bytes(arrays,meta):
    buf=io.StringIO(newline="")
    writer=csv.writer(buf,lineterminator="\n")
    writer.writerow(["field","index","real","imag","valid","units"])
    for key,d in meta.items():
        a=arrays[key];mask=arrays[d["mask"]]
        for i in np.ndindex(a.shape):
            v=a[i];ok=bool(mask[i])
            if np.iscomplexobj(a):real,imag=float(v.real),float(v.imag)
            elif a.dtype.kind in "biu":real,imag=int(v),""
            else:real,imag=float(v),""
            writer.writerow([d["field"],json.dumps(i),real if ok else "",imag if ok else "",int(ok),d["units"]])
    return buf.getvalue().encode("utf-8")

def write_checked(path,data):
    if len(data)>LIMIT:raise ValueError("bundle member exceeds size limit")
    with path.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())

# v1 remains the default standalone-JSON format. Compact v2 is opt-in:
# only unmasked, finite, exact float64 vectors are linked to existing NPZ
# members. The CSV remains an independent, checked exchange representation.
_COMPACT_FIELDS=frozenset(("nodes","values","queries","approximation","contributions","weights"))
_INPUT_FIELDS=frozenset(("nodes","values","queries"))
_COMPACT_KINDS=frozenset(("sampled_quadrature","quadrature","interpolation","approximation"))

def compact_record(result,arrays,meta):
    record=result.model_dump(mode="json",by_alias=True)
    links={"outputs":{},"inputs":{}}
    science=record["provenance"].get("scientific_problem",{})
    inputs=science.get("inputs",{})
    if science.get("kind") in _COMPACT_KINDS:
        for key,d in meta.items():
            field=d["field"];a=arrays[key];mask=arrays[d["mask"]]
            if field not in _COMPACT_FIELDS or a.dtype!=np.dtype("<f8") or a.ndim!=1 or not 1024<=a.size<=100001 or not np.all(mask):continue
            v=record["outputs"].get(field)
            if not isinstance(v,list) or not all(type(x) is float for x in v):continue
            links["outputs"][field]=key;record["outputs"].pop(field)
            iv=inputs.get(field)
            if field in _INPUT_FIELDS and isinstance(iv,list) and len(iv)==a.size and all(type(x) is float for x in iv):
                if np.asarray(iv,dtype="<f8").tobytes()==a.tobytes():
                    links["inputs"][field]=key;inputs.pop(field)
    return {"schema":"numerics.compact-result/v1","record":record,"array_links":links}

def expand_compact(encoded,meta,npz):
    from .arrays import read_npy
    if not isinstance(encoded,dict) or set(encoded)!={"schema","record","array_links"} or encoded["schema"]!="numerics.compact-result/v1":raise ValueError("invalid compact result envelope")
    raw=encoded["record"];links=encoded["array_links"]
    if not isinstance(raw,dict) or not isinstance(links,dict) or set(links)!={"outputs","inputs"}:raise ValueError("invalid compact links")
    if not all(isinstance(v,dict) for v in links.values()) or set(links["outputs"])-_COMPACT_FIELDS or set(links["inputs"])-_INPUT_FIELDS:raise ValueError("unknown compact field")
    outputs=raw.get("outputs");provenance=raw.get("provenance")
    if not isinstance(outputs,dict) or not isinstance(provenance,dict):raise ValueError("invalid compact record")
    science=provenance.get("scientific_problem",{})
    if not isinstance(science,dict):raise ValueError("invalid compact problem")
    inputs=science.get("inputs",{})
    if any(links.values()) and (science.get("kind") not in _COMPACT_KINDS or not isinstance(inputs,dict)):raise ValueError("invalid compact problem kind")
    if not isinstance(meta,dict):raise ValueError("invalid compact metadata")
    # Keep a separate copy; the encoded record is needed for exact roundtrip
    # comparison after rehydration.
    from copy import deepcopy
    raw=deepcopy(raw);outputs=raw["outputs"]
    inputs=raw["provenance"].get("scientific_problem",{}).get("inputs",{})
    with zipfile.ZipFile(io.BytesIO(npz)) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or sum(x.file_size for x in z.infolist())>LIMIT:raise ValueError("invalid compact NPZ members")
        for field,key in links["outputs"].items():
            if field in outputs or type(key) is not str or not re.fullmatch(r"a[0-9]+",key):raise ValueError("invalid compact output link")
            d=meta.get(key)
            if not isinstance(d,dict) or d.get("field")!=field or d.get("dtype")!="<f8" or d.get("order")!="C" or d.get("mask")!=key+"_mask":raise ValueError("compact descriptor mismatch")
            shape=d.get("shape")
            if not isinstance(shape,list) or len(shape)!=1 or type(shape[0]) is not int or not 1024<=shape[0]<=100001:raise ValueError("invalid compact shape")
            if key+".npy" not in names or key+"_mask.npy" not in names:raise ValueError("missing compact member")
            a=read_npy(z,key+".npy",tuple(shape),np.dtype("<f8"),LIMIT)
            mask=read_npy(z,key+"_mask.npy",tuple(shape),np.dtype("?"),LIMIT)
            if not np.all(mask) or not np.all(np.isfinite(a)):raise ValueError("invalid compact values or mask")
            outputs[field]=a.tolist()
        for field,key in links["inputs"].items():
            if field in inputs or field not in links["outputs"] or links["outputs"][field]!=key:raise ValueError("invalid compact provenance link")
            inputs[field]=list(outputs[field])
    return raw

def export_bundle(result,path,*,compact=False):
    target=Path(path).absolute()
    target.parent.mkdir(parents=True,exist_ok=True)
    lock=target.parent/("."+target.name+".publish-lock")
    token=uuid.uuid4().hex;stage=target.parent/(".numerics-"+token)
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(canonical({"schema":"numerics.publish-lock/v1","pid":os.getpid(),"host":socket.gethostname(),"token":token,"stage":stage.name}))
            f.flush();os.fsync(f.fileno())
        if target.exists() or target.is_symlink():raise FileExistsError(target)
        stage.mkdir()
        arrays,meta=array_payload(result);buf=io.BytesIO();np.savez(buf,**arrays)
        raw=compact_record(result,arrays,meta) if compact else result.model_dump(mode="json",by_alias=True)
        parts={"result.json":canonical(raw),
               "arrays.npz":buf.getvalue(),"arrays.json":canonical(meta),"table.csv":table_bytes(arrays,meta)}
        for name,data in parts.items():write_checked(stage/name,data)
        manifest={"schema":"numerics.bundle/v2" if compact else "numerics.bundle/v1","problem_digest":result.problem_digest,"result_digest":result.scientific_digest(),
                  "files":{name:digest(data) for name,data in sorted(parts.items())}}
        write_checked(stage/"manifest.json",canonical(manifest))
        if target.exists() or target.is_symlink():raise FileExistsError(target)
        stage.rename(target)
    finally:
        if stage.exists() and not stage.is_symlink():shutil.rmtree(stage)
        lock.unlink(missing_ok=True)
    return target

def read_member(root,name):
    root=Path(root)
    if root.is_symlink() or not name or Path(name).name!=name or any(c in name for c in ("\\",":")):raise ValueError("unsafe bundle member")
    f=root/name
    if f.is_symlink() or not f.is_file() or f.stat().st_size>LIMIT:raise ValueError("invalid bundle member")
    return f.read_bytes()

def load_bundle(path,verify=True):
    root=Path(path)
    if root.is_symlink():raise ValueError("symlink bundle")
    m=json.loads(read_member(root,"manifest.json"))
    if m.get("schema") not in ("numerics.bundle/v1","numerics.bundle/v2") or set(m.get("files",{}))!=MEMBERS:raise ValueError("unknown bundle manifest")
    compact=m["schema"]=="numerics.bundle/v2"
    parts={name:read_member(root,name) for name in MEMBERS}
    if verify and any(digest(data)!=m["files"][name] for name,data in parts.items()):raise ValueError("result digest mismatch")
    encoded=json.loads(parts["result.json"])
    raw=expand_compact(encoded,json.loads(parts["arrays.json"]),parts["arrays.npz"]) if compact else encoded
    result=Result.model_validate(raw)
    legacy=not any(k in raw for k in ("run_id","started_utc","finished_utc","limitations"))
    if result.problem_digest!=m.get("problem_digest"):raise ValueError("problem digest mismatch")
    if result.scientific_digest()!=m.get("result_digest"):
        old_digest=digest(canonical({k:v for k,v in raw.items() if k!="resources"})) if legacy else None
        if old_digest is None or old_digest!=m.get("result_digest"):raise ValueError("scientific result digest mismatch")
    expected,meta=array_payload(result,legacy=legacy)
    if json.loads(parts["arrays.json"])!=meta:raise ValueError("array metadata mismatch")
    if compact and canonical(compact_record(result,expected,meta))!=canonical(encoded):raise ValueError("compact record reconstruction mismatch")
    with zipfile.ZipFile(io.BytesIO(parts["arrays.npz"])) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!={k+".npy" for k in expected} or sum(x.file_size for x in z.infolist())>LIMIT:
            raise ValueError("invalid NPZ members")
        # Check each NPY header before materializing its payload. A small ZIP member
        # can otherwise claim an enormous array shape or object dtype.
        from .arrays import read_npy
        for key,a in expected.items():
            b=read_npy(z,key+".npy",a.shape,a.dtype,LIMIT)
            if b.tobytes(order="C")!=a.tobytes(order="C"):raise ValueError("array payload mismatch")
    if parts["table.csv"]!=table_bytes(expected,meta):raise ValueError("table mismatch")
    return result


def _pid_live(pid):
    if type(pid) is not int or pid<=0:raise ValueError("invalid lock process id")
    if os.name!="nt":
        try:os.kill(pid,0);return True
        except ProcessLookupError:return False
        except PermissionError:return True
    # Query only; never send a signal to an arbitrary Windows process.
    import ctypes
    from ctypes import wintypes
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=kernel.OpenProcess(0x1000,False,pid)
    if not handle:
        if ctypes.get_last_error()==87:return False
        return True
    try:
        status=wintypes.DWORD()
        return not kernel.GetExitCodeProcess(handle,ctypes.byref(status)) or status.value==259
    finally:kernel.CloseHandle(handle)

def recover_bundle_target(path):
    """Explicit local recovery: quarantine a proven-dead writer, never overwrite results."""
    target=Path(path).absolute();lock=target.parent/("."+target.name+".publish-lock")
    if not lock.exists():return {"state":"no_lock","target_exists":target.exists()}
    if lock.is_symlink() or lock.stat().st_size>4096:raise ValueError("unsafe publication lock")
    record=json.loads(lock.read_bytes());token=record.get("token","")
    if record.get("schema")!="numerics.publish-lock/v1" or record.get("host")!=socket.gethostname() or not re.fullmatch(r"[a-f0-9]{32}",token) or record.get("stage")!=".numerics-"+token:
        raise ValueError("lock ownership cannot be proven")
    if _pid_live(record.get("pid")):raise RuntimeError("writer may still be alive; recovery refused")
    stage=target.parent/record["stage"];quarantine=target.parent/(".abandoned-"+token)
    if stage.is_symlink() or quarantine.exists():raise ValueError("unsafe recovery path")
    retired=target.parent/(".retired-lock-"+token)
    lock.rename(retired)
    if stage.exists():stage.rename(quarantine)
    return {"state":"quarantined","target_exists":target.exists(),"quarantine":quarantine.name if quarantine.exists() else None,
            "retired_lock":retired.name}
