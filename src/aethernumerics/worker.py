"""Single-process bounded numerical worker; entry point for studio subprocesses."""
import sys
from pathlib import Path
from .core import Problem
from .sdk import solve

def main():
    if len(sys.argv)==4 and sys.argv[1]=="--compare":
        from .experiments import ExperimentPlan,compare
        plan=ExperimentPlan.model_validate_json(Path(sys.argv[2]).read_bytes())
        compare(plan,out=sys.argv[3])
        return 0
    if len(sys.argv)!=3:raise SystemExit(2)
    problem=Problem.model_validate_json(Path(sys.argv[1]).read_bytes())
    solve(problem).export(sys.argv[2])
    return 0

if __name__=="__main__":raise SystemExit(main())
