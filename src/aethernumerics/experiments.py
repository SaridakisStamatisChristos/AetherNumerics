"""Reproducible one-axis refinement studies with retained failures."""
from typing import Annotated,Literal
import math
import numpy as np
from pydantic import Field,StrictInt
from .core import Contract,Problem,Real
from .sdk import solve

class ExperimentPlan(Contract):
    base: Problem
    parameter: str
    levels: Annotated[tuple[Real,...],Field(min_length=3,max_length=64)]
    reference: Real
    output: str = "value"
    norm: Literal["absolute"] = "absolute"
    slope_window: tuple[StrictInt,StrictInt] = (0,3)
    refinement: Literal["level","inverse_level"] = "inverse_level"

def observed_orders(h,errors):
    out=[]
    for a,b,x,y in zip(h,h[1:],errors,errors[1:]):
        if x is None or y is None or min(a,b,x,y)<=0 or a==b or not all(math.isfinite(v) for v in (a,b,x,y)):
            out.append(None)
        else:out.append(math.log(x/y)/math.log(a/b))
    return out

def compare(plan):
    p=ExperimentPlan.model_validate(plan)
    if p.parameter not in type(p.base.inputs).model_fields:raise ValueError("unknown variation parameter")
    rows=[];h=[]
    for value in p.levels:
        if value<=0:raise ValueError("refinement levels must be positive")
        raw=p.base.model_dump(mode="json",by_alias=True)
        existing=raw["inputs"][p.parameter]
        raw["inputs"][p.parameter]=int(value) if type(existing) is int and value.is_integer() else value
        try:
            r=solve(raw);v=r.outputs.get(p.output)
            error=abs(v-p.reference) if type(v) in (float,int) and r.acceptance!="rejected" else None
            rows.append({"level":value,"error":error,"result":r.model_dump(mode="json",by_alias=True)})
        except ValueError as exc:rows.append({"level":value,"error":None,"failure":str(exc)})
        h.append(value if p.refinement=="level" else 1/value)
    errors=[row["error"] for row in rows];start,end=p.slope_window
    if not 0<=start<end<=len(rows) or end-start<3:raise ValueError("slope window requires three declared levels")
    win=errors[start:end];hh=h[start:end];slope=None
    if all(e is not None and e>0 for e in win) and len(set(hh))>1:
        slope=float(np.polyfit(np.log(hh),np.log(win),1)[0])
    return {"schema":"numerics.experiment.result/v1","rows":rows,"h":h,"observed_orders":observed_orders(h,errors),"slope":slope,
            "slope_window":[start,end],"reference":p.reference,"failure_count":sum(e is None for e in errors)}
