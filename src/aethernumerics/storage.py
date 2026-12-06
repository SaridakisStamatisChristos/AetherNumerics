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

def export_bundle(result,path):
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
        parts={"result.json":canonical(result.model_dump(mode="json",by_alias=True)),
               "arrays.npz":buf.getvalue(),"arrays.json":canonical(meta),"table.csv":table_bytes(arrays,meta)}
        for name,data in parts.items():write_checked(stage/name,data)
        manifest={"schema":"numerics.bundle/v1","problem_digest":result.problem_digest,"result_digest":result.scientific_digest(),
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
    if m.get("schema")!="numerics.bundle/v1" or set(m.get("files",{}))!=MEMBERS:raise ValueError("unknown bundle manifest")
    parts={name:read_member(root,name) for name in MEMBERS}
    if verify and any(digest(data)!=m["files"][name] for name,data in parts.items()):raise ValueError("result digest mismatch")
    raw=json.loads(parts["result.json"])
    result=Result.model_validate(raw)
    legacy=not any(k in raw for k in ("run_id","started_utc","finished_utc","limitations"))
    if result.problem_digest!=m.get("problem_digest"):raise ValueError("problem digest mismatch")
    if result.scientific_digest()!=m.get("result_digest"):
        old_digest=digest(canonical({k:v for k,v in raw.items() if k!="resources"})) if legacy else None
        if old_digest is None or old_digest!=m.get("result_digest"):raise ValueError("scientific result digest mismatch")
    expected,meta=array_payload(result,legacy=legacy)
    if json.loads(parts["arrays.json"])!=meta:raise ValueError("array metadata mismatch")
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
