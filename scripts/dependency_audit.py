"""Inventory actual installed distributions and their license evidence."""
import hashlib
import importlib.metadata as md
import json
from pathlib import Path
import platform
import sys
import datetime
import zipfile
import re
def canonicalize_name(name):return re.sub(r"[-_.]+","-",name).lower()

out,sbom=map(Path,sys.argv[1:3])
records=[];components=[]
wheel_index=out.parent/"wheelhouse.json"
wheels={canonicalize_name(w["package"]):w for w in json.loads(wheel_index.read_bytes())["wheels"]} if wheel_index.exists() else {}
notices=zipfile.ZipFile(out.with_name(out.stem+"-notices.zip"),"w",compression=zipfile.ZIP_DEFLATED)
for d in sorted(md.distributions(),key=lambda d:(d.metadata.get("Name") or "").lower()):
    name=d.metadata.get("Name");version=d.version
    if not name:continue
    licenses=[];native_assets=[]
    for f in d.files or []:
        parts=[p.lower() for p in f.parts]
        path=d.locate_file(f)
        if path.is_file() and (path.suffix.lower() in (".dll",".so",".pyd",".dylib",".ttf",".otf",".woff",".woff2") or ".so." in path.name):
            native_assets.append({"path":str(f),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size})
        if ("licenses" in parts or any(p.startswith(("license","copying","notice")) for p in parts)) and path.is_file():
            path=d.locate_file(f)
            if path.stat().st_size<=5*1024*1024:
                content=path.read_bytes()
                archive_name=canonicalize_name(name)+"/"+str(len(licenses))+"-"+re.sub(r"[^a-zA-Z0-9._-]","_",path.name)
                notices.writestr(archive_name,content)
                licenses.append({"path":str(f),"archive_member":archive_name,"sha256":hashlib.sha256(content).hexdigest()})
    expr=d.metadata.get("License-Expression")
    text=d.metadata.get("License")
    classifiers=[x for x in d.metadata.get_all("Classifier",[]) if x.startswith("License ::")]
    records.append({"name":name,"version":version,"license_expression":expr,"license_metadata":text,
                    "license_classifiers":classifiers,"notice_files":licenses,"native_and_font_assets":native_assets,"wheel":wheels.get(canonicalize_name(name)),"source":"https://pypi.org/project/"+name+"/"+version+"/",
                    "status":"metadata_present" if expr or text or classifiers or licenses else "requires_review"})
    c={"type":"library","name":name,"version":version,"purl":"pkg:pypi/"+name.lower().replace("_","-")+"@"+version}
    if expr:c["licenses"]=[{"expression":expr}]
    elif text:c["licenses"]=[{"license":{"name":text[:500]}}]
    components.append(c)
notices.close()
out.write_text(json.dumps({"platform":platform.platform(),"python":sys.version,"observed_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            "scope":"installed distribution metadata; legal compatibility and native library/font review remain separate",
                            "records":records},indent=2),encoding="utf-8")
sbom.write_text(json.dumps({"bomFormat":"CycloneDX","specVersion":"1.5","version":1,"components":components},indent=2),encoding="utf-8")
