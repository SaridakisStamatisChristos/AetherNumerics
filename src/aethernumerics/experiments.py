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
import importlib.metadata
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
    reference_metric: Literal["continuum","semidiscrete"] = "continuum"
    error_scope: Literal["native_grid","final_time","common_grid"] = "native_grid"
    common_grid: Annotated[tuple[Real,...],Field(min_length=2,max_length=100000)] | None = None
    coupled_step_mu: Annotated[Real,Field(gt=0,le=.5)] | None = None
    slope_window: tuple[StrictInt,StrictInt] = (0,3)
    refinement: Literal["level","inverse_level"] = "inverse_level"
    max_jobs: Annotated[StrictInt,Field(ge=3,le=64)] = 32
    @model_validator(mode="after")
    def axis_contract(self):
        axes=self.resolved_axes()
        if not 1<=len(axes)<=2 or len({a.parameter for a in axes})!=len(axes):raise ValueError("one or two distinct axes required")
        if math.prod(len(a.levels) for a in axes)>self.max_jobs:raise ValueError("experiment job budget exceeded")
        for a in axes:
            target,key=(self.base.tolerances,a.parameter.split(".",1)[1]) if a.parameter.startswith("tolerances.") else (self.base.inputs,a.parameter)
            if key not in type(target).model_fields or type(getattr(target,key)) not in (float,int):
                raise ValueError("variation parameter must be a scalar numerical input or tolerance")
        if self.error_scope=="common_grid":
            if self.base.kind not in ("ivp","interpolation","approximation") or self.common_grid is None or any(a>=b for a,b in zip(self.common_grid,self.common_grid[1:])):raise ValueError("common grid requires ordered coordinates and supported problem kind")
        elif self.common_grid is not None:raise ValueError("common grid requires common_grid error scope")
        if self.error_scope=="final_time" and self.base.kind not in ("heat","ivp"):raise ValueError("final-time error scope requires time-dependent problem")
        if self.reference_metric=="semidiscrete" and self.base.kind!="heat":raise ValueError("semidiscrete reference is a heat-specific contract")
        if self.coupled_step_mu is not None and (self.base.kind!="heat" or len(axes)!=1 or axes[0].parameter!="panels"):
            raise ValueError("coupled step refinement requires a heat panels axis")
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
        else:
            den=math.log(a)-math.log(b)
            if den==0:out.append(None)
            else:
                value=(math.log(x)-math.log(y))/den
                out.append(value if math.isfinite(value) else None)
    return out

def write_atomic(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name);f.write(canonical(data));f.flush();os.fsync(f.fileno())
    try:tmp.replace(path)
    finally:tmp.unlink(missing_ok=True)

def child_problem(p,levels):
    raw=p.base.model_dump(mode="json",by_alias=True)
    for axis,value in zip(p.resolved_axes(),levels):
        group,key=("tolerances",axis.parameter.split(".",1)[1]) if axis.parameter.startswith("tolerances.") else ("inputs",axis.parameter)
        existing=raw[group][key]
        raw[group][key]=int(value) if type(existing) is int and value.is_integer() else value
    if p.common_grid is not None:
        key="sampling" if p.base.kind=="ivp" else "queries"
        grid=list(p.common_grid)
        if p.base.kind=="ivp" and raw["inputs"]["t_span"][1]<raw["inputs"]["t_span"][0]:grid.reverse()
        raw["inputs"][key]=grid
    if p.coupled_step_mu is not None:
        q=raw["inputs"];q["step"]=p.coupled_step_mu*(q["length"]/q["panels"])**2/q["diffusivity"]
    return Problem.model_validate(raw)

def child_error(p,r):
    if r.acceptance=="rejected" or r.termination not in ("completed","converged"):return None
    if p.error_scope=="common_grid":
        expected=list(p.common_grid)
        if p.base.kind=="ivp" and p.base.inputs.t_span[1]<p.base.inputs.t_span[0]:expected.reverse()
        actual=r.outputs.get("times" if p.base.kind=="ivp" else "queries")
        if actual!=expected:return None
    if p.error_scope=="final_time":
        expected=p.base.inputs.final_time if p.base.kind=="heat" else p.base.inputs.t_span[1]
        if not r.outputs.get("times") or r.outputs["times"][-1]!=expected:return None
    if p.reference is not None:
        v=r.outputs.get(p.output)
        if type(v) not in (float,int):return None
        e=abs(v-p.reference)
    else:
        err=r.outputs.get("semidiscrete_error" if p.reference_metric=="semidiscrete" else "reference_error")
        if err is None or r.diagnostics.get("reference_status")!="compared":return None
        a=np.asarray(err,dtype=float)
        if not a.size or not np.all(np.isfinite(a)):return None
        if p.error_scope=="final_time":
            if a.ndim<2 or not a.shape[0]:return None
            a=a[-1]
        if p.norm=="absolute" and a.ndim==0:e=float(abs(a))
        elif p.norm=="linf":e=float(np.max(abs(a)))
        elif p.norm=="l2-discrete" and a.ndim in (1,2) and "grid_spacing" in r.diagnostics:
            v=a[-1] if a.ndim==2 else a
            e=float(np.sqrt(r.diagnostics["grid_spacing"]*np.sum(v*v)))
        else:return None
    return e if math.isfinite(e) else None

