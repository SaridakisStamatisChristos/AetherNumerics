"""Build, lock and test installed wheels on the current native platform."""
import os
from pathlib import Path
import subprocess
import sys
import venv
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"qualification-artifacts";OUT.mkdir(exist_ok=True)
WORK=ROOT/"qualification work";WORK.mkdir(exist_ok=True)
def run(*args,cwd=ROOT,env=None):
    print("RUN",*[str(a) for a in args],flush=True)
    subprocess.run([str(a) for a in args],cwd=cwd,check=True,env=env)
def py(venv_dir):
    return venv_dir/("Scripts/python.exe" if os.name=="nt" else "bin/python")
def clean_venv(name):
    target=WORK/name
    if target.exists():shutil.rmtree(target)
    venv.EnvBuilder(with_pip=True).create(target)
    return py(target)
run(sys.executable,"-m","pip","install","build==1.2.2.post1")
run(sys.executable,"-m","build","--wheel","--outdir",WORK/"dist")
wheel=next((WORK/"dist").glob("aethernumerics-*.whl"))
wh=OUT/"wheelhouse";wh.mkdir(exist_ok=True)
run(sys.executable,"-m","pip","download","--only-binary=:all:","--dest",wh,str(wheel)+"[studio,test]")
run(sys.executable,ROOT/"scripts/lock_wheelhouse.py",wh,OUT)
core=clean_venv("core only")
run(core,"-m","pip","install","--no-index","--find-links",wh,"aethernumerics")
run(core,ROOT/"scripts/offline_smoke.py","--core-only",cwd=WORK)
run(core,ROOT/"scripts/dependency_audit.py",OUT/"core-dependencies.json",OUT/"core-sbom.json",cwd=WORK)
studio=clean_venv("studio offline")
run(studio,"-m","pip","install","--no-index","--find-links",wh,"--require-hashes","-r",OUT/"requirements.lock")
run(studio,ROOT/"scripts/offline_smoke.py",cwd=WORK)
run(studio,"-m","pytest","-q",ROOT/"tests","--ignore",ROOT/"tests/test_browser.py","--junitxml",OUT/"tests.xml",cwd=WORK)
run(studio,ROOT/"scripts/dependency_audit.py",OUT/"studio-dependencies.json",OUT/"studio-sbom.json",cwd=WORK)
run(studio,"-m","aethernumerics.cli","doctor","--json",cwd=WORK)
run(studio,"-m","aethernumerics.cli","new","--template","root-sqrt2","--out",WORK/"root project.json",cwd=WORK)
run(studio,"-m","aethernumerics.cli","solve",WORK/"root project.json","--out",OUT/"root-result",cwd=WORK)
for name in ("problem","result","experiment"):
    run(studio,"-m","aethernumerics.cli","schema",name,"--out",OUT/(name+"-v1.json"),cwd=WORK)
# Wheelhouse itself is an artifact; no dependency wheels are bundled into the application wheel.
print("Native clean-wheel and offline wheelhouse qualification completed.")
