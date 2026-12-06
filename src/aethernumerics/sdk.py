"""SDK dispatch. Registry entries are added with implemented methods."""
import importlib.metadata
import importlib.util
import platform
import sys
import uuid
from datetime import datetime,timezone
import numpy as np
import scipy
from .core import Problem,Result,Counter,Stop,check_json,Expression,Contract,_DERIVE_PROBLEM_DIGEST
from .prepared import PreparedArrayProblem

REGISTRY={}
def register(kind,*methods):
    def decorator(fn):
        for method in methods:
            if (kind,method) in REGISTRY: raise RuntimeError("duplicate method")
            REGISTRY[kind,method]=fn
        return fn
    return decorator

# Public capability metadata describes actual methods, not a generic promise.
_METHODS={
    "sampled_quadrature": {"trapezoid":("numpy / reference","sampled nodes","panel count"),"simpson":("numpy / reference","sampled nodes","even panel count")},
    "quadrature":{"trapezoid":("reference","fixed nodes","panel count"),"simpson":("reference","fixed nodes","even panel count"),"gauss-legendre":("scipy.special.roots_legendre","weighted nodes","quadrature order"),"adaptive":("scipy.integrate.quad","function evaluations","backend subinterval limit")},
    "interpolation":{m:(b,"queries and knots","query count") for m,b in {"linear":"numpy.interp","pchip":"scipy.interpolate.PchipInterpolator","cubic":"scipy.interpolate.CubicSpline","barycentric":"scipy.interpolate.BarycentricInterpolator"}.items()},
    "approximation":{"chebyshev":("numpy.polynomial.Chebyshev.fit","training and query nodes","query count")},
    "derivative":{m:("reference","stencil evaluations","fixed stencil") for m in ("central","forward","backward","second","richardson")},
    "scalar_root":{m:("scipy.optimize.brentq" if m=="brent" else "reference","function evaluations" if m in ("brent","newton") else "brackets","backend iterations" if m=="brent" else "observed iterations") for m in ("bisection","brent","newton","safeguarded")},
    "vector_root":{"hybr":("scipy.optimize.root","scaled residual evaluations","conservative backend call cap")},
    "dense":{m:("scipy.linalg","terminal algebra diagnostics","preflight only") for m in ("solve","least-squares","lu","qr","cholesky","svd","eig","eigh")},
    "sparse":{"sparse-direct":("scipy.sparse.linalg / scipy.linalg","terminal residual","preflight only"),"cg":("scipy.sparse.linalg.cg","original residual","observed iterations"),"gmres":("scipy.sparse.linalg.gmres","backend relative preconditioned residual","observed iterations")},
    "ivp":{m:("reference" if m in ("euler","rk4") else "scipy.integrate.solve_ivp","accepted time steps","observed steps") for m in ("euler","rk4","rk45","dop853","radau","bdf")},
    "poisson":{"finite-difference":("scipy.linalg / finite differences","grid solution","preflight only")},
    "heat":{m:("reference / scipy.linalg","recorded time steps","observed steps") for m in ("ftcs","backward-euler")},
    "stability":{m:("numpy / reference","amplification grid","preflight only") for m in ("euler","rk4","backward-euler")},
}

def method_descriptors():
    records=[]
    for k,m in sorted(REGISTRY):
        backend,trace,budget=_METHODS[k][m]
        records.append({"kind":k,"id":m,"dtype":["float64","complex128"] if k=="dense" else ["float64"],
                        "backend":backend,"portable":True,"trace_contract":trace,"iteration_budget":budget,
                        "cancellation":"cooperative at adapter checkpoints; native calls are not interruptible in-process",
                        "required_extras":[],"options_schema":"typed problem inputs"})
    return tuple(records)

def capabilities():
    return {"version":importlib.metadata.version("aethernumerics"),"python":sys.version.split()[0],"platform":platform.platform(),"numpy":np.__version__,
            "scipy":scipy.__version__,"methods":list(method_descriptors()),
            "studio":all(importlib.util.find_spec(m) is not None for m in ("fastapi","uvicorn","matplotlib"))}

