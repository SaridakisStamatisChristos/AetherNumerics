"""SDK dispatch. Registry entries are added with implemented methods."""
import importlib.metadata
import importlib.util
import platform
import sys
import numpy as np
import scipy
from .core import Problem,Result,Counter,Stop,canonical

REGISTRY={}
def register(kind,*methods):
    def decorator(fn):
        for method in methods:
            if (kind,method) in REGISTRY: raise RuntimeError("duplicate method")
            REGISTRY[kind,method]=fn
        return fn
    return decorator

def capabilities():
    return {"python":sys.version.split()[0],"platform":platform.platform(),"numpy":np.__version__,
            "scipy":scipy.__version__,"methods":[{"kind":k,"id":m} for k,m in sorted(REGISTRY)],
            "studio":all(importlib.util.find_spec(m) is not None for m in ("fastapi","uvicorn","matplotlib"))}

def validate(problem):
    p=Problem.model_validate(problem)
    if (p.kind,p.method.id) not in REGISTRY: raise ValueError("unsupported method/kind")
    return p

def solve(problem,*,cancel=None,progress=None):
    p=validate(problem)
    c=Counter(p.budget,cancel,progress)
    provenance={"numpy":np.__version__,"scipy":scipy.__version__,"dtype":"float64",
                "units":dict(p.units),"tolerances":p.tolerances.model_dump(),"budget":p.budget.model_dump()}
    try:
        c.check()
        data=REGISTRY[p.kind,p.method.id](p,c)
        from .references import attach_reference
        data=attach_reference(p,data)
        c.check()
        canonical(data)
    except Stop as exc:
        data={"termination":exc.status,"acceptance":"rejected","warnings":(str(exc),)}
    except (ValueError,ArithmeticError,np.linalg.LinAlgError) as exc:
        data={"termination":"failed","acceptance":"rejected","warnings":(str(exc),)}
    return Result(problem_digest=p.digest(),method=p.method.id,resources=c.report(),provenance=provenance,**data)

from .methods import quadrature, approximation, differentiation, roots

from .methods import algebra, sparse

from .methods import ivp, pde, stability
