"""Emit an observed, per-platform wheel hash lock and artifact inventory."""
import hashlib
import json
import platform
import sys
from pathlib import Path
from packaging.utils import parse_wheel_filename

root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
records=[];lines=[];names=set()
for f in sorted(root.glob("*.whl")):
    name,version,_,_=parse_wheel_filename(f.name)
    if name in names:raise ValueError("multiple wheels for "+name)
    names.add(name);sha=hashlib.sha256(f.read_bytes()).hexdigest()
    lines.append(f"{name}=={version} --hash=sha256:{sha}")
    records.append({"package":name,"version":str(version),"filename":f.name,"sha256":sha,"bytes":f.stat().st_size})
if "aethernumerics" not in names:raise ValueError("project wheel missing")
(out/"requirements.lock").write_text("\n".join(lines)+"\n",encoding="utf-8")
(out/"wheelhouse.json").write_text(json.dumps({"python":sys.version,"platform":platform.platform(),"wheels":records},indent=2),encoding="utf-8")
