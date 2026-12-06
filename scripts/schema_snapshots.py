"""Generate/check the canonical public schemas; snapshots are wheel package data."""
import argparse
import json
from pathlib import Path
from aethernumerics.schemas import schema_for

KINDS=("problem","result","experiment","array","publication","exchange")
ROOT=Path(__file__).resolve().parents[1]/"src"/"aethernumerics"/"schema_data"

def snapshot(kind):
    return json.dumps(schema_for(kind),sort_keys=True,ensure_ascii=True,separators=(",",":"))+"\n"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--emit",action="store_true")
    args=parser.parse_args()
    if not args.check and not args.emit:ROOT.mkdir(parents=True,exist_ok=True)
    for k in KINDS:
        s=snapshot(k);path=ROOT/(k+"-v1.json")
        if args.emit:print("SCHEMA_SNAPSHOT "+k+" "+s.strip(),flush=True)
        elif args.check:
            if path.read_text(encoding="utf-8")!=s:raise ValueError("schema snapshot drift: "+k)
        else:path.write_text(s,encoding="utf-8",newline="\n")
    return 0

if __name__=="__main__":raise SystemExit(main())
