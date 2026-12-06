"""Immutable scientific inputs, budget accounting, and finite result serialization."""
from __future__ import annotations
import hashlib
import json
import math
import time
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, StrictBool, BeforeValidator, WrapValidator, ValidationInfo, field_validator, model_validator

class FrozenDict(dict):
    def _immutable(self,*args,**kwargs):raise TypeError("immutable scientific record")
    __setitem__=__delitem__=clear=pop=popitem=setdefault=update=__ior__=_immutable
    def __deepcopy__(self,memo):return self

class FrozenList(list):
    def _immutable(self,*args,**kwargs):raise TypeError("immutable scientific record")
    __setitem__=__delitem__=append=clear=extend=insert=pop=remove=reverse=sort=__iadd__=__imul__=_immutable
    def __deepcopy__(self,memo):return self

def freeze(v):
    if isinstance(v,dict):return FrozenDict({k:freeze(x) for k,x in v.items()})
    if isinstance(v,(list,tuple)):
        # A flat vector of exact immutable floats needs no per-element recursion.
        if len(v)>=64 and all(type(x) is float for x in v):
            return FrozenList(v) if isinstance(v,list) else v
        return FrozenList(freeze(x) for x in v) if isinstance(v,list) else tuple(freeze(x) for x in v)
    return v

class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True, allow_inf_nan=False)
    @model_validator(mode="after")
    def deep_freeze(self):
        for name in type(self).model_fields:
            object.__setattr__(self,name,freeze(getattr(self,name)))
        return self

def number(v):
    if type(v) not in (int, float) or (type(v) is int and abs(v)>2**53):
        raise ValueError("expected representable real number")
    if not math.isfinite(v):
        raise ValueError("nonfinite number")
    return float(v)

Real = Annotated[float, BeforeValidator(number)]
Count = Annotated[StrictInt, Field(ge=1, le=10_000_000)]
Slug = Annotated[StrictStr, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}$")]
def _vector_fast(v,handler):
    # Preserve the scalar contract. Mixed input follows the existing validator.
    if type(v) in (list,tuple) and 64<=len(v)<=100_000 and all(type(x) is float and math.isfinite(x) for x in v):
        return tuple(v)
    return handler(v)

Vector = Annotated[tuple[Real, ...], Field(min_length=1,max_length=100_000),WrapValidator(_vector_fast)]
Matrix = Annotated[tuple[Vector, ...], Field(min_length=1,max_length=2048)]

class Budget(Contract):
    max_evaluations: Count = 100000
    max_iterations: Count = 10000
    max_memory_bytes: Annotated[StrictInt,Field(ge=1024,le=2**31)] = 268435456
    wall_seconds: Annotated[Real,Field(gt=0,le=3600)] = 30

class Tolerances(Contract):
    x_atol: Annotated[Real,Field(ge=0)] = 1e-10
    x_rtol: Annotated[Real,Field(ge=0)] = 1e-10
    residual_atol: Annotated[Real,Field(ge=0)] = 1e-9
    residual_rtol: Annotated[Real,Field(ge=0)] = 1e-9
    atol: Annotated[Real,Field(gt=0)] = 1e-10
    rtol: Annotated[Real,Field(gt=0)] = 1e-8

class Expression(Contract):
    expr: Annotated[StrictStr,Field(min_length=1,max_length=1024)]
    variables: tuple[StrictStr,...] = ("x",)
    parameters: dict[StrictStr,Real] = Field(default_factory=dict)
    @model_validator(mode="after")
    def names(self):
        names = (*self.variables,*self.parameters)
        if len(set(names))!=len(names) or any(not n.isidentifier() or n.startswith("_") for n in names):
            raise ValueError("invalid or duplicate variable/parameter")
        return self

class Quadrature(Contract):
    function: Expression
    bounds: tuple[Real,Real]
    panels: Annotated[Count,Field(le=100000)] = 32
    breakpoints: tuple[Real,...] = ()

class Sampled(Contract):
    nodes: Vector
    values: Vector
    @model_validator(mode="after")
    def knots(self):
        if len(self.nodes)!=len(self.values) or len(self.nodes)<2 or any(a>=b for a,b in zip(self.nodes,self.nodes[1:])):
            raise ValueError("need matching, strictly increasing knots")
        return self

