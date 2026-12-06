"""Reproducible bounded one/two-axis studies with verified resumability."""
from itertools import product
from pathlib import Path
from typing import Annotated,Literal
import hashlib
import math
import os
import tempfile
import uuid
import numpy as np
import scipy
from pydantic import Field,StrictInt,model_validator
from .core import Contract,Problem,Real,canonical
from .sdk import solve
from .storage import load_bundle

class Axis(Contract):
    parameter: str
    levels: Annotated[tuple[Real,...],Field(min_length=2,max_length=64)]
    refinement: Literal["level","inverse_level"] = "inverse_level"
    @model_validator(mode="after")
    def unique(self):
        if len(set(self.levels))!=len(self.levels) or any(v<=0 for v in self.levels):raise ValueError("positive distinct levels required")
        return self

class ExperimentPlan(Contract):
    schema_: Literal["numerics.experiment/v1"] = Field("numerics.experiment/v1",alias="schema")
    base: Problem
    parameter: str | None = None
    levels: tuple[Real,...] = ()
    axes: tuple[Axis,...] = ()
    reference: Real | None = None
    output: str = "value"
    norm: Literal["absolute","linf","l2-discrete"] = "absolute"
    slope_window: tuple[StrictInt,StrictInt] = (0,3)
    refinement: Literal["level","inverse_level"] = "inverse_level"
    max_jobs: Annotated[StrictInt,Field(ge=3,le=64)] = 32
    @model_validator(mode="after")
    def axis_contract(self):
        axes=self.resolved_axes()
        if not 1<=len(axes)<=2 or len({a.parameter for a in axes})!=len(axes):raise ValueError("one or two distinct axes required")
        if math.prod(len(a.levels) for a in axes)>self.max_jobs:raise ValueError("experiment job budget exceeded")
        for a in axes:
            if a.parameter not in type(self.base.inputs).model_fields or type(getattr(self.base.inputs,a.parameter)) not in (float,int):
                raise ValueError("variation parameter must be a scalar numerical input")
        if len(axes)==1:
            start,end=self.slope_window
            if not 0<=start<end<=len(axes[0].levels) or end-start<3:raise ValueError("slope window requires three declared levels")
        if self.reference is None and self.base.reference is None:raise ValueError("reference value or built-in analytic fixture required")
        return self
    def resolved_axes(self):
        if self.axes:
            if self.parameter is not None or self.levels:raise ValueError("use axes or legacy parameter/levels, not both")
            return self.axes
        if self.parameter is None:raise ValueError("variation axis required")
        return (Axis(parameter=self.parameter,levels=self.levels,refinement=self.refinement),)

def observed_orders(h,errors):
    out=[]
    for a,b,x,y in zip(h,h[1:],errors,errors[1:]):
        if x is None or y is None or min(a,b,x,y)<=0 or a==b or not all(math.isfinite(v) for v in (a,b,x,y)):
            out.append(None)
        else:out.append((math.log(x)-math.log(y))/(math.log(a)-math.log(b)))
    return out

def write_atomic(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name);f.write(canonical(data));f.flush();os.fsync(f.fileno())
    try:tmp.replace(path)
    finally:tmp.unlink(missing_ok=True)

