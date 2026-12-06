"""Explicit external array interchange, independent of the studio.

References are resolved only at an explicitly trusted filesystem boundary.
The portable Problem itself contains validated inline values, never paths.
"""
from pathlib import Path, PurePosixPath
import csv
import hashlib
import io
import json
import math
import re
import zipfile
import numpy as np
from pydantic import Field, StrictInt, StrictStr
from typing import Literal, Annotated
from .core import Contract, Problem, Budget, canonical

MAX_BYTES=64*1024*1024
DTYPES={"float64":np.dtype("<f8"),"complex128":np.dtype("<c16"),"int64":np.dtype("<i8"),"bool":np.dtype("?")}
class ArrayRef(Contract):
    schema_: Literal["numerics.array/v1"]=Field("numerics.array/v1",alias="schema")
    path: StrictStr
    format: Literal["npz","csv"]
    dtype: Literal["float64","complex128","int64","bool"]
    shape: Annotated[tuple[Annotated[StrictInt,Field(ge=1,le=1_000_000)],...],Field(min_length=1,max_length=2)]
    units: Annotated[StrictStr,Field(min_length=1,max_length=128)]
    sha256: Annotated[StrictStr,Field(pattern=r"^[a-f0-9]{64}$")]
    scientific_hash: Annotated[StrictStr,Field(pattern=r"^[a-f0-9]{64}$")]

def scientific_hash(a,mask,units):
    a=np.asarray(a);mask=np.asarray(mask)
    if a.dtype.kind not in "fiubc" or mask.dtype!=np.dtype(bool) or a.shape!=mask.shape:
        raise ValueError("invalid scientific array or mask")
    a=np.ascontiguousarray(a,dtype=a.dtype.newbyteorder("<"));mask=np.ascontiguousarray(mask)
    return hashlib.sha256(canonical({"schema":"numerics.array/v1","dtype":a.dtype.str,"shape":list(a.shape),"units":units,"order":"C"})+a.tobytes()+mask.tobytes()).hexdigest()

def safe_path(root,name):
    if "\\" in name or ":" in name or not name or len(name)>240:raise ValueError("unsafe array path")
    p=PurePosixPath(name)
    if p.is_absolute() or any(x in (".","..","") for x in name.split("/")):raise ValueError("unsafe array path")
    current=Path(root).resolve(strict=True)
    for part in p.parts:
        current=current/part
        if current.is_symlink():raise ValueError("symlink array path")
    if not current.is_file():raise ValueError("array file missing")
    return current

def read_npy(z,name,shape,dtype,limit):
    with z.open(name) as f:
        version=np.lib.format.read_magic(f)
        if version==(1,0):actual,fortran,dt=np.lib.format.read_array_header_1_0(f,max_header_size=10000)
        elif version==(2,0):actual,fortran,dt=np.lib.format.read_array_header_2_0(f,max_header_size=10000)
        else:raise ValueError("unsupported NPY header version")
        size=math.prod(shape)*dtype.itemsize
        if actual!=shape or dt!=dtype or fortran or size>limit:raise ValueError("NPY dtype/shape/order/budget mismatch")
        raw=f.read(size+1)
        if len(raw)!=size:raise ValueError("NPY length mismatch")
        return np.frombuffer(raw,dtype=dtype).reshape(shape)

def read_array(root,ref,*,max_bytes=MAX_BYTES):
    q=ArrayRef.model_validate(ref);dtype=DTYPES[q.dtype];n=math.prod(q.shape)
    if n*(dtype.itemsize+1)>min(max_bytes,MAX_BYTES):raise ValueError("array memory budget exceeded")
    f=safe_path(root,q.path)
    if f.stat().st_size>min(MAX_BYTES,max_bytes):raise ValueError("array file budget exceeded")
    raw=f.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=q.sha256:raise ValueError("array file hash mismatch")
    if q.format=="npz":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist()
            if len(infos)!=2 or {x.filename for x in infos}!={"data.npy","mask.npy"} or sum(x.file_size for x in infos)>n*(dtype.itemsize+1)+20000:
                raise ValueError("unexpected NPZ members or decompression size")
            a=read_npy(z,"data.npy",q.shape,dtype,max_bytes)
            mask=read_npy(z,"mask.npy",q.shape,np.dtype("?"),max_bytes)
    else:
        a=np.empty(n,dtype=dtype);mask=np.empty(n,dtype=bool)
        reader=csv.reader(io.StringIO(raw.decode("utf-8"),newline=""))
        header=["re","im","valid"] if q.dtype=="complex128" else ["value","valid"]
        if next(reader,None)!=header:raise ValueError("CSV header mismatch")
        count=0
        for row in reader:
            if count>=n or len(row)!=len(header) or row[-1] not in ("0","1"):raise ValueError("CSV shape/mask mismatch")
            mask[count]=row[-1]=="1"
            if q.dtype=="complex128":v=complex(float(row[0]),float(row[1]))
            elif q.dtype=="bool":
                if row[0] not in ("0","1"):raise ValueError("invalid boolean CSV")
                v=row[0]=="1"
            elif q.dtype=="int64":
                if not re.fullmatch(r"[+-]?[0-9]+",row[0]):raise ValueError("invalid integer CSV")
                v=int(row[0])
            else:v=float(row[0])
            a[count]=v;count+=1
        if count!=n:raise ValueError("CSV length mismatch")
        a=a.reshape(q.shape);mask=mask.reshape(q.shape)
    if not np.all(np.isfinite(a)):raise ValueError("nonfinite array values")
    if scientific_hash(a,mask,q.units)!=q.scientific_hash:raise ValueError("array scientific hash mismatch")
    a.setflags(write=False);mask.setflags(write=False)
    return a,mask

def inline(a):
    if np.iscomplexobj(a):
        if a.ndim==0:return {"re":float(a.real),"im":float(a.imag)}
        return [inline(v) for v in a]
    return a.tolist()

def resolve_project(raw,root):
    """Resolve explicit {"$array": descriptor} only inside scientific inputs.

    Missing numerical inputs are rejected rather than filled with zero. Masks
    remain available through read_array for applications that handle missing data.
    """
    if not isinstance(raw,dict):raise ValueError("project object required")
    data=dict(raw);budget=Budget.model_validate(data.get("budget",{}));used=0;records=[];units=dict(data.get("units",{}))
    def resolve(v,path):
        nonlocal used
        if isinstance(v,dict) and "$array" in v:
            if set(v)!={"$array"}:raise ValueError("mixed array reference")
            q=ArrayRef.model_validate(v["$array"])
            a,mask=read_array(root,q,max_bytes=budget.max_memory_bytes-used)
            used+=a.nbytes+mask.nbytes
            if not np.all(mask):raise ValueError("missing input samples require explicit preprocessing")
            field=".".join(path)
            if field in units and units[field]!=q.units:raise ValueError("array unit conflict")
            units[field]=q.units
            records.append({"kind":"external_array","field":field,"dtype":q.dtype,"shape":list(q.shape),"units":q.units,"scientific_hash":q.scientific_hash})
            return inline(a)
        if isinstance(v,dict):return {k:resolve(x,path+[k]) for k,x in v.items()}
        if isinstance(v,list):return [resolve(x,path+[str(i)]) for i,x in enumerate(v)]
        return v
    data["inputs"]=resolve(data.get("inputs"),[]);data["units"]=units
    data["provenance"]=list(data.get("provenance",[]))+records
    return Problem.model_validate(data)

def load_project(path):
    path=Path(path)
    if path.stat().st_size>MAX_BYTES:raise ValueError("project exceeds input cap")
    return resolve_project(json.loads(path.read_bytes()),path.parent)
