"""Dense linear algebra; diagnostics evaluated on original arrays."""
import warnings
import numpy as np
from scipy import linalg
from ..sdk import register
from .common import arr,fail,outcome,infnorm,finite

def matrix_input(data):
    def decode(v):
        if hasattr(v,"re") and hasattr(v,"im"):return complex(v.re,v.im)
        if isinstance(v,dict):
            return complex(v["re"],v["im"])
        return v
    return np.asarray([[decode(x) for x in row] for row in data])

def rhs_input(data):
    def decode(v):
        if hasattr(v,"re") and hasattr(v,"im"):return complex(v.re,v.im)
        if isinstance(v,dict):return complex(v["re"],v["im"])
        return v
    if isinstance(data[0],(list,tuple)):
        return np.asarray([[decode(x) for x in row] for row in data])
    return np.asarray([decode(x) for x in data])

def check_structure(A,structure,t):
    if structure=="general":return
    if A.shape[0]!=A.shape[1]:fail("structure requires square matrix")
    adj=A.T if structure=="symmetric" else A.conj().T
    if not np.allclose(A,adj,atol=t.atol,rtol=t.rtol):fail("incorrect matrix structure")
    if structure=="spd":
        try:linalg.cholesky(A)
        except linalg.LinAlgError:fail("not positive definite")

def rank_info(A,rcond):
    s=linalg.svdvals(A);threshold=(max(A.shape)*np.finfo(float).eps if rcond is None else rcond)*s[0]
    rank=int(np.count_nonzero(s>threshold))
    ratio=float(s[0]/s[-1]) if s[-1]>0 else None
    if ratio is not None and not np.isfinite(ratio):ratio=None
    return {"singular_values":arr(s),"rank":rank,"rank_threshold":float(threshold),
            "condition_2":ratio,"condition_status":"finite" if ratio is not None else "unbounded_or_unrepresentable"}

def backward_error(A,x,b):
    # Evaluate each RHS independently. Scale to avoid an avoidable overflow in denominator.
    r=finite(b-A@x)
    an=float(np.linalg.norm(A,np.inf))
    if not np.isfinite(an):fail("matrix norm overflow")
    xs=x[:,None] if x.ndim==1 else x
    bs=b[:,None] if b.ndim==1 else b
    rs=r[:,None] if r.ndim==1 else r
    metrics=[]
    for j in range(xs.shape[1]):
        xn=infnorm(xs[:,j]);bn=infnorm(bs[:,j]);rn=infnorm(rs[:,j])
        scale=max(an,bn,1.)
        den=(an/scale)*xn+bn/scale
        eta=(rn/scale)/den if den and np.isfinite(den) else (0. if rn==0 and den==0 else None)
        metrics.append({"residual_inf":rn,"backward_error":eta,"rhs_inf":bn})
    return r,metrics

def relative_error(delta,original):
    den=float(linalg.norm(original))
    num=float(linalg.norm(delta))
    if not np.isfinite(num) or not np.isfinite(den):fail("norm overflow")
    return num/den if den else num