def compare(plan,*,out=None,resume=False,cancel=None,progress=None):
    p=ExperimentPlan.model_validate(plan)
    axes=p.resolved_axes();rows=[];h=[]
    contract={"plan":p.model_dump(mode="json",by_alias=True),"backend":{"numpy":np.__version__,"scipy":scipy.__version__}}
    identity=hashlib.sha256(canonical(contract)).hexdigest()
    root=None
    if out is not None:
        root=Path(out)
        if root.exists():
            if not resume:raise FileExistsError(root)
            if (root/"plan.json").read_bytes()!=canonical(contract):raise ValueError("resume plan/backend mismatch")
        else:
            root.mkdir(parents=True)
            write_atomic(root/"plan.json",contract)
    for combination in product(*(a.levels for a in axes)):
        if cancel and cancel():
            rows.append({"levels":list(combination),"error":None,"failure":"cancelled"})
            continue
        raw=p.base.model_dump(mode="json",by_alias=True)
        for axis,value in zip(axes,combination):
            existing=raw["inputs"][axis.parameter]
            raw["inputs"][axis.parameter]=int(value) if type(existing) is int and value.is_integer() else value
        key=hashlib.sha256(canonical({"identity":identity,"levels":list(combination)})).hexdigest()
        row={"key":key,"levels":list(combination),"level":combination[0],"error":None}
        try:
            child=Problem.model_validate(raw);r=None
            target=root/key if root is not None else None
            if target is not None and target.exists():
                try:
                    candidate=load_bundle(target)
                    if candidate.problem_digest!=child.digest() or candidate.provenance["numpy"]!=np.__version__ or candidate.provenance["scipy"]!=scipy.__version__:raise ValueError("stale child")
                    r=candidate;row["resumed"]=True
                except (ValueError,OSError,KeyError):
                    target.rename(root/(key+".invalid-"+uuid.uuid4().hex))
            if r is None:
                r=solve(child,cancel=cancel)
                if target is not None and r.termination!="cancelled":r.export(target)
            if r.acceptance!="rejected":
                if p.reference is not None:
                    v=r.outputs.get(p.output)
                    if type(v) in (float,int):row["error"]=abs(v-p.reference)
                else:
                    err=r.outputs.get("reference_error")
                    if err is not None and r.diagnostics.get("reference_status")=="compared":
                        a=np.asarray(err,dtype=float)
                        if p.norm=="absolute" and a.ndim==0:row["error"]=float(abs(a))
                        elif p.norm=="linf":row["error"]=float(np.max(abs(a)))
                        elif p.norm=="l2-discrete" and a.ndim==1 and "grid_spacing" in r.diagnostics:
                            row["error"]=float(np.sqrt(r.diagnostics["grid_spacing"]*np.sum(a*a)))
            row["result"]=r.model_dump(mode="json",by_alias=True)
            if row["error"] is None:row["failure"]="numerical rejection or unavailable compatible reference"
        except (ValueError,OSError) as exc:row["failure"]=str(exc)
        rows.append(row)
        if progress:progress({"completed":len(rows),"total":math.prod(len(a.levels) for a in axes)})
    errors=[row["error"] for row in rows];slope=None;orders=[];window=None
    if len(axes)==1:
        axis=axes[0]
        h=[v if axis.refinement=="level" else 1/v for v in axis.levels]
        start,end=p.slope_window;window=[start,end];win=errors[start:end];hh=h[start:end]
        orders=observed_orders(h,errors)
        if all(e is not None and e>0 and math.isfinite(e) for e in win):
            slope=float(np.polyfit(np.log(hh),np.log(win),1)[0])
    result={"schema":"numerics.experiment.result/v1","identity":identity,"axes":[a.model_dump(mode="json") for a in axes],
            "rows":rows,"h":h,"observed_orders":orders,"slope":slope,"slope_window":window,"reference":p.reference,
            "norm":p.norm,"grid_policy":"analytic reference at each declared native grid" if p.reference is None else "scalar reference",
            "failure_count":sum(e is None for e in errors)}
    if root is not None:write_atomic(root/"experiment.json",result)
    return result


def verify_study(root,plan):
    """Validate identities and child manifests before publishing a completed study."""
    import json
    root=Path(root);p=ExperimentPlan.model_validate(plan)
    contract={"plan":p.model_dump(mode="json",by_alias=True),"backend":{"numpy":np.__version__,"scipy":scipy.__version__}}
    if (root/"plan.json").read_bytes()!=canonical(contract):raise ValueError("study plan mismatch")
    identity=hashlib.sha256(canonical(contract)).hexdigest()
    f=root/"experiment.json"
    if f.is_symlink() or f.stat().st_size>128*1024*1024:raise ValueError("invalid study result")
    study=json.loads(f.read_bytes())
    combinations=list(product(*(a.levels for a in p.resolved_axes())))
    if study.get("identity")!=identity or len(study["rows"])!=len(combinations):raise ValueError("study identity mismatch")
    for row,levels in zip(study["rows"],combinations):
        key=hashlib.sha256(canonical({"identity":identity,"levels":list(levels)})).hexdigest()
        if row.get("key")!=key or row["levels"]!=list(levels):raise ValueError("study child identity mismatch")
        if "result" in row:
            result=load_bundle(root/key)
            if result.model_dump(mode="json",by_alias=True)!=row["result"]:raise ValueError("study child result mismatch")
            raw=p.base.model_dump(mode="json",by_alias=True)
            for axis,value in zip(p.resolved_axes(),levels):
                existing=raw["inputs"][axis.parameter]
                raw["inputs"][axis.parameter]=int(value) if type(existing) is int and value.is_integer() else value
            if result.problem_digest!=Problem.model_validate(raw).digest():raise ValueError("study child problem mismatch")
        elif "failure" not in row:raise ValueError("missing study result or failure")
    if study["failure_count"]!=sum(row["error"] is None for row in study["rows"]):raise ValueError("study failure count mismatch")
    return study
