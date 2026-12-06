"""Explicit online preparation of a matching, hashed, binary-only wheelhouse."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--test",action="store_true",help="include qualification extras")
    a=parser.parse_args()
    if sys.version_info[:2] not in ((3,11),(3,12)):raise SystemExit("Use supported Python 3.11 or 3.12")
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    wheels=out/"wheelhouse";wheels.mkdir()
    with tempfile.TemporaryDirectory(prefix="numerics-build-") as tmp:
        subprocess.run([sys.executable,"-m","build","--wheel","--outdir",tmp],cwd=ROOT,check=True)
        wheel,=Path(tmp).glob("aethernumerics-*.whl")
        extras="[studio,test]" if a.test else "[studio]"
        subprocess.run([sys.executable,"-m","pip","download","--only-binary=:all:","--dest",str(wheels),str(wheel)+extras],check=True)
    subprocess.run([sys.executable,str(ROOT/"scripts"/"lock_wheelhouse.py"),str(wheels),str(out)],check=True)
    print("Prepared exact native wheels and hash lock:",out)
if __name__=="__main__":main()
