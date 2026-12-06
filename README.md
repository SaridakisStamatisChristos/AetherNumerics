# AetherNumerics

**The numerical foundation of the Aether scientific ecosystem.**

Local-first • CPU-only • Python SDK + scientific workstation • Windows / Ubuntu targets

```mermaid
flowchart LR
  P[Typed numerical problem] --> V[Scientific validation]
  V --> S[NumPy / SciPy + transparent methods]
  S --> D[Independent diagnostics]
  D --> R[Immutable result bundle]
  R --> UI[Interactive scientific laboratory]
  R --> X[Portable Aether exchange]
  R --> A[SVG / PNG / recorded animation]
```

## Scientific laboratories

| Integration & approximation | Linear algebra | Dynamics |
|---|---|---|
| Trapezoid, Simpson, Gauss–Legendre, adaptive quadrature | Dense / complex systems, LU, QR, Cholesky, SVD | Euler, RK4, RK45, DOP853 |
| Linear, PCHIP, cubic, barycentric, Chebyshev | Rank, conditioning, least squares, eigenpairs | Radau, BDF, terminal events |
| Finite differences, scalar and vector roots | Sparse direct, CG, GMRES | 1D Poisson, heat, stability regions |

22 editable numerical experiments provide analytic fixtures, recorded solver diagnostics, linked scientific plots and portable data. The numerical core is usable independently of the browser and plotting dependencies.

The laboratory also supports checked NPZ/CSV input arrays, explicit trusted in-process callbacks, Runge/conditioning/derivative/heat refinement studies, and verified publication bundles. See [array contracts](docs/ARRAYS.md), [laboratories](docs/LABORATORIES.md), [publishing](docs/PUBLISHING.md), and [recovery](docs/RECOVERY.md).

## Quick start

```bash
python -m pip install ".[studio]"
aethernumerics serve --workspace workspace
```

Open **http://127.0.0.1:8777**. Or use the SDK:

```python
from aethernumerics import solve
from aethernumerics.gallery import template
r = solve(template("R01"))
print(r.outputs["root"], r.diagnostics)
r.export("results/root")
```

## Documentation

[Master handoff and G–L roadmap](docs/MASTER-HANDOFF.md) · [Scientific contracts](docs/CONTRACTS.md) · [Install](docs/INSTALL.md) · [SDK](docs/SDK.md) · [CLI](docs/CLI.md) · [Studio](docs/STUDIO.md) · [Exchange](docs/EXCHANGE.md) · [Benchmarks](benchmarks/README.md)

## Qualification

Development candidate **0.1.0**, not a qualified v1.0 release. Scientific termination is not a mathematical certificate. See [evidence ledger](evidence/ledger.json), [observed failures](evidence/failures.md), and native qualification workflows. Campaigns G–L remain reserved. No neighboring project is modified.