"""Explicit in-process callbacks; never executable from serialized projects."""
from dataclasses import dataclass
from types import MappingProxyType
from collections.abc import Mapping,Callable
import secrets
from .core import Problem, Expression

@dataclass(frozen=True)
class TrustedProblem:
    problem: Problem
    callbacks: Mapping[str,Callable]

def trusted_problem(problem,bindings):
    """Bind callbacks to expression locations, e.g. 'function' or 'functions.0'.

    The base expression supplies variable names/arity only. The callback
    receives positional floats. A unique identity prevents reproducibility
    claims for opaque Python state. Reference fixtures are disabled.
    """
    p=Problem.model_validate(problem)
    raw=p.model_dump(mode="json",by_alias=True)
    if not bindings:raise ValueError("at least one callable binding required")
    callbacks={}
    nonce=secrets.token_hex(16)
    for i,(path,fn) in enumerate(bindings.items()):
        if not callable(fn) or not isinstance(path,str):raise ValueError("invalid callable binding")
        node=raw["inputs"]
        for key in path.split("."):
            if isinstance(node,list):
                if not key.isdecimal():raise ValueError("invalid expression path")
                node=node[int(key)]
            else:node=node[key]
        spec=Expression.model_validate(node)
        marker="trusted_"+nonce+"_"+str(i)
        node.clear();node.update(expr=marker,variables=list(spec.variables),parameters={marker:0.})
        callbacks[marker]=fn
    raw["reference"]=None
    raw["provenance"].append({"kind":"trusted_python_callback","identity":nonce,"portable":False,"reproducibility":"opaque callable state"})
    return TrustedProblem(Problem.model_validate(raw),MappingProxyType(callbacks))
