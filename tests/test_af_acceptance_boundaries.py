"""Targeted A–F closure falsifiers; original tolerances and suites remain intact."""
import json
import math
import numpy as np
import pytest
from aethernumerics import solve,validate
from aethernumerics.core import Problem,Expression,Stop
from aethernumerics.expressions import compile_expression,evaluate_samples
from aethernumerics.gallery import template,gallery
from aethernumerics.sdk import method_descriptors,REGISTRY

def p(kind,method,inputs,**kwargs):
    return {"id":"boundary","kind":kind,"method":{"id":method},"inputs":inputs,**kwargs}

def raw(id):return template(id).model_dump(mode="json",by_alias=True)

def test_A2_A4_registry_serialization_and_cancellation():
    d=method_descriptors()
    assert {(v["kind"],v["id"]) for v in d}==set(REGISTRY)
    assert all(v["trace_contract"] and v["iteration_budget"] and v["cancellation"] for v in d)
    for problem in gallery():
        original=problem.model_dump(mode="json",by_alias=True)
        other=Problem.model_validate_json(json.dumps(original))
        assert other.digest()==problem.digest()
        a,b=solve(problem),solve(other)
        assert a.scientific_digest()==b.scientific_digest()
        c=solve(problem,cancel=lambda:True)
        assert c.termination=="cancelled" and c.acceptance=="rejected"
    q=raw("Q01");q["method"]["id"]="not-implemented"
    with pytest.raises(ValueError):validate(q)
    q=raw("Q01");q["method"]["options"]={"hidden":True}
    with pytest.raises(ValueError):validate(q)

def test_A3_scalar_vector_polynomial_oracle():
    rng=np.random.default_rng(20261206)
    for _ in range(100):
        a,b,c=map(float,rng.uniform(-3,3,3))
        x=rng.uniform(-2,2,8)
        spec=Expression(expr="a*x*x+b*x+c",parameters={"a":a,"b":b,"c":c})
        result=evaluate_samples(spec,x)
        assert all(result["validity"])
        assert np.allclose(result["values"],a*x*x+b*x+c,atol=1e-13)
        assert result["values"]==[compile_expression(spec)(v) for v in x]
    result=evaluate_samples(Expression(expr="1/x"),[-1,0,1])
    assert result["validity"]==[True,False,True] and result["values"][1] is None
    for expr in ("x.__class__","__import__('os')","x**129","unknown(x)","x[0]"):
        with pytest.raises(ValueError):compile_expression(Expression(expr=expr))

def test_A5_identity_axes():
    q=raw("Q01");a=Problem.model_validate(q)
    q["title"]="presentation";q["revision"]+=1;b=Problem.model_validate(q)
    assert a.digest()==b.digest() and a.presentation_digest()!=b.presentation_digest()
    for change in (lambda x:x["method"].update(id="simpson"),lambda x:x["tolerances"].update(atol=1e-6),lambda x:x["inputs"].update(panels=31)):
        q=raw("Q01");change(q);assert Problem.model_validate(q).digest()!=a.digest()
    for name in ("max_evaluations","max_iterations","max_memory_bytes","wall_seconds"):
        q=raw("Q01");q["budget"][name]=0
        with pytest.raises(ValueError):Problem.model_validate(q)

def test_B2_adaptive_split_and_warning():
    q=p("quadrature","adaptive",{"function":{"expr":"sin(x)"},"bounds":[0,math.pi]})
    assert solve(q).outputs["value"]==pytest.approx(2,abs=1e-10)
    q["inputs"]["breakpoints"]=[1.]
    assert solve(q).outputs["value"]==pytest.approx(2,abs=1e-10)
    q["inputs"]["bounds"]=[math.pi,0]
    assert solve(q).outputs["value"]==pytest.approx(-2,abs=1e-10)
    q["inputs"]={"function":{"expr":"abs(x-.1234567)"},"bounds":[0,1]}
    q["budget"]={"max_iterations":1}
    r=solve(q);assert r.acceptance=="rejected" and r.warnings

def test_B3_natural_cubic_and_B4_order():
    q=p("interpolation","cubic",{"nodes":[0,1,2,3],"values":[0,1,-1,0],"queries":[0,1,2,3]})
    r=solve(q);assert r.outputs["approximation"]==pytest.approx([0,1,-1,0],abs=1e-12)
    assert r.diagnostics["endpoint_second_derivatives"]==pytest.approx([0,0],abs=1e-12)
    q["inputs"]["nodes"]=[0,1,1,3]
    with pytest.raises(ValueError):validate(q)
    for method in ("forward","backward"):
        q=p("derivative",method,{"function":{"expr":"exp(x)"},"point":.3,"step":.01})
        e=abs(solve(q).outputs["value"]-math.exp(.3))
        q["inputs"]["step"]=.005
        e2=abs(solve(q).outputs["value"]-math.exp(.3))
        assert math.log2(e/e2)==pytest.approx(1,abs=.01)

