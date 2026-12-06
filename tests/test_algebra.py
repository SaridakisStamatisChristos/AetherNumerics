import numpy as np
import pytest
from aethernumerics import solve

def run(method,A,b=None,structure="general"):
    def conv(x):
        a=np.asarray(x)
        if np.iscomplexobj(a):
            if a.ndim==0:return {"re":float(a.real),"im":float(a.imag)}
            return [conv(y) for y in a]
        return a.tolist()
    inputs={"matrix":conv(A),"structure":structure}
    if b is not None:inputs["rhs"]=conv(b)
    return solve({"id":"algebra","kind":"dense","method":{"id":method},"inputs":inputs})

def test_dense_manufactured():
    rng=np.random.default_rng(42)
    for _ in range(100):
        M=rng.normal(size=(8,8));A=M.T@M+np.eye(8);x=rng.normal(size=8)
        r=run("solve",A,A@x,"spd")
        assert r.acceptance=="residual_accepted"
        assert np.allclose(r.outputs["solution"],x,atol=1e-12,rtol=1e-12)

def test_rank_and_condition():
    r=run("least-squares",[[1,1],[2,2]],[2,4])
    assert np.allclose(r.outputs["solution"],[1,1])
    assert r.diagnostics["rank"]==1
    assert run("solve",[[1,1],[2,2]],[2,4]).acceptance=="rejected"
    assert run("cholesky",[[1,2],[2,1]]).acceptance=="rejected"
    A=1/(np.arange(10)[:,None]+np.arange(10)[None,:]+1)
    r=run("solve",A,A@np.ones(10))
    assert r.diagnostics["condition_2"]>1e10
    assert r.diagnostics["forward_accuracy_certified"] is False

def test_factors():
    A=np.array([[0,2],[3,1.]])
    for m in ("lu","qr","svd"):
        r=run(m,A)
        assert r.acceptance=="residual_accepted"
        assert r.diagnostics["reconstruction_error"]<1e-12
    r=run("eig",[[0,-1],[1,0]])
    assert sorted(x["im"] for x in r.outputs["eigenvalues"])==pytest.approx([-1,1])
    assert max(r.diagnostics["eigenpair_residuals"])<1e-12
    A=np.array([[3,1j],[-1j,3]])
    r=run("eigh",A,structure="hermitian")
    assert r.outputs["eigenvalues"]==pytest.approx([2,4])

def test_sparse():
    A=np.diag([2.]*5)+np.diag([-1.]*4,1)+np.diag([-1.]*4,-1)
    from scipy.sparse import csr_matrix
    s=csr_matrix(A)
    inputs={"shape":[5,5],"rowptr":s.indptr.tolist(),"indices":s.indices.tolist(),"data":s.data.tolist(),"rhs":(A@np.ones(5)).tolist(),"structure":"spd"}
    for m in ("sparse-direct","cg","gmres"):
        r=solve({"id":"sparse","kind":"sparse","method":{"id":m},"inputs":inputs})
        assert r.acceptance=="residual_accepted"
        assert np.allclose(r.outputs["solution"],np.ones(5))
