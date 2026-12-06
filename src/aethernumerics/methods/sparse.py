"""Validated CSR, bounded sparse direct and iterative solves."""
import warnings
import numpy as np
from scipy import sparse
from scipy.sparse import linalg as sla
from scipy.linalg import cholesky,LinAlgError
from ..sdk import register
from .common import arr,fail,outcome,infnorm,finite

def csr(q,c):
    n,m=q.shape
    if n!=m or len(q.rhs)!=n:fail("square sparse matrix and matching RHS required")
    if len(q.rowptr)!=n+1 or q.rowptr[0]!=0 or q.rowptr[-1]!=len(q.indices) or len(q.indices)!=len(q.data):
        fail("malformed CSR lengths")
    if any(a>b for a,b in zip(q.rowptr,q.rowptr[1:])) or any(j<0 or j>=m for j in q.indices):
        fail("malformed CSR indices")
    c.check(memory=(len(q.data)*32+n*64))
    A=sparse.csr_matrix((q.data,q.indices,q.rowptr),shape=(n,m),dtype=float)
    A.sum_duplicates();A.sort_indices()
    finite(A.data)
    return A

@register("sparse","sparse-direct","cg","gmres")
def sparse_solve(p,c):
    q=p.inputs;m=p.method.id;t=p.tolerances
    A=csr(q,c);b=np.asarray(q.rhs);n=len(b);history=[]
    if m=="cg":
        if q.structure!="spd":fail("CG requires SPD declaration")
        diff=A-A.T
        if diff.nnz and np.max(np.abs(diff.data))>t.atol:fail("CG requires symmetry")
        # No claim of qualified SPD for large input without an explicit provenance contract.
        if n>512:fail("CG SPD verification cap; use another solver","unsupported")
        c.check(memory=n*n*24)
        try:cholesky(A.toarray())
        except LinAlgError:fail("CG matrix is not SPD")
    if m=="sparse-direct":
        # Conservative dense upper-bound preflight for possible sparse fill.
        c.check(memory=n*n*24)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            x=sla.spsolve(A,b)
        if caught or not np.all(np.isfinite(x)):fail("sparse singularity or backend warning","singular")
        info=0
    elif m=="cg":
        def cb(x):
            c.check(iterations=1);history.append(infnorm(b-A@x))
        x,info=sla.cg(A,b,rtol=t.residual_rtol,atol=t.residual_atol,maxiter=c.budget.max_iterations,callback=cb)
    else:
        restart=min(30,n,c.budget.max_iterations)
        c.check(memory=n*(restart+6)*16+restart**2*16)
        def cb(r):
            c.check(iterations=1);history.append(float(r))
        x,info=sla.gmres(A,b,rtol=t.residual_rtol,atol=t.residual_atol,maxiter=c.budget.max_iterations,
                         restart=restart,callback=cb,callback_type="legacy")
    r=finite(b-A@x)
    rn=infnorm(r);bn=infnorm(b);an=float(np.max(np.asarray(abs(A).sum(axis=1))))
    den=an*infnorm(x)+bn
    eta=rn/den if den and np.isfinite(den) else (0. if rn==0 and den==0 else None)
    threshold=t.residual_atol+t.residual_rtol*bn
    accepted=info==0 and rn<=threshold
    kind="original_residual_inf" if m=="cg" else "backend_relative_preconditioned_residual" if m=="gmres" else "none"
    return outcome({"solution":arr(x),"residual":arr(r),"rhs":arr(b),"history":history,
                    "csr":{"shape":list(A.shape),"rowptr":arr(A.indptr),"indices":arr(A.indices),"data":arr(A.data)}},
                   {"residual_inf":rn,"threshold":threshold,"backward_error":eta,"backend_info":int(info),
                    "preconditioner":"none","nnz":int(A.nnz)},
                   {"kind":kind,"observed":True,"completeness":"complete" if m!="sparse-direct" else "not_applicable"},
                   termination="completed" if m=="sparse-direct" else "converged" if info==0 else "max_iterations" if info>0 else "breakdown",
                   acceptance="residual_accepted" if accepted else "rejected")
