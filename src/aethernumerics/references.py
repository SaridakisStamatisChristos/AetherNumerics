"""Reference comparisons scoped to the exact mathematical fixture.

An edited function or matrix is not automatically the original analytic problem.
A reference mismatch leaves the numerical result intact and the reference unverified.
"""
import math
import numpy as np
from .gallery import template
from .core import canonical

IDS={"x2-integral":"Q01","exp-integral":"Q02","sin-integral":"Q03","x6-integral":"Q04","runge":"P01",
     "exp-curve":"P03","cos-derivative":"P04","sqrt2":"R01","circle-line":"R03","spd-2":"L01",
     "hilbert-ones":"L02","rank-one":"L03","sparse-sine":"L04","decay":"O01","oscillator":"O02",
     "linear-ivp":"O03","stiff-decay":"O04","heat-sine":"D01","poisson-sine":"D02"}
# Only changes that preserve the reference formula/target are allowed here.
EDITABLE={"Q01":{"bounds","panels"},"Q02":{"bounds","panels"},"Q03":{"bounds","panels","breakpoints"},
          "Q04":{"bounds","panels"},"P01":{"queries"},"P03":{"queries","degree"},"P04":{"point","step","domain","smooth_assumption"},
          "R01":{"bracket","initial"},"R03":{"initial"},"O01":{"step","t_span","sampling","max_step"},
          "O02":{"step","t_span","sampling","max_step"},"O03":{"step","t_span","sampling","max_step"},
          "O04":{"step","t_span","sampling","max_step"},"D01":{"panels","step","final_time","diffusivity","guarded","sampling_stride"},"D02":{"panels"}}

def attach_reference(p,data):
    if not p.reference or data.get("acceptance")=="rejected":return data
    ref=p.reference.id;diag=data.setdefault("diagnostics",{});out=data.get("outputs",{})
    id=IDS.get(ref)
    if not id:
        diag["reference_status"]="unsupported reference";return data
    try:original=template(id,**p.reference.variant)
    except ValueError:
        diag["reference_status"]="invalid fixture variant";return data
    variant=p.reference.variant;q=p.inputs.model_dump(mode="json");q0=original.inputs.model_dump(mode="json")
    if p.kind!=original.kind or any(q.get(k)!=v for k,v in q0.items() if k not in EDITABLE.get(id,set())):
        diag["reference_status"]="edited mathematical problem; original reference not applied";return data
    try:
        if id in ("Q01","Q02","Q03","Q04"):
            a,b=q["bounds"]
            degree=variant.get("degree",6)
            F={"Q01":lambda x:x**3/3,"Q02":math.exp,"Q03":lambda x:-math.cos(x),"Q04":lambda x:x**(degree+1)/(degree+1)}[id]
            value=out["value"];expected=F(b)-F(a);formula={"Q01":"(b³-a³)/3","Q02":"exp(b)-exp(a)","Q03":"cos(a)-cos(b)","Q04":f"(b^{degree+1}-a^{degree+1})/{degree+1}"}[id]
        elif id in ("P01","P03"):
            x=np.asarray(out["queries"]);value=out["approximation"];expected=1/(1+25*x*x) if id=="P01" else np.exp(x);formula="Runge function" if id=="P01" else "exp(x)"
        elif id=="P04":
            if p.method.id=="second":expected=-math.sin(q["point"]);formula="-sin(x)"
            else:expected=math.cos(q["point"]);formula="cos(x)"
            value=out["value"]
        elif id=="R01":value=out["root"];expected=math.copysign(math.sqrt(2),value);formula="selected signed sqrt(2)"
        elif id=="R03":
            value=np.asarray(out["root"]);expected=np.full(2,math.copysign(math.sqrt(.5),value[0]));formula="selected circle-line intersection"
        elif id in ("L01","L02","L03","L04"):
            value=out["solution"]
            n=q["shape"][0] if id=="L04" else len(q.get("matrix",[]))
            delta=variant.get("perturbation",0.)
            if id=="L04":
                h=1/(n+1);expected=(np.pi**2/(4/h**2*math.sin(math.pi*h/2)**2)*np.sin(math.pi*np.arange(1,n+1)*h)).tolist()
            else:expected={"L01":[(1+3*delta)/11,(7-delta)/11],"L02":[1.]*n,"L03":[1,1]}[id]
            formula="manufactured algebraic solution"
        elif id.startswith("O"):
            x=np.asarray(out["times"])-q["t_span"][0];value=out["states"]
            if id=="O01":expected=np.exp(-x)[:,None];formula="exp(-t)"
            elif id=="O02":
                omega=variant.get("omega",1.)
                expected=np.column_stack([np.cos(omega*x),-omega*np.sin(omega*x)]);formula="cos(omega*t), -omega*sin(omega*t)"
                energy=.5*(omega**2*np.asarray(value)[:,0]**2+np.asarray(value)[:,1]**2);out["energy"]=energy.tolist();diag["energy_drift_inf"]=float(np.max(abs(energy-.5*omega**2)))
            elif id=="O03":expected=x[:,None];formula="y=t-t0"
            else:expected=np.exp(-np.outer(x,[1,variant.get("rate",100.)]));formula="two independent exponential modes"
        elif id=="D01":
            x=np.asarray(out["nodes"]);t=np.asarray(out["times"]);value=out["states"]
            expected=np.exp(-q["diffusivity"]*math.pi**2*t[:,None])*np.sin(math.pi*x[None,:]);formula="exp(-alpha*pi²*t) sin(pi*x)"
            lam=4*q["panels"]**2*math.sin(math.pi/(2*q["panels"]))**2
            semi=np.exp(-q["diffusivity"]*lam*t[:,None])*np.sin(math.pi*x[None,:])
            diag["semidiscrete_error_inf"]=float(np.max(np.abs(np.asarray(value)-semi)))
            out["semidiscrete_reference"]=semi.tolist();out["semidiscrete_error"]=(np.asarray(value)-semi).tolist()
        elif id=="D02":
            value=out["solution"];expected=np.sin(math.pi*np.asarray(out["nodes"]));formula="sin(pi*x)"
            lam=4*q["panels"]**2*math.sin(math.pi/(2*q["panels"]))**2
            discrete=math.pi**2/lam*expected
            out["discrete_reference"]=discrete.tolist();diag["discrete_reference_error_inf"]=float(np.max(abs(np.asarray(value)-discrete)))
        else:return data
        value=np.asarray(value,dtype=float);expected=np.asarray(expected,dtype=float)
        if value.shape!=expected.shape or not value.size:raise ValueError("reference shape mismatch")
        error=value-expected
        if not np.all(np.isfinite(error)):raise ValueError("nonfinite reference error")
        diag.update({"reference_status":"compared","reference_formula":formula,"reference_error_inf":float(np.max(abs(error))),
                     "reference_tolerance":p.tolerances.atol+p.tolerances.rtol*float(np.max(abs(expected)))})
        out["reference_values"]=expected.tolist();out["reference_error"]=error.tolist()
        if id in ("P01","P03"):diag["off_grid_reference_error"]=diag["reference_error_inf"]
        if id=="D02":diag["continuum_error"]=diag["reference_error_inf"]
        # Comparison is independent evidence, but failing approximation tolerance is not automatically a solver failure.
        if diag["reference_error_inf"]<=diag["reference_tolerance"] and not diag.get("unstable_demonstration",False) and diag.get("eigenvector_basis_accepted",True):
            data["acceptance"]="verified_against_reference"
    except (ValueError,TypeError,KeyError,ArithmeticError) as exc:diag["reference_status"]="unavailable: "+str(exc)
    return data
