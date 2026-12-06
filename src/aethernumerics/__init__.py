from .core import Problem, Budget, Tolerances, Result
from .sdk import solve, validate, capabilities
__version__ = "0.1.0"
__all__ = ["Problem", "Budget", "Tolerances", "Result", "solve", "validate", "capabilities"]

from .experiments import compare, ExperimentPlan
from .storage import load_bundle

def make_problem(kind,**kwargs):
    return Problem.model_validate({"kind":kind,**kwargs})

def render(result,spec,out):
    from .render import render as impl
    return impl(result,spec,out)

__all__ += ["make_problem","render","compare","ExperimentPlan","load_bundle"]

from .arrays import ArrayRef,load_project,read_array
from .trusted import TrustedProblem,trusted_problem
__all__ += ["ArrayRef","load_project","read_array","TrustedProblem","trusted_problem"]

from .prepared import PreparedArrayProblem,prepare_arrays
__all__ += ["PreparedArrayProblem","prepare_arrays"]
