import pytest
from aethernumerics.core import Result

def test_failure_cannot_claim_verification():
    with pytest.raises(ValueError):
        Result(problem_digest="a",method="bisection",termination="failed",acceptance="verified_against_reference")

def test_result_identity_excludes_timing_not_data():
    r=Result(problem_digest="a",method="bisection",termination="completed",acceptance="estimate_only",outputs={"x":1.0},resources={"wall_seconds":1.0})
    s=Result.model_validate({**r.model_dump(),"resources":{"wall_seconds":2.0}})
    t=Result.model_validate({**r.model_dump(),"outputs":{"x":2.0}})
    assert r.scientific_digest()==s.scientific_digest()
    assert r.scientific_digest()!=t.scientific_digest()
