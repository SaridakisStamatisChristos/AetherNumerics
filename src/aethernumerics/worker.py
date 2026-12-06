"""Single-process bounded numerical worker; entry point for studio subprocesses."""
import sys
from pathlib import Path
from .core import Problem
from .sdk import solve

def main():
    if len(sys.argv)==5 and sys.argv[1] in ("--publish","--publish-study"):
        from .publishing import PublicationPlan,publish,study_result
        from .storage import load_bundle
        from .experiments import write_atomic
        source=Path(sys.argv[2]);config=Path(sys.argv[3]);out=Path(sys.argv[4])
        p=PublicationPlan.model_validate_json(config.read_bytes())
        r=study_result(source) if sys.argv[1]=="--publish-study" else load_bundle(source)
        publish(r,out,p,progress=lambda state:write_atomic(config.parent/"progress.json",state))
        return 0
    if len(sys.argv)==4 and sys.argv[1]=="--compare":
        from .experiments import ExperimentPlan,compare
        plan=ExperimentPlan.model_validate_json(Path(sys.argv[2]).read_bytes())
        compare(plan,out=sys.argv[3])
        return 0
    if len(sys.argv)!=3:raise SystemExit(2)
    problem=Problem.model_validate_json(Path(sys.argv[1]).read_bytes())
    from .experiments import write_atomic
    import time
    last=0.
    def progress(state):
        nonlocal last
        now=time.monotonic()
        if now-last>=.2:
            write_atomic(Path(sys.argv[1]).parent/"progress.json",state)
            last=now
    solve(problem,progress=progress).export(sys.argv[2])
    return 0

if __name__=="__main__":raise SystemExit(main())