@register("dense","solve","least-squares","lu","qr","cholesky","svd","eig","eigh")
def dense(p,c):
    q=p.inputs;m=p.method.id;t=p.tolerances
    rows,cols=len(q.matrix),len(q.matrix[0])
    c.check(memory=(rows*cols+rows*rows+cols*cols)*64)
    A=finite(matrix_input(q.matrix))
    check_structure(A,q.structure,t)
    if m in ("solve","least-squares"):
        if q.rhs is None:fail("right-hand side required")
        if isinstance(q.rhs[0],(tuple,list)) and any(len(row)!=len(q.rhs[0]) for row in q.rhs):fail("ragged RHS")
        rhs_cols=len(q.rhs[0]) if isinstance(q.rhs[0],(tuple,list)) else 1
        c.check(memory=(rows*cols+rows*rows+cols*cols+(rows+cols)*rhs_cols*4)*64)
        b=finite(rhs_input(q.rhs))
        if b.ndim not in (1,2) or b.shape[0]!=rows:fail("right-hand side shape mismatch")
        if m=="solve" and rows!=cols:fail("square matrix required")
        diag=rank_info(A,q.rcond)
        if m=="solve":
            if diag["rank"]<cols:fail("numerically rank deficient","singular")
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always")
                try:x=linalg.solve(A,b,assume_a={"general":"gen","symmetric":"sym","hermitian":"her","spd":"pos"}[q.structure])
                except linalg.LinAlgError:fail("singular matrix","singular")
            r,metrics=backward_error(A,x,b)
            accepted=all(v["residual_inf"]<=t.residual_atol+t.residual_rtol*v["rhs_inf"] for v in metrics)
            diag.update({"rhs_metrics":metrics,"forward_accuracy_certified":False})
            return outcome({"matrix":arr(A),"rhs":arr(b),"solution":arr(x),"residual":arr(r)},diag,
                           acceptance="residual_accepted" if accepted else "rejected",warnings=[str(v.message) for v in w])
        x,_,rank,s=linalg.lstsq(A,b,cond=q.rcond if q.rcond is not None else max(A.shape)*np.finfo(float).eps,lapack_driver="gelsd")
        r,metrics=backward_error(A,x,b)
        normal=A.conj().T@r
        nr=infnorm(normal);scale=float(linalg.norm(A,1))*max(infnorm(b),infnorm(A@x))
        # Independently inspect nullspace projection (not a normal-equation solve).
        _,sv,Vh=linalg.svd(A,full_matrices=True)
        null=Vh[int(rank):,:]
        projection=infnorm(null@x) if len(null) else 0.
        accepted=nr<=t.residual_atol+t.residual_rtol*scale and projection<=t.residual_atol+t.residual_rtol*infnorm(x)
        diag.update({"rank":int(rank),"rhs_metrics":metrics,"normal_residual_inf":nr,"nullspace_projection_inf":projection,"minimum_norm":"SVD-based least squares"})
        return outcome({"matrix":arr(A),"rhs":arr(b),"solution":arr(x),"residual":arr(r)},diag,
                       acceptance="residual_accepted" if accepted else "rejected")
    if m=="lu":
        P,L,U=linalg.lu(A)
        reconstructed=P@L@U
        output={"P":arr(P),"L":arr(L),"U":arr(U)}
        diag={"convention":"A=P L U"}
    elif m=="qr":
        Q,R=linalg.qr(A,mode="economic")
        reconstructed=Q@R;output={"Q":arr(Q),"R":arr(R)}
        diag={"orthogonality_error":relative_error(Q.conj().T@Q-np.eye(Q.shape[1]),np.eye(Q.shape[1]))}
    elif m=="cholesky":
        check_structure(A,"spd",t)
        L=linalg.cholesky(A,lower=True)
        reconstructed=L@L.conj().T;output={"L":arr(L)};diag={"convention":"A=L L^H"}
    elif m=="svd":
        U,s,Vh=linalg.svd(A,full_matrices=False)
        reconstructed=(U*s)@Vh;output={"U":arr(U),"s":arr(s),"Vh":arr(Vh)}
        diag=rank_info(A,q.rcond)
        diag["orthogonality_error"]=max(relative_error(U.conj().T@U-np.eye(len(s)),np.eye(len(s))),
                                       relative_error(Vh@Vh.conj().T-np.eye(len(s)),np.eye(len(s))))
    else:
        if rows!=cols:fail("square matrix required")
        if m=="eigh":check_structure(A,"hermitian",t);vals,V=linalg.eigh(A)
        else:vals,V=linalg.eig(A)
        order=np.lexsort((np.imag(vals),np.real(vals)));vals=vals[order];V=V[:,order]
        # Normalize before products: huge finite matrices must not overflow the
        # residual denominator and falsely look exact.
        scale=max(infnorm(A),infnorm(vals),np.finfo(float).tiny)
        normalized=A/scale;lam=vals/scale;an=float(linalg.norm(normalized,2));errors=[]
        for val,v in zip(lam,V.T):
            vn=float(linalg.norm(v));num=float(linalg.norm(normalized@v-val*v));den=(an+abs(val))*vn
            errors.append(num/den if den else (0. if num==0 else None))
        comm=float(linalg.norm(normalized.conj().T@normalized-normalized@normalized.conj().T)) if m=="eig" else 0.
        unscaled=comm*scale*scale
        diag={"eigenpair_residuals":errors,"unique_vectors_claimed":False,"nonnormality_frobenius":float(unscaled) if np.isfinite(unscaled) else None,"scaled_nonnormality_frobenius":comm,"nonnormality_scale":float(scale)}
        if m=="eigh":diag["orthogonality_error"]=relative_error(V.conj().T@V-np.eye(cols),np.eye(cols))
        # Small individual eigenpair residuals do not imply a usable basis.
        # A conservative numerical conditioning guard is not a proof of
        # exact defectiveness or forward eigenvalue accuracy.
        sv=linalg.svdvals(V)
        cond=float(sv[0]/sv[-1]) if sv[-1]>0 else None
        if cond is not None and not np.isfinite(cond):cond=None
        limit=float(1/np.sqrt(np.finfo(float).eps))
        basis_ok=cond is not None and cond<=limit
        residual_ok=all(e is not None and e<=t.residual_atol+t.residual_rtol for e in errors) and diag.get("orthogonality_error",0.)<=t.residual_atol+t.residual_rtol
        diag.update({"eigenvector_condition_2":cond,"eigenvector_condition_limit":limit,
                     "eigenvector_condition_status":"finite" if cond is not None else "unbounded_or_unrepresentable",
                     "eigenvector_basis_accepted":bool(basis_ok and residual_ok),
                     "individual_eigenpair_residuals_accepted":bool(residual_ok),
                     "diagonalizability_certified":False})
        return outcome({"matrix":arr(A),"eigenvalues":arr(vals),"eigenvectors":arr(V)},diag,
                       acceptance="residual_accepted" if residual_ok and basis_ok else "candidate_only" if residual_ok else "rejected",
                       warnings=("Eigenvector basis numerically ill-conditioned; individual eigenpair residuals do not establish diagonalizability.",) if not basis_ok else ())
    error=relative_error(reconstructed-A,A);diag["reconstruction_error"]=error
    ok=error<=t.residual_atol+t.residual_rtol and diag.get("orthogonality_error",0.)<=t.residual_atol+t.residual_rtol
    return outcome({"matrix":arr(A),**output},diag,acceptance="residual_accepted" if ok else "rejected")
