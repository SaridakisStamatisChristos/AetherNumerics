"""Bind actual qualification artifacts to exact checkout and source bytes."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime,timezone

out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1]
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def git(*args):
    return subprocess.check_output(["git","-C",str(root),*args])
files=[x.decode("utf-8") for x in git("ls-files","-z").split(b"\0") if x]
sources={p:sha(root/p) for p in sorted(files) if (root/p).is_file()}
artifacts={str(p.relative_to(out)).replace("\\","/"):{"sha256":sha(p),"bytes":p.stat().st_size}
           for p in sorted(out.rglob("*")) if p.is_file() and p.name!="evidence-manifest.json"}
(out/"evidence-manifest.json").write_text(json.dumps({"schema":"numerics.qualification-manifest/v1",
    "commit":git("rev-parse","HEAD").decode().strip(),"observed_utc":datetime.now(timezone.utc).isoformat(),
    "source_sha256":sources,"artifacts":artifacts},indent=2),encoding="utf-8")
