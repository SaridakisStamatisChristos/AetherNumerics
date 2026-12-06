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
studio_dir=WORK/"studio offline";studio=py(studio_dir)
if studio_dir.exists():shutil.rmtree(studio_dir)
env=os.environ|{"AETHER_VENV":str(studio_dir),"PYTHON":sys.executable}
if os.name=="nt":
    shell=shutil.which("pwsh") or shutil.which("powershell")
    run(shell,"-NoProfile","-ExecutionPolicy","Bypass","-File",ROOT/"scripts/install.ps1","-Wheelhouse",wh,"-Lockfile",OUT/"requirements.lock","-Python",sys.executable,cwd=WORK,env=env)
    run(shell,"-NoProfile","-ExecutionPolicy","Bypass","-File",ROOT/"scripts/numerics.ps1","doctor","--json",cwd=WORK,env=env)
else:
    run("bash",ROOT/"scripts/install.sh","--offline",wh,OUT/"requirements.lock",cwd=WORK,env=env)
    run("bash",ROOT/"scripts/numerics.sh","doctor","--json",cwd=WORK,env=env)
run(studio,"-m","pip","check",cwd=WORK)
run(studio,ROOT/"scripts/offline_smoke.py",cwd=WORK)
run(studio,"-m","pytest","-q",ROOT/"tests","--ignore",ROOT/"tests/test_browser.py","--junitxml",OUT/"tests.xml",cwd=WORK)
run(studio,ROOT/"scripts/dependency_audit.py",OUT/"studio-dependencies.json",OUT/"studio-sbom.json",cwd=WORK)
run(studio,"-m","aethernumerics.cli","doctor","--json",cwd=WORK)
run(studio,"-m","aethernumerics.cli","new","--template","root-sqrt2","--out",WORK/"root project.json",cwd=WORK)
run(studio,"-m","aethernumerics.cli","solve",WORK/"root project.json","--out",OUT/"root-result",cwd=WORK)
run(studio,"-m","aethernumerics.cli","inspect",OUT/"root-result",cwd=WORK)
run(studio,"-m","aethernumerics.cli","export",OUT/"root-result","--format","csv","--out",OUT/"root.csv",cwd=WORK)
run(studio,"-m","aethernumerics.cli","exchange","pack",OUT/"root-result","--out",OUT/"portable",cwd=WORK)
run(studio,"-m","aethernumerics.cli","exchange","verify",OUT/"portable",cwd=WORK)
run(studio,"-m","aethernumerics.cli","render",OUT/"root-result","--format","svg","--out",OUT/"root.svg",cwd=WORK)
for name in ("problem","result","experiment","array","publication"):
    run(studio,"-m","aethernumerics.cli","schema",name,"--out",OUT/(name+"-v1.json"),cwd=WORK)
missing= subprocess.run([str(studio),"-m","aethernumerics.cli","doctor","--require","video"],cwd=WORK,env=os.environ|{"PATH":""},capture_output=True)
assert missing.returncode==4,missing.stdout
# Wheelhouse itself is an artifact; no dependency wheels are bundled into the application wheel.
print("Native clean-wheel and offline wheelhouse qualification completed.")