class Interpolation(Sampled):
    queries: Vector
    extrapolate: StrictBool = False
    boundary: Literal["natural","not-a-knot","clamped","periodic"] = "natural"
    endpoint_slopes: tuple[Real,Real] | None = None

class Approximation(Sampled):
    queries: Vector
    degree: Annotated[StrictInt,Field(ge=0,le=64)] = 4

class Derivative(Contract):
    function: Expression
    point: Real
    step: Annotated[Real,Field(gt=0)]
    domain: tuple[Real,Real] | None = None
    smooth_assumption: StrictBool = False

class ScalarRoot(Contract):
    function: Expression
    bracket: tuple[Real,Real] | None = None
    initial: Real | None = None
    derivative: Expression | None = None
    assumptions: tuple[StrictStr,...] = ()
    domain: tuple[Real,Real] | None = None

class VectorRoot(Contract):
    functions: tuple[Expression,...]
    initial: Vector
    scales: Vector | None = None
    variable_scales: Vector | None = None

class ComplexValue(Contract):
    re: Real
    im: Real

Numeric = Real | ComplexValue
NumericVector = Annotated[tuple[Numeric,...],Field(min_length=1,max_length=100000)]
NumericMatrix = Annotated[tuple[NumericVector,...],Field(min_length=1,max_length=2048)]

class Dense(Contract):
    matrix: NumericMatrix
    rhs: NumericVector | NumericMatrix | None = None
    structure: Literal["general","symmetric","hermitian","spd"] = "general"
    rcond: Annotated[Real,Field(ge=0,le=1)] | None = None
    @model_validator(mode="after")
    def shape(self):
        if any(len(row)!=len(self.matrix[0]) for row in self.matrix):
            raise ValueError("ragged matrix")
        if len(self.matrix)*len(self.matrix[0])>1_000_000:
            raise ValueError("matrix size cap")
        return self

class Sparse(Contract):
    shape: tuple[Count,Count]
    rowptr: Annotated[tuple[StrictInt,...],Field(max_length=100001)] = ()
    indices: Annotated[tuple[StrictInt,...],Field(max_length=1000000)] = ()
    data: Annotated[tuple[Real,...],Field(max_length=1000000)]
    rows: Annotated[tuple[StrictInt,...],Field(max_length=1000000)] | None = None
    columns: Annotated[tuple[StrictInt,...],Field(max_length=1000000)] | None = None
    rhs: Vector
    structure: Literal["general","spd"] = "general"
    spd_provenance: StrictStr | None = None

class Event(Contract):
    function: Expression
    direction: Literal[-1,0,1] = 0
    terminal: StrictBool = False

class IVP(Contract):
    functions: tuple[Expression,...]
    initial: Vector
    t_span: tuple[Real,Real]
    step: Annotated[Real,Field(gt=0)] = .01
    sampling: Vector | None = None
    events: tuple[Event,...] = ()
    max_step: Annotated[Real,Field(gt=0)] = .1
    atol_vector: Vector | None = None
    jacobian: tuple[tuple[Expression,...],...] | None = None
    jacobian_sparsity: tuple[tuple[StrictBool,...],...] | None = None
    test_lambda: Real | None = None
    stability_guard: StrictBool = False

class Poisson(Contract):
    source: Expression
    length: Annotated[Real,Field(gt=0)] = 1.
    panels: Annotated[StrictInt,Field(ge=2,le=100000)] = 32
    boundary: tuple[Real,Real] = (0.,0.)

class Heat(Contract):
    initial: Expression
    length: Annotated[Real,Field(gt=0)] = 1.
    panels: Annotated[StrictInt,Field(ge=2,le=100000)] = 32
    diffusivity: Annotated[Real,Field(gt=0)] = 1.
    step: Annotated[Real,Field(gt=0)] = .0001
    final_time: Annotated[Real,Field(ge=0)] = .01
    guarded: StrictBool = True
    sampling_stride: Annotated[StrictInt,Field(ge=1,le=100000)] = 1

class Stability(Contract):
    real: tuple[Real,Real] = (-4.,2.)
    imag: tuple[Real,Real] = (-4.,4.)
    points: Annotated[StrictInt,Field(ge=2,le=512)] = 101

INPUTS = {"quadrature":Quadrature,"sampled_quadrature":Sampled,"interpolation":Interpolation,
          "approximation":Approximation,"derivative":Derivative,"scalar_root":ScalarRoot,
          "vector_root":VectorRoot,"dense":Dense,"sparse":Sparse,"ivp":IVP,
          "poisson":Poisson,"heat":Heat,"stability":Stability}

