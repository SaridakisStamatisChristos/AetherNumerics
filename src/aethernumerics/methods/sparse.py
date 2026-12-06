"""Validated CSR, bounded sparse direct and iterative solves."""
import warnings
import numpy as np
from scipy import sparse
from scipy.sparse import linalg as sla
from scipy.linalg import cholesky,LinAlgError,solve_banded
from ..sdk import register
from .common import arr,fail,outcome,infnorm,finite

def csr(q,c):
    n,m=q.shape
    if n!=m or len(q.rhs)!=n:fail("square sparse matrix and matching RHS required")
    if n>100000:fail("sparse dimension cap")
    if q.rows is not None or q.columns is not None:
        if q.rows is None or q.columns is None or q.rowptr or q.indices or not len(q.rows)==len(q.columns)==len(q.data):
            fail("malformed COO representation")
        if any(i<0 or i>=n for i in q.rows) or any(j<0 or j>=m for j in q.columns):fail("COO index out of range")
        c.check(memory=len(q.data)*48+n*64)
        A=sparse.coo_matrix((q.data,(q.rows,q.columns)),shape=(n,m)).tocsr()
        A.sum_duplicates();A.sort_indices();finite(A.data)
        return A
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
    c.check(memory=A.data.nbytes+A.indices.nbytes+A.indptr.nbytes+n*128)
    if np.any(np.diff(A.indptr)==0):fail("empty sparse row; system cannot have a unique solution","singular")
    if m=="cg":
        if q.structure!="spd":fail("CG requires SPD declaration")
        diff=A-A.T
        if diff.nnz and np.max(np.abs(diff.data))>t.atol:fail("CG requires symmetry")
        # No claim of qualified SPD for large input without an explicit provenance contract.
        if n>512:
            if not q.spd_provenance:fail("large CG matrix requires explicit SPD provenance","unsupported")
        else:
            c.check(memory=n*n*24)
            try:cholesky(A.toarray())
            except LinAlgError:fail("CG matrix is not SPD")
    effective=m
    if m=="sparse-direct":
        coo=A.tocoo()
        band=int(np.max(abs(coo.row-coo.col))) if A.nnz else 0
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                if band<=1:
                    # Tridiagonal LAPACK storage has bounded linear work space.
                    c.check(memory=n*128)
                    ab=np.zeros((3,n))
                    ab[1]=A.diagonal()
                    ab[0,1:]=A.diagonal(1)
                    ab[2,:-1]=A.diagonal(-1)
                    x=solve_banded((1,1),ab,b)
                    effective="tridiagonal-banded-direct"
                else:
                    # Conservative upper bound for generic sparse fill.
                    c.check(memory=n*n*24)
                    x=sla.spsolve(A,b)
            except LinAlgError:fail("singular sparse system","singular")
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
    if not np.isfinite(an):fail("sparse matrix norm overflow")
    scale=max(an,bn,1.)
    den=(an/scale)*infnorm(x)+bn/scale
    eta=(rn/scale)/den if den and np.isfinite(den) else (0. if rn==0 and den==0 else None)
    threshold=t.residual_atol+t.residual_rtol*bn
    accepted=info==0 and rn<=threshold
    kind="original_residual_inf" if m=="cg" else "backend_relative_preconditioned_residual" if m=="gmres" else "none"
    return outcome({"solution":arr(x),"residual":arr(r),"rhs":arr(b),"history":history,
                    "csr":{"shape":list(A.shape),"rowptr":arr(A.indptr),"indices":arr(A.indices),"data":arr(A.data)}},
                   {"residual_inf":rn,"threshold":threshold,"backward_error":eta,"backend_info":int(info),"effective_algorithm":effective,
                    "preconditioner":"none","nnz":int(A.nnz),"spd_evidence":"bounded Cholesky" if m=="cg" and n<=512 else "user assumption: "+str(q.spd_provenance) if m=="cg" else "not required"},
                   {"kind":kind,"observed":True,"completeness":"complete" if m!="sparse-direct" else "not_applicable"},
                   termination="completed" if m=="sparse-direct" else "converged" if info==0 else "max_iterations" if info>0 else "breakdown",
                   acceptance="residual_accepted" if accepted else "rejected")