def summarize(p,rows):
    errors=[row["error"] for row in rows];axes=p.resolved_axes();h=[];slope=None;orders=[];window=None
    if len(axes)==1:
        axis=axes[0]
        h=[v if axis.refinement=="level" else 1/v for v in axis.levels]
        if any(not math.isfinite(v) or v<=0 for v in h):raise ValueError("unrepresentable refinement scale")
        start,end=p.slope_window;window=[start,end];win=errors[start:end];hh=h[start:end]
        orders=observed_orders(h,errors)
        monotone=all(a>b for a,b in zip(hh,hh[1:])) or all(a<b for a,b in zip(hh,hh[1:]))
        logs=np.log(hh)
        if monotone and np.ptp(logs)>0 and all(e is not None and e>0 and math.isfinite(e) for e in win):
            # Fixed-order two-pass regression avoids BLAS-thread-dependent fits.
            xs=[math.log(v) for v in hh];ys=[math.log(v) for v in win]
            mx=math.fsum(xs)/len(xs);my=math.fsum(ys)/len(ys)
            den=math.fsum((v-mx)**2 for v in xs)
            candidate=math.fsum((a-mx)*(b-my) for a,b in zip(xs,ys))/den if den else float("nan")
            if math.isfinite(candidate):slope=candidate
    return {"h":h,"observed_orders":orders,"slope":slope,"slope_window":window,"failure_count":sum(e is None for e in errors)}

def compare(plan,*,out=None,resume=False,cancel=None,progress=None):
    p=ExperimentPlan.model_validate(plan)
    axes=p.resolved_axes();rows=[];h=[]
    contract={"plan":p.model_dump(mode="json",by_alias=True),"backend":{"numpy":np.__version__,"scipy":scipy.__version__,"aethernumerics":importlib.metadata.version("aethernumerics"),"implementation_contract":5}}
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
        key=hashlib.sha256(canonical({"identity":identity,"levels":list(combination)})).hexdigest()
        row={"key":key,"levels":list(combination),"level":combination[0],"error":None}
        if cancel and cancel():
            rows.append(row|{"failure":"cancelled"});continue
        try:
            child=child_problem(p,combination);r=None
            target=root/key if root is not None else None
            if target is not None and target.exists():
                try:
                    candidate=load_bundle(target)
                    if candidate.termination=="cancelled" or candidate.problem_digest!=child.digest() or candidate.provenance["numpy"]!=np.__version__ or candidate.provenance["scipy"]!=scipy.__version__:raise ValueError("stale child")
                    r=candidate;row["resumed"]=True
                except (ValueError,OSError,KeyError):
                    target.rename(root/(key+".invalid-"+uuid.uuid4().hex))
            if r is None:
                r=solve(child,cancel=cancel)
                if target is not None:r.export(target)
            row["error"]=child_error(p,r)
            row["result"]=r.model_dump(mode="json",by_alias=True)
            if row["error"] is None:row["failure"]="numerical rejection or unavailable compatible reference"
        except (ValueError,OSError) as exc:row["failure"]=str(exc)
        rows.append(row)
        if progress:progress({"completed":len(rows),"total":math.prod(len(a.levels) for a in axes)})
    result={"schema":"numerics.experiment.result/v1","identity":identity,"axes":[a.model_dump(mode="json") for a in axes],
            "rows":rows,"reference":p.reference,"norm":p.norm,"reference_metric":p.reference_metric,"coupled_step_mu":p.coupled_step_mu,
            "error_scope":p.error_scope,"common_grid":list(p.common_grid) if p.common_grid is not None else None,
            "grid_policy":"explicit common coordinates" if p.common_grid is not None else "final-time native spatial grid" if p.error_scope=="final_time" else "analytic reference at each declared native grid" if p.reference is None else "scalar reference",**summarize(p,rows)}
    if root is not None:write_atomic(root/"experiment.json",result)
    return result


def verify_study(root,plan):
    """Validate identities and child manifests before publishing a completed study."""
    import json
    root=Path(root);p=ExperimentPlan.model_validate(plan)
    contract={"plan":p.model_dump(mode="json",by_alias=True),"backend":{"numpy":np.__version__,"scipy":scipy.__version__,"aethernumerics":importlib.metadata.version("aethernumerics"),"implementation_contract":5}}
    if (root/"plan.json").read_bytes()!=canonical(contract):raise ValueError("study plan mismatch")
    identity=hashlib.sha256(canonical(contract)).hexdigest()
    f=root/"experiment.json"
    if f.is_symlink() or f.stat().st_size>128*1024*1024:raise ValueError("invalid study result")
    study=json.loads(f.read_bytes())
    combinations=list(product(*(a.levels for a in p.resolved_axes())))
    if study.get("schema")!="numerics.experiment.result/v1" or study.get("identity")!=identity or len(study["rows"])!=len(combinations):raise ValueError("study identity mismatch")
    if study.get("axes")!=[a.model_dump(mode="json") for a in p.resolved_axes()] or study.get("reference")!=p.reference or study.get("norm")!=p.norm or study.get("reference_metric")!=p.reference_metric or study.get("coupled_step_mu")!=p.coupled_step_mu or study.get("error_scope")!=p.error_scope or study.get("common_grid")!=(list(p.common_grid) if p.common_grid is not None else None):raise ValueError("study semantic contract mismatch")
    for row,levels in zip(study["rows"],combinations):
        key=hashlib.sha256(canonical({"identity":identity,"levels":list(levels)})).hexdigest()
        if row.get("key")!=key or row["levels"]!=list(levels):raise ValueError("study child identity mismatch")
        if "result" in row:
            result=load_bundle(root/key)
            if result.model_dump(mode="json",by_alias=True)!=row["result"]:raise ValueError("study child result mismatch")
            if result.problem_digest!=child_problem(p,levels).digest():raise ValueError("study child problem mismatch")
            if row["error"]!=child_error(p,result):raise ValueError("study child error mismatch")
        elif "failure" not in row or row.get("error") is not None:raise ValueError("missing study result or failure")
    for key,value in summarize(p,study["rows"]).items():
        if study.get(key)!=value:raise ValueError("study derived summary mismatch: "+key)
    return study