class Method(Contract):
    id: Slug
    options: dict = Field(default_factory=dict)
    @field_validator("options")
    @classmethod
    def empty(cls,v):
        if v:
            raise ValueError("method options must be expressed in typed inputs")
        return v

class Reference(Contract):
    kind: Literal["builtin","analytic"]
    id: Slug
    variant: dict[StrictStr,Real | StrictStr] = Field(default_factory=dict)

class Problem(Contract):
    schema_: Literal["numerics.problem/v1"] = Field("numerics.problem/v1",alias="schema")
    id: Slug
    revision: Annotated[StrictInt,Field(ge=1)] = 1
    kind: Literal["quadrature","sampled_quadrature","interpolation","approximation","derivative","scalar_root","vector_root","dense","sparse","ivp","poisson","heat","stability"]
    title: StrictStr = ""
    inputs: Quadrature | Sampled | Interpolation | Approximation | Derivative | ScalarRoot | VectorRoot | Dense | Sparse | IVP | Poisson | Heat | Stability
    method: Method
    tolerances: Tolerances = Field(default_factory=Tolerances)
    budget: Budget = Field(default_factory=Budget)
    reference: Reference | None = None
    units: dict[StrictStr,StrictStr] = Field(default_factory=dict)
    provenance: tuple[dict,...] = ()
    render: dict = Field(default_factory=dict)
    @model_validator(mode="before")
    @classmethod
    def tag(cls,data):
        if isinstance(data,dict):
            data=dict(data)
            kind=data.get("kind")
            if kind in INPUTS:
                data["inputs"]=INPUTS[kind].model_validate(data.get("inputs"))
        return data
    @model_validator(mode="after")
    def check_kind(self):
        if type(self.inputs) is not INPUTS[self.kind]:
            raise ValueError("input kind mismatch")
        check_json(self.model_dump(mode="json",by_alias=True))
        return self
    def presentation_digest(self):
        return hashlib.sha256(canonical({"id":self.id,"revision":self.revision,"title":self.title,"render":self.render})).hexdigest()
    def digest(self):
        data=self.model_dump(mode="json",by_alias=True,exclude={"title","render","id","revision"})
        return hashlib.sha256(canonical(data)).hexdigest()

def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=False).encode("utf-8")

def check_json(data):
    """Check finite JSON without formatting every binary64 value into text.

    The canonical byte representation is unchanged at actual hash/export
    boundaries. Exotic values use the original encoder as a compatibility
    fallback; this is not a coercion or a permissive alternate JSON codec.
    """
    t=type(data)
    if data is None or t is bool:return
    if t is float:
        if not math.isfinite(data):raise ValueError("nonfinite JSON number")
        return
    if t is int:
        if data.bit_length()>1024:canonical(data)
        return
    if t is str:
        data.encode("utf-8");return
    if isinstance(data,dict):
        if not all(type(k) is str for k in data):
            canonical(data);return
        for k,v in data.items():
            k.encode("utf-8");check_json(v)
        return
    if isinstance(data,(list,tuple)):
        if len(data)>=64 and all(type(x) is float for x in data):
            if not all(map(math.isfinite,data)):raise ValueError("nonfinite JSON number")
            return
        for v in data:check_json(v)
        return
    canonical(data)

_DERIVE_PROBLEM_DIGEST=object()

