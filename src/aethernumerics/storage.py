"""Atomic, content-checked portable result bundles with binary and tabular data."""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import shutil
import zipfile
import numpy as np
from .core import Result,canonical

LIMIT=64*1024*1024
MEMBERS={"result.json","arrays.npz","arrays.json","table.csv"}

def digest(data):return hashlib.sha256(data).hexdigest()

def array_payload(result):
    arrays={};meta={}
    def decode(v):
        if isinstance(v,dict) and set(v)=={"re","im"}:return complex(v["re"],v["im"])
        if isinstance(v,(list,tuple)):return [decode(x) for x in v]
        return v
    def visit(name,v):
        if isinstance(v,dict) and set(v)!={"re","im"}:
            for k,x in sorted(v.items()):visit(name+"."+k if name else k,x)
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
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    stage=None
    try:
        if target.exists() or target.is_symlink():raise FileExistsError(target)
        stage=Path(tempfile.mkdtemp(prefix=".numerics-",dir=target.parent))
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
        if stage and stage.exists():shutil.rmtree(stage)
        lock.unlink(missing_ok=True)
    return target

def read_member(root,name):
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
    result=Result.model_validate_json(parts["result.json"])
    if result.problem_digest!=m.get("problem_digest"):raise ValueError("problem digest mismatch")
    if result.scientific_digest()!=m.get("result_digest"):raise ValueError("scientific result digest mismatch")
    expected,meta=array_payload(result)
    if json.loads(parts["arrays.json"])!=meta:raise ValueError("array metadata mismatch")
    with zipfile.ZipFile(io.BytesIO(parts["arrays.npz"])) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!={k+".npy" for k in expected} or sum(x.file_size for x in z.infolist())>LIMIT:
            raise ValueError("invalid NPZ members")
    with np.load(io.BytesIO(parts["arrays.npz"]),allow_pickle=False,max_header_size=10000) as archive:
        for key,a in expected.items():
            b=archive[key]
            if b.dtype!=a.dtype or b.shape!=a.shape or b.tobytes(order="C")!=a.tobytes(order="C"):raise ValueError("array payload mismatch")
    if parts["table.csv"]!=table_bytes(expected,meta):raise ValueError("table mismatch")
    return result
