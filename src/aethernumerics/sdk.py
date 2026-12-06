"""SDK dispatch. Registry entries are added with implemented methods."""
import importlib.metadata
import importlib.util
import platform
import sys
import uuid
from datetime import datetime,timezone
import numpy as np
import scipy
from .core import Problem,Result,Counter,Stop,canonical,Expression,Contract

REGISTRY={}
def register(kind,*methods):
    def decorator(fn):
        for method in methods:
            if (kind,method) in REGISTRY: raise RuntimeError("duplicate method")
            REGISTRY[kind,method]=fn
        return fn
    return decorator

def method_descriptors():
    return tuple({"kind":k,"id":m,"dtype":["float64","complex128"] if k=="dense" else ["float64"],
                  "backend":"NumPy/SciPy + bounded reference adapters","portable":True}
                 for k,m in sorted(REGISTRY))

def capabilities():
    return {"version":importlib.metadata.version("aethernumerics"),"python":sys.version.split()[0],"platform":platform.platform(),"numpy":np.__version__,
            "scipy":scipy.__version__,"methods":list(method_descriptors()),
            "studio":all(importlib.util.find_spec(m) is not None for m in ("fastapi","uvicorn","matplotlib"))}

def validate(problem,*,_counter=None):
    p=Problem.model_validate(problem.model_dump(mode="json",by_alias=True) if isinstance(problem,Problem) else problem)
    from .expressions import compile_expression
    def check(v):
        if isinstance(v,Expression):compile_expression(v,_counter)
        elif isinstance(v,Contract):
            for name in type(v).model_fields:check(getattr(v,name))
        elif isinstance(v,(tuple,list)):
            for x in v:check(x)
    check(p.inputs)
    if (p.kind,p.method.id) not in REGISTRY: raise ValueError("unsupported method/kind")
    return p

def solve(problem,*,cancel=None,progress=None):
    started=datetime.now(timezone.utc).isoformat();run_id=uuid.uuid4().hex
    from .trusted import TrustedProblem
    trusted=isinstance(problem,TrustedProblem)
    if trusted:
        c=Counter(problem.problem.budget,cancel,progress)
        c.callbacks=problem.callbacks
        p=validate(problem.problem,_counter=c)
    else:
        p=validate(problem)
        c=Counter(p.budget,cancel,progress)
    provenance={"numpy":np.__version__,"scipy":scipy.__version__,"dtype":"float64",
                "units":dict(p.units),"tolerances":p.tolerances.model_dump(),"budget":p.budget.model_dump(),
                "input_provenance":list(p.provenance),"portable_problem":not trusted,"python":sys.version.split()[0],
                "platform":platform.platform(),"version":importlib.metadata.version("aethernumerics") }
    try:
        c.check()
        data=REGISTRY[p.kind,p.method.id](p,c)
        from .references import attach_reference
        data=attach_reference(p,data)
        c.check()
        canonical(data)
    except Stop as exc:
        data={**exc.partial,"termination":exc.status,"acceptance":"rejected","warnings":(str(exc),)}
    except (ValueError,ArithmeticError,np.linalg.LinAlgError) as exc:
        data={"termination":"failed","acceptance":"rejected","warnings":(str(exc),)}
    if p.kind=="dense" and any(hasattr(v,"re") for row in p.inputs.matrix for v in row):provenance["dtype"]="complex128"
    provenance["method_requested"]=p.method.id
    provenance["method_effective"]=data.get("diagnostics",{}).get("effective_algorithm",p.method.id)
    return Result(problem_digest=p.digest(),run_id=run_id,started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),method=p.method.id,resources=c.report(),provenance=provenance,**data)

from .methods import quadrature, approximation, differentiation, roots

from .methods import algebra, sparse

from .methods import ivp, pde, stability
