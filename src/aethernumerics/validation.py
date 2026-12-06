"""Pure structural preflight shared by the public validator and numerical SDK.

Mathematical domain failures, singularity, and resource exhaustion still belong
to Result. This layer only diagnoses structurally incompatible declarations;
it performs no model evaluations, decompositions, or numerical backend calls.
"""
def structural_issues(p):
    q=p.inputs;k=p.kind;m=p.method.id;issues=[]
    def require(ok,path,message):
        if not ok:issues.append((path,message))
    def arity(expr,n,path):
        require(len(expr.variables)==n,path,"expression arity mismatch")
    if k in ("quadrature","derivative","scalar_root"):
        arity(q.function,1,"inputs.function.variables")
    if k=="scalar_root":
        if q.derivative:arity(q.derivative,1,"inputs.derivative.variables")
        if m in ("bisection","brent","safeguarded"):
            require(q.bracket is not None and q.bracket[0]<q.bracket[1],"inputs.bracket","ordered bracket required")
        elif m=="newton":
            require(q.initial is not None,"inputs.initial","initial guess required")
        if q.domain:require(q.domain[0]<=q.domain[1],"inputs.domain","ordered domain required")
    if k=="derivative" and q.domain:require(q.domain[0]<=q.domain[1],"inputs.domain","ordered domain required")
    if k=="vector_root":
        n=len(q.initial)
        require(len(q.functions)==n,"inputs.functions","square root system required")
        for i,s in enumerate(q.functions):
            arity(s,n,f"inputs.functions.{i}.variables")
            require(s.variables==q.functions[0].variables,f"inputs.functions.{i}.variables","ordered variables mismatch")
        for name in ("scales","variable_scales"):
            v=getattr(q,name)
            if v is not None:require(len(v)==n and all(x>0 for x in v),"inputs."+name,"positive scales matching dimension required")
    if k=="dense":
        rows,cols=len(q.matrix),len(q.matrix[0])
        if m in ("solve","eig","eigh","cholesky") or q.structure!="general":
            require(rows==cols,"inputs.matrix","square matrix required")
        if m in ("solve","least-squares"):
            require(q.rhs is not None,"inputs.rhs","right-hand side required")
        if q.rhs is not None:
            require(len(q.rhs)==rows,"inputs.rhs","right-hand side shape mismatch")
            if isinstance(q.rhs[0],(tuple,list)):
                require(all(len(row)==len(q.rhs[0]) for row in q.rhs),"inputs.rhs","ragged right-hand side")
    if k=="sparse":
        n,matrix_cols=q.shape
        require(n==matrix_cols and len(q.rhs)==n,"inputs.shape","square matrix and matching RHS required")
        require(n<=100000,"inputs.shape","sparse dimension cap")
        if q.rows is not None or q.columns is not None:
            ok=q.rows is not None and q.columns is not None
            require(ok,"inputs.rows","both COO index arrays required")
            if ok:
                require(not q.rowptr and not q.indices and len(q.rows)==len(q.columns)==len(q.data),"inputs.data","malformed COO representation")
                require(all(0<=i<n for i in q.rows) and all(0<=j<matrix_cols for j in q.columns),"inputs.rows","COO index out of range")
        else:
            require(len(q.rowptr)==n+1 and bool(q.rowptr) and q.rowptr[0]==0 and q.rowptr[-1]==len(q.indices)==len(q.data),"inputs.rowptr","malformed CSR lengths")
            require(all(a<=b for a,b in zip(q.rowptr,q.rowptr[1:])) and all(0<=j<matrix_cols for j in q.indices),"inputs.indices","malformed CSR indices")
    if k=="ivp":
        n=len(q.initial);variables=q.functions[0].variables if q.functions else ()
        require(len(q.functions)==n,"inputs.functions","RHS dimension mismatch")
        for i,s in enumerate(q.functions):
            arity(s,n+1,f"inputs.functions.{i}.variables")
            require(s.variables==variables,f"inputs.functions.{i}.variables","ordered state variables mismatch")
        a,b=q.t_span;direction=1 if b>=a else -1
        if q.sampling is not None:
            require(all(direction*(y-x)>0 for x,y in zip(q.sampling,q.sampling[1:])) and all(min(a,b)<=t<=max(a,b) for t in q.sampling),"inputs.sampling","sampling must be ordered within integration interval")
        if q.atol_vector is not None:require(len(q.atol_vector)==n and all(v>0 for v in q.atol_vector),"inputs.atol_vector","invalid atol vector")
        for i,event in enumerate(q.events):
            require(event.function.variables==variables,f"inputs.events.{i}.function.variables","event ordered state variables mismatch")
        if q.jacobian is not None:
            require(m in ("radau","bdf"),"inputs.jacobian","Jacobian supported for stiff methods only")
            require(len(q.jacobian)==n and all(len(row)==n for row in q.jacobian) and all(e.variables==variables for row in q.jacobian for e in row),"inputs.jacobian","Jacobian shape/arity mismatch")
        if q.jacobian_sparsity is not None:
            require(m in ("radau","bdf") and q.jacobian is None,"inputs.jacobian_sparsity","sparsity requires finite-difference stiff Jacobian")
            require(len(q.jacobian_sparsity)==n and all(len(row)==n for row in q.jacobian_sparsity),"inputs.jacobian_sparsity","Jacobian sparsity shape mismatch")
    if k=="poisson":arity(q.source,1,"inputs.source.variables")
    if k=="heat":arity(q.initial,1,"inputs.initial.variables")
    return issues

class StructuralError(ValueError):
    def __init__(self,issues):
        self.issues=tuple(issues)
        self.field_path=issues[0][0]
        super().__init__("; ".join(path+": "+message for path,message in issues))

def check_structure(p):
    issues=structural_issues(p)
    if issues:raise StructuralError(issues)
    return p
