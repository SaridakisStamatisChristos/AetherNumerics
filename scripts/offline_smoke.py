"""Run installed SDK with socket connection creation denied at Python boundary."""
import importlib.util
import socket
import sys
import tempfile
from pathlib import Path
from importlib.metadata import version

def deny(*args,**kwargs):raise RuntimeError("network access denied")
socket.create_connection=deny
socket.socket.connect=deny
socket.socket.connect_ex=deny
from aethernumerics import __version__,solve,load_bundle
from aethernumerics.gallery import template
assert __version__==version("aethernumerics")
assert "matplotlib.pyplot" not in sys.modules and "fastapi" not in sys.modules
if "--core-only" in sys.argv:assert importlib.util.find_spec("matplotlib") is None
with tempfile.TemporaryDirectory(prefix="numerical smoke path ") as tmp:
    r=solve(template("Q01"));p=r.export(Path(tmp)/"result bundle")
    assert load_bundle(p).problem_digest==r.problem_digest
    assert abs(r.outputs["value"]-1/3)<.001
print("Installed offline SDK smoke passed (Python socket connect denied)")