class Result(Contract):
    schema_: Literal["numerics.result/v1"] = Field("numerics.result/v1",alias="schema")
    problem_digest: StrictStr
    run_id: StrictStr | None = None
    started_utc: StrictStr | None = None
    finished_utc: StrictStr | None = None
    method: StrictStr
    termination: Literal["completed","converged","max_iterations","budget_exhausted","invalid_domain","singular","breakdown","unsupported","cancelled","failed"]
    acceptance: Literal["verified_against_reference","residual_accepted","estimate_only","candidate_only","rejected","not_applicable"]
    outputs: dict = Field(default_factory=dict)
    diagnostics: dict = Field(default_factory=dict)
    trace: dict = Field(default_factory=dict)
    resources: dict = Field(default_factory=dict)
    provenance: dict = Field(default_factory=dict)
    warnings: tuple[str,...] = ()
    limitations: tuple[str,...] = ()
    @model_validator(mode="after")
    def validate_result(self,info:ValidationInfo):
        if self.termination not in ("completed","converged") and self.acceptance not in ("rejected","candidate_only","not_applicable"):
            raise ValueError("unsuccessful termination cannot claim accepted evidence")
        if "scientific_problem" in self.provenance:
            proof=info.context.get(_DERIVE_PROBLEM_DIGEST) if isinstance(info.context,dict) else None
            from .prepared import PreparedArrayProblem
            actual=proof._verify_provenance(self.provenance["scientific_problem"]) if type(proof) is PreparedArrayProblem else hashlib.sha256(canonical(self.provenance["scientific_problem"])).hexdigest()
            if (proof is True or type(proof) is PreparedArrayProblem) and self.problem_digest=="":
                # The SDK requests derivation, never bypasses the hash check.
                object.__setattr__(self,"problem_digest",actual)
            elif actual!=self.problem_digest:
                raise ValueError("scientific problem provenance does not match digest")
        check_json(self.model_dump(mode="json",by_alias=True))
        return self
    def scientific_digest(self):
        data=self.model_dump(mode="json",by_alias=True,exclude={"resources","run_id","started_utc","finished_utc"})
        data["provenance"].pop("presentation_digest",None)
        return hashlib.sha256(canonical(data)).hexdigest()
    def export(self,path,*,compact=False):
        from .storage import export_bundle
        return export_bundle(self,path,compact=compact)

class Stop(Exception):
    def __init__(self,status,message,partial=None):
        super().__init__(message)
        self.status=status
        self.partial=partial or {}

class Counter:
    def __init__(self,budget,cancel=None,progress=None):
        self.budget=budget
        self.cancel=cancel
        self.progress=progress
        self.start=time.monotonic()
        self.evaluations=0
        self.iterations=0
        self.peak_estimated_bytes=0
        self.backend_calls=0
        self.last_progress=0.
    def check(self, evaluations=0, iterations=0, memory=0):
        if self.cancel and self.cancel():
            raise Stop("cancelled","cancel requested")
        elapsed=time.monotonic()-self.start
        if (elapsed>self.budget.wall_seconds or self.evaluations+evaluations>self.budget.max_evaluations
            or self.iterations+iterations>self.budget.max_iterations or memory>self.budget.max_memory_bytes):
            checks=(("wall_seconds",elapsed,self.budget.wall_seconds),
                    ("max_evaluations",self.evaluations+evaluations,self.budget.max_evaluations),
                    ("max_iterations",self.iterations+iterations,self.budget.max_iterations),
                    ("max_memory_bytes",memory,self.budget.max_memory_bytes))
            exceeded=[{"limit":name,"required":needed,"allowed":limit} for name,needed,limit in checks if needed>limit]
            message="; ".join(f"{e['limit']} exceeded: required {e['required']}, allowed {e['allowed']}" for e in exceeded)
            raise Stop("budget_exhausted",message,{"diagnostics":{"budget_exceeded":exceeded}})
        self.peak_estimated_bytes=max(self.peak_estimated_bytes,memory)
        self.evaluations+=evaluations
        self.iterations+=iterations
        if self.progress:
            now=time.monotonic()
            if now-self.last_progress>=.1:
                self.progress(self.report())
                self.last_progress=now
    def backend_checkpoint(self):
        # Conservative call bound when a backend does not expose iteration events.
        if self.backend_calls>=self.budget.max_iterations:
            limit=self.budget.max_iterations;needed=self.backend_calls+1
            raise Stop("budget_exhausted",f"max_iterations (backend observation calls) exceeded: required {needed}, allowed {limit}",{"diagnostics":{"budget_exceeded":[{"limit":"max_iterations","scope":"backend_observation_calls","required":needed,"allowed":limit}]}})
        self.backend_calls+=1;self.check()
    def report(self):
        from .memory import peak_rss_bytes
        return {"backend_observation_calls":self.backend_calls,"process_peak_rss_bytes":peak_rss_bytes(),"rss_scope":"process lifetime peak; not incremental or hard limit","evaluations":self.evaluations,"iterations":self.iterations,"wall_seconds":time.monotonic()-self.start,
                "memory_limit":"preflight estimate only","peak_estimated_bytes":self.peak_estimated_bytes}
