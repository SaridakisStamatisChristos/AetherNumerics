"""Inventory actual installed distributions and their license evidence."""
import hashlib
import importlib.metadata as md
import json
from pathlib import Path
import platform
import sys
import datetime

out,sbom=map(Path,sys.argv[1:3])
records=[];components=[]
for d in sorted(md.distributions(),key=lambda d:(d.metadata.get("Name") or "").lower()):
    name=d.metadata.get("Name");version=d.version
    if not name:continue
    licenses=[]
    for f in d.files or []:
        parts=[p.lower() for p in f.parts]
        if ("licenses" in parts or any(p.startswith(("license","copying","notice")) for p in parts)) and d.locate_file(f).is_file():
            path=d.locate_file(f)
            if path.stat().st_size<=5*1024*1024:
                licenses.append({"path":str(f),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
    expr=d.metadata.get("License-Expression")
    text=d.metadata.get("License")
    classifiers=[x for x in d.metadata.get_all("Classifier",[]) if x.startswith("License ::")]
    records.append({"name":name,"version":version,"license_expression":expr,"license_metadata":text,
                    "license_classifiers":classifiers,"notice_files":licenses,"source":"https://pypi.org/project/"+name+"/"+version+"/",
                    "status":"metadata_present" if expr or text or classifiers or licenses else "requires_review"})
    c={"type":"library","name":name,"version":version,"purl":"pkg:pypi/"+name.lower().replace("_","-")+"@"+version}
    if expr:c["licenses"]=[{"expression":expr}]
    elif text:c["licenses"]=[{"license":{"name":text[:500]}}]
    components.append(c)
out.write_text(json.dumps({"platform":platform.platform(),"python":sys.version,"observed_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            "scope":"installed distribution metadata; legal compatibility and native library/font review remain separate",
                            "records":records},indent=2),encoding="utf-8")
sbom.write_text(json.dumps({"bomFormat":"CycloneDX","specVersion":"1.5","version":1,"components":components},indent=2),encoding="utf-8")
