import argparse
import json
import sys
from pathlib import Path
from .sdk import capabilities,solve,validate
from .core import Problem
from .storage import load_bundle

def main(argv=None):
    parser=argparse.ArgumentParser(prog="aethernumerics")
    sub=parser.add_subparsers(dest="command",required=True)
    doctor=sub.add_parser("doctor");doctor.add_argument("--json",action="store_true")
    for name in ("validate","solve"):
        cmd=sub.add_parser(name);cmd.add_argument("project")
        if name=="solve":cmd.add_argument("--out",required=True)
    inspect=sub.add_parser("inspect");inspect.add_argument("bundle")
    a=parser.parse_args(argv)
    try:
        if a.command=="doctor":
            print(json.dumps(capabilities(),indent=2));return 0
        if a.command=="inspect":
            print(load_bundle(a.bundle).model_dump_json(by_alias=True,indent=2));return 0
        p=validate(Problem.model_validate_json(Path(a.project).read_bytes()))
        if a.command=="validate":print(p.digest());return 0
        r=solve(p);r.export(a.out);print(r.model_dump_json(by_alias=True))
        return 0 if r.termination in ("completed","converged") and r.acceptance!="rejected" else 3
    except OSError as exc:print(str(exc),file=sys.stderr);return 6
    except ValueError as exc:print(str(exc),file=sys.stderr);return 2

if __name__=="__main__":
    raise SystemExit(main())
