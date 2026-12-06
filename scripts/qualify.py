"""Build, lock and test installed wheels on the current native platform."""
import os
from pathlib import Path
import subprocess
import sys
import venv
import json
import shutil
import zipfile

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
with zipfile.ZipFile(wheel) as z:
    metadata=next(name for name in z.namelist() if name.endswith(".dist-info/METADATA"))
    assert "License-Expression: Apache-2.0" in z.read(metadata).decode("utf-8")
    for filename in ("LICENSE","NOTICE"):
        member=next(name for name in z.namelist() if name.endswith(".dist-info/licenses/"+filename))
        assert z.read(member)==(ROOT/filename).read_bytes()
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
# Exercise the documented installed commands, not only editable checkout imports.
run(studio,"-m","aethernumerics.cli","gallery","list",cwd=WORK)
run(studio,"-m","aethernumerics.cli","validate",WORK/"root project.json",cwd=WORK)
plan=WORK/"small frames.json";plan.write_text(json.dumps({"frames":3,"fps":3,"width":640,"height":480}),encoding="utf-8")
run(studio,"-m","aethernumerics.cli","animate",OUT/"root-result","--plan",plan,"--out",OUT/"frames",cwd=WORK)
publication=WORK/"small publication.json";publication.write_text(json.dumps({"timeline":{"frames":3,"fps":3,"width":640,"height":480}}),encoding="utf-8")
run(studio,"-m","aethernumerics.cli","publish",OUT/"root-result","--plan",publication,"--out",OUT/"publication",cwd=WORK)
run(studio,"-m","aethernumerics.cli","lab","runge","--out",OUT/"runge.json",cwd=WORK)
# Installed CLI study, recovery and exit semantics.
plan=WORK/"comparison plan.json"
base={"id":"qualification","kind":"quadrature","method":{"id":"trapezoid"},"inputs":{"function":{"expr":"x*x"},"bounds":[0,1],"panels":8}}
plan.write_text(json.dumps({"base":base,"parameter":"panels","levels":[8,16,32],"reference":1/3}),encoding="utf-8")
run(studio,"-m","aethernumerics.cli","compare",plan,"--out",OUT/"study",cwd=WORK)
run(studio,"-m","aethernumerics.cli","compare",plan,"--out",OUT/"study","--resume",cwd=WORK)
run(studio,"-m","aethernumerics.cli","render-study",OUT/"study","--out",OUT/"convergence.svg",cwd=WORK)
run(studio,"-m","aethernumerics.cli","recover",OUT/"root-result",cwd=WORK)
for fmt in ("json","npz"):
    run(studio,"-m","aethernumerics.cli","export",OUT/"root-result","--format",fmt,"--out",OUT/("root."+fmt),cwd=WORK)
invalid=WORK/"invalid project.json";invalid.write_text("{}",encoding="utf-8")
assert subprocess.run([str(studio),"-m","aethernumerics.cli","validate",str(invalid)],cwd=WORK,capture_output=True).returncode==2
run(studio,"-m","aethernumerics.cli","new","--template","R02","--out",WORK/"pole.json",cwd=WORK)
assert subprocess.run([str(studio),"-m","aethernumerics.cli","solve",str(WORK/"pole.json"),"--out",str(OUT/"pole")],cwd=WORK,capture_output=True).returncode==3
# Venv removal must not remove user projects or result bundles.
shutil.rmtree(studio_dir)
assert not studio_dir.exists() and (WORK/"root project.json").is_file() and (OUT/"root-result"/"manifest.json").is_file()
# Wheelhouse itself is an artifact; no dependency wheels are bundled into the application wheel.
print("Native clean-wheel and offline wheelhouse qualification completed.")