def validate(problem,*,_counter=None,_structural=True):
    p=problem.to_problem() if type(problem) is PreparedArrayProblem else Problem.model_validate(problem.model_dump(mode="json",by_alias=True) if isinstance(problem,Problem) else problem)
    from .expressions import compile_expression
    def check(v):
        if isinstance(v,Expression):compile_expression(v,_counter)
        elif isinstance(v,Contract):
            for name in type(v).model_fields:check(getattr(v,name))
        elif isinstance(v,(tuple,list)):
            if len(v)>=64 and all(type(x) is float for x in v):return
            for x in v:check(x)
    check(p.inputs)
    if (p.kind,p.method.id) not in REGISTRY: raise ValueError("unsupported method/kind")
    if _structural:
        from .validation import check_structure
        check_structure(p)
    return p

def solve(problem,*,cancel=None,progress=None):
    started=datetime.now(timezone.utc).isoformat();run_id=uuid.uuid4().hex
    from .trusted import TrustedProblem
    trusted=isinstance(problem,TrustedProblem)
    prepared=type(problem) is PreparedArrayProblem
    if prepared:
        p,arrays=problem._materialize()
        c=Counter(p.budget,cancel,progress)
        c.prepared_arrays=arrays
    elif trusted:
        c=Counter(problem.problem.budget,cancel,progress)
        c.callbacks=problem.callbacks
        p=validate(problem.problem,_counter=c,_structural=False)
    else:
        p=validate(problem,_structural=False)
        c=Counter(p.budget,cancel,progress)
    provenance={"numpy":np.__version__,"scipy":scipy.__version__,"dtype":"float64",
                "units":dict(p.units),"tolerances":p.tolerances.model_dump(),"budget":p.budget.model_dump(),
                "input_provenance":list(p.provenance),"portable_problem":not trusted,"python":sys.version.split()[0],
                "platform":platform.platform(),"version":importlib.metadata.version("aethernumerics") }
    try:
        c.check()
        from .validation import structural_issues
        issues=structural_issues(p)
        if issues:
            raise Stop("invalid_domain","; ".join(path+": "+message for path,message in issues),{"diagnostics":{"field_path":issues[0][0],"validation_issues":[{"field_path":path,"message":message} for path,message in issues]}})
        data=REGISTRY[p.kind,p.method.id](p,c)
        from .references import attach_reference
        data=attach_reference(p,data)
        c.check()
        check_json(data)
    except Stop as exc:
        data={**exc.partial,"termination":exc.status,"acceptance":"rejected","warnings":(str(exc),)}
    except (ValueError,ArithmeticError,np.linalg.LinAlgError) as exc:
        data={"termination":"failed","acceptance":"rejected","warnings":(str(exc),)}
    if p.kind=="dense":
        def is_complex(v):return hasattr(v,"re") or isinstance(v,(tuple,list)) and any(is_complex(x) for x in v)
        if is_complex(p.inputs.matrix) or is_complex(p.inputs.rhs):provenance["dtype"]="complex128"
    descriptor=next(d for d in method_descriptors() if d["kind"]==p.kind and d["id"]==p.method.id)
    provenance["backend"]=descriptor["backend"]
    provenance["scientific_problem"]=p.model_dump(mode="json",by_alias=True,exclude={"title","render","id","revision"})
    provenance["presentation_digest"]=p.presentation_digest()
    provenance["method_requested"]=p.method.id
    provenance["method_effective"]=data.get("diagnostics",{}).get("effective_algorithm",p.method.id)
    return Result.model_validate({"problem_digest":"","run_id":run_id,"started_utc":started,"finished_utc":datetime.now(timezone.utc).isoformat(),"method":p.method.id,"resources":c.report(),"provenance":provenance,**data},context={_DERIVE_PROBLEM_DIGEST:problem if prepared else True})

from .methods import quadrature, approximation, differentiation, roots

from .methods import algebra, sparse

from .methods import ivp, pde, stability