def test_B5_extreme_bracket_and_partial_vector_trace():
    q=p("scalar_root","bisection",{"function":{"expr":"x"},"bracket":[-1e308,1e308]})
    r=solve(q);assert r.outputs["root"]==0 and r.diagnostics["bracket_width"]==0
    q["inputs"]={"function":{"expr":"x-1.0"},"bracket":[1.,math.nextafter(1.,2.)]}
    assert solve(q).diagnostics["reason"]=="exact endpoint"
    q=raw("R03");q["budget"]["max_iterations"]=2
    r=solve(q);assert r.termination=="budget_exhausted" and r.trace["completeness"]=="partial"
    assert len(r.outputs["evaluation_points"])==len(r.outputs["residual_history"])==2

def test_C1_20x20_and_complex_multi_rhs():
    rng=np.random.default_rng(907)
    for _ in range(100):
        a=rng.normal(size=(20,20));a=a.T@a+10*np.eye(20);x=rng.normal(size=(20,2));b=a@x
        r=solve(p("dense","solve",{"matrix":a.tolist(),"rhs":b.tolist(),"structure":"spd"}))
        assert r.acceptance=="residual_accepted"
        assert np.max(abs(a@np.asarray(r.outputs["solution"])-b))/max(1.,np.max(abs(b)))<=1e-12
    a=np.array([[3,1+1j],[1-1j,4]],complex);x=np.array([[1+2j,0],[2-1j,0]]);b=a@x
    def enc(m):return [[{"re":float(v.real),"im":float(v.imag)} for v in row] for row in m]
    r=solve(p("dense","solve",{"matrix":enc(a),"rhs":enc(b),"structure":"hermitian"}))
    assert r.acceptance=="residual_accepted" and r.diagnostics["rhs_metrics"][1]["backward_error"]==0

def test_C2_C4_repeated_subspaces_and_eigen_scale():
    def decode(v):
        return np.array([[complex(x["re"],x["im"]) if isinstance(x,dict) else x for x in row] for row in v])
    q=p("dense","svd",{"matrix":[[{"re":0,"im":2},0,0],[0,2,0]]})
    r=solve(q);assert r.acceptance=="residual_accepted" and r.diagnostics["rank"]==2
    assert np.allclose(decode(r.outputs["U"])@np.diag(r.outputs["s"])@decode(r.outputs["Vh"]),[[2j,0,0],[0,2,0]],atol=1e-12)
    q=p("dense","eig",{"matrix":[[0,0],[0,0]]})
    r=solve(q);assert r.diagnostics["eigenpair_residuals"]==[0,0]
    q["inputs"]["matrix"]=[[1e200,1e200],[0,1e200]]
    r=solve(q);assert r.acceptance=="candidate_only" and r.diagnostics["scaled_nonnormality_frobenius"]>0
    assert r.diagnostics["individual_eigenpair_residuals_accepted"] and not r.diagnostics["eigenvector_basis_accepted"]
    q["method"]["id"]="eigh";assert solve(q).acceptance=="rejected"

def test_C5_empty_row_memory_and_gmres_limit():
    q=p("sparse","gmres",{"shape":[2,2],"rows":[0,1],"columns":[0,1],"data":[1,2],"rhs":[1,1]},budget={"max_iterations":1})
    r=solve(q);assert r.termination=="max_iterations" and r.acceptance=="rejected"
    q["inputs"].update(rows=[0],columns=[0],data=[1])
    assert solve(q).termination=="singular"
    q=p("sparse","sparse-direct",{"shape":[20,20],"rows":list(range(20))+[0],"columns":list(range(20))+[19],"data":[2]*21,"rhs":[1]*20},budget={"max_memory_bytes":4096})
    assert solve(q).termination=="budget_exhausted"

def test_D1_D2_stationary_stiff_and_sampling():
    q=raw("O01");q["reference"]=None;q["inputs"]["t_span"]=[1,1]
    r=solve(q);assert r.outputs["times"]==[1] and r.diagnostics["accepted_steps"]==0
    q["inputs"]["functions"]=[]
    assert solve(q).acceptance=="rejected"
    for method in ("radau","bdf","dop853","rk45"):
        q=p("ivp",method,{"functions":[{"expr":"-y","variables":["t","y"]},{"expr":"-10*z","variables":["t","z","y"]}],"initial":[1,1],"t_span":[0,1],"sampling":[0,.5,1]})
        # Both RHS expressions take t,y,z in the same declared order.
        q["inputs"]["functions"][0]["variables"]=["t","y","z"]
        q["inputs"]["functions"][1]["variables"]=["t","y","z"]
        r=solve(q);assert r.termination=="completed"
        assert np.allclose(r.outputs["states"],np.exp(-np.outer([0,.5,1],[1,10])),atol=1e-6)
    q["method"]["id"]="radau";q["inputs"]["jacobian"]=[[{"expr":"0","variables":["t","y","z"]}]]
    assert solve(q).acceptance=="rejected"
    q["inputs"].pop("jacobian");q["inputs"]["sampling"]=[0,1,.5]
    assert solve(q).acceptance=="rejected"

def test_D4_unsafe_demo_is_not_verified():
    q=raw("D01");q["inputs"].update(panels=8,step=.01,final_time=.02,guarded=False)
    r=solve(q);assert r.diagnostics["unstable_demonstration"] and r.acceptance!="verified_against_reference"
    q["inputs"]["guarded"]=True;assert solve(q).acceptance=="rejected"
