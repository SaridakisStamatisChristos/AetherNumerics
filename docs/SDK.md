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
### Reuse validated binary arrays (sampled problems)

```python
import numpy as np
from aethernumerics import prepare_arrays, solve
x = np.linspace(0, 1, 100000)
p = prepare_arrays({
    "id": "sampled", "kind": "sampled_quadrature",
    "method": {"id": "trapezoid"},
    "inputs": {"nodes": x, "values": 2*x+1},
    "budget": {"max_iterations": 100000},
})
r = solve(p)
assert r.problem_digest == p.problem_digest
assert abs(r.outputs["value"] - 2) < 1e-12
```

Preparation is explicit and snapshots the input. The original arrays can subsequently be modified without changing the prepared problem. `p.array("nodes")` returns a read-only binary view and `p.to_problem()` reconstructs a portable typed problem. The same API supports interpolation and Chebyshev approximation. It does not change scientific hashes, recorded values or bundle format. Use a fresh prepared object for changed inputs.

For large sampled results, `result.export(path, compact=True)` stores eligible exact finite binary64 vectors by reference to the checked NPZ payload instead of repeating them in result JSON and provenance. `load_bundle(path)` reconstructs the full original record and checks both digests. The default v1 format remains unchanged. Compact v2 requires the new reader; use standalone v1 for older readers. Tabular CSV and binary NPZ remain separate verified representations.
