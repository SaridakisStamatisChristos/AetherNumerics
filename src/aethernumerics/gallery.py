from importlib.resources import files
import math
import numpy as np
from .core import Problem

def gallery():
    return [Problem.model_validate_json(p.read_bytes()) for p in sorted(files("aethernumerics").joinpath("examples").iterdir(),key=lambda p:p.name) if p.name.endswith(".json")]

VARIANTS={
    "Q04":{"degree":{"default":6,"min":0,"max":64,"type":"integer"}},
    "P01":{"degree":{"default":10,"min":1,"max":64,"type":"integer"},"family":{"default":"equispaced","choices":["equispaced","chebyshev-lobatto"]}},
    "P03":{"samples":{"default":16,"min":6,"max":1000,"type":"integer"}},
    "L01":{"perturbation":{"default":0.,"min":-.1,"max":.1,"type":"number"}},
    "L02":{"n":{"default":10,"min":2,"max":10,"type":"integer"}},
    "L04":{"n":{"default":15,"min":2,"max":255,"type":"integer"}},
    "O02":{"omega":{"default":1.,"min":.1,"max":10.,"type":"number"}},
    "O03":{"level":{"default":2.,"min":.1,"max":3.9,"type":"number"}},
    "O04":{"rate":{"default":100.,"min":2.,"max":1000.,"type":"number"}}
}

def template(name,**variant):
    name={"root-sqrt2":"R01"}.get(name,name)
    p=next((p for p in gallery() if p.id==name),None)
    if p is None:raise ValueError("unknown gallery id")
    if not variant:return p
    allowed=VARIANTS.get(name,{})
    if set(variant)-set(allowed):raise ValueError("unknown gallery variant parameter")
    values={}
    for key,rule in allowed.items():
        v=variant.get(key,rule["default"])
        if "choices" in rule:
            if v not in rule["choices"]:raise ValueError("unknown variant choice")
        else:
            if type(v) not in (int,float) or not math.isfinite(v) or not rule["min"]<=v<=rule["max"]:raise ValueError("invalid gallery variant value")
            if rule["type"]=="integer":
                if int(v)!=v:raise ValueError("integer variant required")
                v=int(v)
        values[key]=v
    raw=p.model_dump(mode="json",by_alias=True);q=raw["inputs"]
    if name=="Q04":q["function"]["expr"]="x**"+str(values["degree"])
    elif name=="P01":
        d=values["degree"];x=np.linspace(-1,1,d+1) if values["family"]=="equispaced" else np.sort(np.cos(np.pi*np.arange(d+1)/d))
        q.update(nodes=x.tolist(),values=(1/(1+25*x*x)).tolist())
    elif name=="P03":
        x=np.linspace(-1,1,values["samples"]);q.update(nodes=x.tolist(),values=np.exp(x).tolist(),degree=min(q["degree"],len(x)-1))
    elif name=="L01":q["rhs"][0]=1+values["perturbation"]
    elif name=="L02":
        n=values["n"];A=1/(np.arange(n)[:,None]+np.arange(n)[None,:]+1)
        q.update(matrix=A.tolist(),rhs=(A@np.ones(n)).tolist())
    elif name=="L04":
        n=values["n"];h=1/(n+1);data=[];indices=[];rowptr=[0]
        for i in range(n):
            if i>0:data.append(-1/h**2);indices.append(i-1)
            data.append(2/h**2);indices.append(i)
            if i<n-1:data.append(-1/h**2);indices.append(i+1)
            rowptr.append(len(data))
        q.update(shape=[n,n],data=data,indices=indices,rowptr=rowptr,rhs=(np.pi**2*np.sin(np.pi*np.arange(1,n+1)*h)).tolist())
    elif name=="O02":q["functions"][1]={"expr":"-omega*omega*x","variables":["t","x","v"],"parameters":{"omega":values["omega"]}}
    elif name=="O03":q["events"][0]["function"]={"expr":"y-level","variables":["t","y"],"parameters":{"level":values["level"]}}
    elif name=="O04":q["functions"][1]={"expr":"-rate*z","variables":["t","y","z"],"parameters":{"rate":values["rate"]}}
    raw["reference"]["variant"]=values
    raw["provenance"].append({"kind":"gallery_variant","parameters":values})
    return Problem.model_validate(raw)
