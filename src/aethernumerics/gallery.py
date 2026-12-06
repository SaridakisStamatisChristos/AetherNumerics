from importlib.resources import files
from .core import Problem

def gallery():
    return [Problem.model_validate_json(p.read_bytes()) for p in sorted(files("aethernumerics").joinpath("examples").iterdir(),key=lambda p:p.name) if p.name.endswith(".json")]

def template(name):
    name={"root-sqrt2":"R01"}.get(name,name)
    for p in gallery():
        if p.id==name:return p
    raise ValueError("unknown gallery id")
