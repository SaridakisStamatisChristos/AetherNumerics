import math
import numpy as np
from ..core import Stop

def array_input(q,c,name):
    cached=getattr(c,"prepared_arrays",None)
    return cached[name] if cached is not None and name in cached else np.asarray(getattr(q,name))

def finite(a):
    a=np.asarray(a)
    if not np.all(np.isfinite(a)):raise Stop("invalid_domain","nonfinite numerical output")
    return a

def arr(a):
    a=finite(a)
    if np.iscomplexobj(a):
        if a.ndim==0:return {"re":float(a.real),"im":float(a.imag)}
        return [arr(x) for x in a]
    return a.tolist()

def infnorm(a):
    a=finite(a)
    return float(np.max(np.abs(a))) if a.size else 0.

def outcome(outputs,diagnostics=None,trace=None,*,termination="completed",acceptance="candidate_only",warnings=()):
    return {"outputs":outputs,"diagnostics":diagnostics or {},"trace":trace or {},
            "termination":termination,"acceptance":acceptance,"warnings":tuple(warnings)}

def fail(message,status="invalid_domain"):
    raise Stop(status,message)

def scalar_eval(spec,counter):
    from ..expressions import compile_expression
    if len(spec.variables)!=1:fail("scalar function must have exactly one variable")
    return compile_expression(spec,counter)

def ref_scalar(p,value,reference):
    if reference is None:return "candidate_only",{}
    error=abs(value-reference)
    tol=p.tolerances.atol+p.tolerances.rtol*abs(reference)
    return ("verified_against_reference" if error<=tol else "rejected"),{"reference_value":reference,"reference_error":error,"reference_tolerance":tol}
