"""Independent, editable scientific comparison laboratories for A–F."""
import math
import numpy as np
from .core import Problem,canonical
from .gallery import template
from .sdk import solve
from .experiments import compare
from .methods.common import infnorm

def runge_study(degree=10,samples=501):
    if type(degree) is not int or not 1<=degree<=64 or type(samples) is not int or not 65<=samples<=10001:raise ValueError("invalid study grid")
    x=np.linspace(-1,1,samples);ref=1/(1+25*x*x)
    rows=[]
    for family,nodes in (("equispaced",np.linspace(-1,1,degree+1)),("chebyshev-lobatto",np.sort(np.cos(np.pi*np.arange(degree+1)/degree)))):
        y=1/(1+25*nodes*nodes)
        p={"id":"runge-"+family,"kind":"interpolation","method":{"id":"barycentric"},"inputs":{"nodes":nodes.tolist(),"values":y.tolist(),"queries":x.tolist()}}
        r=solve(p);error=np.asarray(r.outputs["approximation"])-ref
        rows.append({"family":family,"degree":degree,"error_inf":infnorm(error),"signed_error":error.tolist(),"result":r.model_dump(mode="json",by_alias=True)})
    return {"schema":"numerics.laboratory/v1","kind":"runge","grid":x.tolist(),"reference":ref.tolist(),"rows":rows,"claim":"comparison on this grid only"}

def conditioning_study(n=10,relative_perturbation=1e-10):
    if type(n) is not int or not 2<=n<=12 or not math.isfinite(relative_perturbation) or not 0<relative_perturbation<=.1:raise ValueError("invalid conditioning parameters")
    A=1/(np.arange(n)[:,None]+np.arange(n)[None,:]+1)
    exact=np.ones(n);b=A@exact
    # Deliberately perturb along the weakest left singular direction; record the actual direction.
    U,s,Vh=np.linalg.svd(A);delta=relative_perturbation*np.linalg.norm(b)*U[:,-1];rows=[]
    for name,rhs in (("original",b),("perturbed",b+delta)):
        p={"id":"condition-"+name,"kind":"dense","method":{"id":"solve"},"inputs":{"matrix":A.tolist(),"rhs":rhs.tolist(),"structure":"spd"}}
        r=solve(p);row={"name":name,"result":r.model_dump(mode="json",by_alias=True)}
        if "solution" in r.outputs:
            row["forward_error_inf_vs_original"]=infnorm(np.asarray(r.outputs["solution"])-exact)
            row["backward_error"]=r.diagnostics["rhs_metrics"][0]["backward_error"]
        rows.append(row)
    return {"schema":"numerics.laboratory/v1","kind":"conditioning","known_original_solution":exact.tolist(),
            "perturbation":delta.tolist(),"relative_rhs_perturbation_2":float(np.linalg.norm(delta)/np.linalg.norm(b)),
            "singular_values":s.tolist(),"rows":rows,"claim":"perturbed solution compared to original reference, not exact perturbed solution"}

def derivative_study(point=.3):
    p=template("P04").model_dump(mode="json",by_alias=True);p["inputs"]["point"]=point
    levels=[10.**(-k) for k in range(1,19)]
    study=compare({"base":p,"parameter":"step","levels":levels,"reference":math.cos(point),"refinement":"level","slope_window":[0,3]})
    positive=[(i,r["error"]) for i,r in enumerate(study["rows"]) if r["error"] is not None and r["error"]>0]
    best=min(positive,key=lambda v:v[1]) if positive else None
    return {"schema":"numerics.laboratory/v1","kind":"derivative-floor","study":study,
            "minimum_observed_error_level":levels[best[0]] if best else None,"minimum_observed_positive_error":best[1] if best else None,
            "claim":"observed error floor, not a certified optimal step"}

def heat_refinement(mode="temporal",panels=32,final_time=.025):
    if mode not in ("temporal","spatial") or type(panels) is not int or not 4<=panels<=64 or not 0<final_time<=.1:raise ValueError("invalid heat study")
    p=template("D01").model_dump(mode="json",by_alias=True);p["method"]["id"]="backward-euler"
    p["inputs"].update(panels=panels,final_time=final_time)
    if mode=="temporal":
        levels=[final_time/n for n in (10,20,40,80)]
        plan={"base":p,"parameter":"step","levels":levels,"reference_metric":"semidiscrete","error_scope":"final_time","norm":"linf","refinement":"level","slope_window":[0,4]}
    else:
        p["inputs"]["step"]=.1/panels**2
        plan={"base":p,"parameter":"panels","levels":[panels//2,panels,panels*2],"reference_metric":"continuum","error_scope":"final_time","coupled_step_mu":.1,"norm":"linf","slope_window":[0,3]}
    return {"schema":"numerics.laboratory/v1","kind":"heat-"+mode,"study":compare(plan)}
