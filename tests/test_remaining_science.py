import math
import numpy as np
import pytest
from aethernumerics import solve,compare
from aethernumerics.gallery import template
from aethernumerics.core import Problem

def raw(id):return template(id).model_dump(mode="json",by_alias=True)
def problem(kind,method,inputs,**kwargs):return {"id":"oracle","kind":kind,"method":{"id":method},"inputs":inputs,**kwargs}

def test_scalar_metamorphics():
    rng=np.random.default_rng(20261206)
    for i in range(100):
        a,b=sorted(map(float,rng.uniform(-2,2,2)));m=(a+b)/2
        k=i%8;n=4
        q=problem("quadrature","gauss-legendre",{"function":{"expr":f"x**{k}"},"bounds":[a,b],"panels":n})
        r=solve(q);expected=(b**(k+1)-a**(k+1))/(k+1)
        assert r.outputs["value"]==pytest.approx(expected,abs=1e-10)
        q["inputs"]["bounds"]=[b,a];assert solve(q).outputs["value"]==pytest.approx(-expected,abs=1e-10)
        q["inputs"]["bounds"]=[a,m];l=solve(q).outputs["value"]
        q["inputs"]["bounds"]=[m,b];u=solve(q).outputs["value"]
        assert l+u==pytest.approx(expected,abs=1e-10)

def test_dense_factor_and_permutation_properties():
    rng=np.random.default_rng(671)
    for i in range(100):
        A=rng.normal(size=(4,4));A=A.T@A+np.eye(4);x=rng.normal(size=4);b=A@x
        perm=rng.permutation(4);scale=10.**(i%9-4)
        q=problem("dense","solve",{"matrix":(A[np.ix_(perm,perm)]*scale).tolist(),"rhs":(b[perm]*scale).tolist(),"structure":"spd"})
        r=solve(q);assert np.allclose(r.outputs["solution"],x[perm],rtol=1e-10,atol=1e-10)
        for method in ("qr","svd","cholesky"):
            q["method"]["id"]=method;r=solve(q);assert r.acceptance=="residual_accepted"
            assert r.diagnostics["reconstruction_error"]<1e-12
        z=rng.normal(size=(3,3));H=z+z.T
        r=solve(problem("dense","eigh",{"matrix":H.tolist(),"structure":"hermitian"}))
        V=np.asarray(r.outputs["eigenvectors"]);e=np.asarray(r.outputs["eigenvalues"])
        assert np.allclose(H@V,V*e,atol=1e-12) and np.allclose(V.T@V,np.eye(3),atol=1e-12)

def test_sparse_independent_dense_oracle():
    rng=np.random.default_rng(811)
    for i in range(100):
        n=3+i%7;d=rng.uniform(3,5,n);a=np.diag(d)+np.diag([-1.]*(n-1),1)+np.diag([-1.]*(n-1),-1)
        x=rng.normal(size=n);b=a@x;rows,cols=np.nonzero(a)
        q=problem("sparse","cg",{"shape":[n,n],"rows":rows.tolist(),"columns":cols.tolist(),"data":a[rows,cols].tolist(),"rhs":b.tolist(),"structure":"spd"})
        r=solve(q);assert r.acceptance=="residual_accepted"
        assert np.allclose(r.outputs["solution"],x,atol=1e-8)
    q=problem("sparse","cg",{"shape":[2,2],"rows":[0,1],"columns":[0,1],"data":[1,-1],"rhs":[1,1],"structure":"spd"})
    assert solve(q).acceptance=="rejected"
    q["inputs"]["columns"]=[0,5];assert solve(q).acceptance=="rejected"

def test_root_stencil_boundaries():
    p=raw("R01");p["reference"]=None;p["inputs"]["function"]["expr"]="x-1";p["inputs"]["bracket"]=[1,2]
    assert solve(p).outputs["root"]==1
    p["inputs"]["function"]={"expr":"x*x+1"};assert solve(p).acceptance=="rejected"
    p["method"]["id"]="newton";p["inputs"]["initial"]=0;assert solve(p).termination=="breakdown"
    p=raw("P04");p["reference"]=None;p["inputs"].update(function={"expr":"abs(x)"},point=0,smooth_assumption=False)
    assert solve(p).diagnostics["differentiability_certified"] is False
    p["method"]["id"]="richardson";assert solve(p).acceptance=="rejected"

def test_100_heat_modes():
    rng=np.random.default_rng(1235)
    for _ in range(100):
        n=int(rng.integers(3,15));mu=float(rng.uniform(.02,.45));dt=mu/n**2
        p=raw("D01");p["inputs"].update(panels=n,step=dt,final_time=4*dt,sampling_stride=2)
        r=solve(p);assert r.diagnostics["accepted_steps"]==4 and len(r.outputs["times"])==3
        mode=np.sin(np.pi*np.asarray(r.outputs["nodes"]));factor=1-4*mu*np.sin(np.pi/(2*n))**2
        assert np.allclose(r.outputs["states"],mode[None,:]*np.array([1,factor**2,factor**4])[:,None],atol=1e-12)

def test_common_grid_and_failed_levels():
    p=raw("O01");p["method"]["id"]="rk45";p["inputs"]["max_step"]=1
    grid=[0,.25,.5,.75,1.]
    s=compare({"base":p,"parameter":"tolerances.rtol","levels":[1e-3,1e-5,1e-7],"norm":"linf","error_scope":"common_grid","common_grid":grid,"refinement":"level"})
    assert all(r["result"]["outputs"]["times"]==grid for r in s["rows"])
    p=raw("Q01");p["method"]["id"]="simpson"
    s=compare({"base":p,"parameter":"panels","levels":[8,9,16],"reference":1/3})
    assert s["failure_count"]==1 and s["slope"] is None

def test_adaptive_partial_and_odd_simpson():
    p=raw("Q03");p["budget"]["max_evaluations"]=2
    r=solve(p);assert r.termination=="budget_exhausted" and len(r.outputs["nodes"])==2 and r.trace["completeness"]=="partial"
    p=raw("Q02");p["inputs"]["panels"]=3
    assert solve(p).acceptance=="rejected"
