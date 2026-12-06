"""Reusable binary64 snapshots for the sampled numerical method families.

The buffers are immutable Python bytes, not merely write-disabled ndarray
views whose original owner can change them. Portable Problem/Result JSON and
scientific digests remain the v1 contract.
"""
from dataclasses import dataclass
import json
import numpy as np
from .core import Problem,canonical

_KINDS={"sampled_quadrature":("nodes","values"),
        "interpolation":("nodes","values","queries"),
        "approximation":("nodes","values","queries")}

@dataclass(frozen=True,slots=True,init=False)
class PreparedArrayProblem:
    _metadata:bytes
    _scientific_metadata:bytes
    _vectors:tuple[tuple[str,bytes],...]
    _digest:str

    def __init__(self,problem):
        from .sdk import validate
        raw=problem.model_dump(mode="json",by_alias=True) if isinstance(problem,Problem) else dict(problem)
        if raw.get("kind") not in _KINDS:raise ValueError("prepared arrays require sampled quadrature, interpolation or approximation")
        fields=_KINDS[raw["kind"]]
        raw["inputs"]=dict(raw["inputs"])
        # NumPy input is opt-in here, never a new coercion rule for portable JSON.
        for key in fields:
            v=raw["inputs"].get(key)
            if isinstance(v,np.ndarray):
                if type(v) is not np.ndarray or v.ndim!=1 or v.dtype.kind!="f" or v.dtype.itemsize!=8 or not 1<=v.size<=100000:
                    raise ValueError("prepared NumPy vector must be an unmasked one-dimensional binary64 array of 1..100000 samples")
                b=v.astype("<f8",copy=False).tobytes(order="C")
                a=np.frombuffer(b,dtype="<f8")
                if not np.all(np.isfinite(a)):raise ValueError("nonfinite prepared vector")
                raw["inputs"][key]=a.tolist()
        p=validate(raw)
        vectors=tuple((key,np.asarray(getattr(p.inputs,key),dtype="<f8").tobytes(order="C")) for key in fields)
        normalized=p.model_dump(mode="json",by_alias=True,exclude_unset=True)
        science=p.model_dump(mode="json",by_alias=True,exclude={"title","render","id","revision"})
        # The old JSON hash is computed once, not replaced with a different hash.
        digest=p.digest()
        for key in fields:
            science["inputs"].pop(key)
            normalized["inputs"][key]=[0.,1.] if key!="queries" else [0.]
        object.__setattr__(self,"_metadata",canonical(normalized))
        object.__setattr__(self,"_scientific_metadata",canonical(science))
        object.__setattr__(self,"_vectors",vectors)
        object.__setattr__(self,"_digest",digest)

    @property
    def problem_digest(self):
        return self._digest

    @property
    def buffer_bytes(self):
        return sum(len(b) for _,b in self._vectors)

    def array(self,name):
        """Independent read-only ndarray view; no mutable backing store."""
        for key,b in self._vectors:
            if key==name:return np.frombuffer(b,dtype="<f8")
        raise KeyError(name)

    def _materialize(self):
        # The small metadata shell and binary snapshots were already validated
        # together. Reconstruct the legacy typed shape without reparsing values
        # through per-element validators. No mutable user objects are retained.
        p=Problem.model_validate(json.loads(self._metadata))
        arrays={key:np.frombuffer(b,dtype="<f8") for key,b in self._vectors}
        values={key:tuple(a.tolist()) for key,a in arrays.items()}
        return p.model_copy(update={"inputs":p.inputs.model_copy(update=values)}),arrays

    def to_problem(self):
        """Return a fresh compatible portable Problem."""
        return self._materialize()[0]

    def _verify_provenance(self,record):
        """Reconcile the Result's exact values with the verified input snapshot.

        Metadata uses the original canonical encoder. Vectors are compared
        bytewise, including signed zero; Python float equality alone is not
        adequate. This avoids repeating decimal formatting for reused inputs.
        Public Result imports still recompute the full original JSON digest.
        """
        raw=dict(record);inputs=dict(raw["inputs"])
        for key,b in self._vectors:
            v=inputs.pop(key)
            if not isinstance(v,(list,tuple)) or len(v)*8!=len(b) or not all(type(x) is float for x in v):
                raise ValueError("prepared provenance shape/type mismatch")
            if np.asarray(v,dtype="<f8").tobytes(order="C")!=b:
                raise ValueError("prepared provenance byte mismatch")
        raw["inputs"]=inputs
        if canonical(raw)!=self._scientific_metadata:raise ValueError("prepared provenance metadata mismatch")
        return self._digest

def prepare_arrays(problem):
    """Snapshot a sampled problem for repeated solves, preserving portable identity."""
    return PreparedArrayProblem(problem)
