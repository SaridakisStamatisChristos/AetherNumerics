# Python SDK

```python
from aethernumerics import solve, compare, load_bundle
from aethernumerics.gallery import template

p = template("Q01")
r = solve(p)
print(r.outputs["value"], r.diagnostics, r.termination, r.acceptance)
r.export("results/q01")
assert load_bundle("results/q01").problem_digest == p.digest()
study = compare({"base":p, "parameter":"panels", "levels":[8,16,32], "reference":1/3})
print(study["slope"])
```

All portable problem expressions use the restricted mathematical grammar. Scientific termination is not a certificate. See the master handoff and CONTRACTS for precise assumptions. Core import does not load a plotting engine or web server.