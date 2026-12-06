<p align="center"><img src="docs/assets/banner.svg" alt="AetherNumerics" width="100%"></p>

<p align="center">
  <a href="LICENSE"><img alt="Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <img alt="NumPy SciPy" src="https://img.shields.io/badge/numerical%20core-NumPy%20%2F%20SciPy-2196a3">
  <img alt="Offline first" src="https://img.shields.io/badge/runtime-local%20%2F%20offline-15803d">
</p>

**AetherNumerics** is a local-first numerical-analysis workstation and reusable scientific SDK. It makes the numerical problem, solver, diagnostics and recorded evidence inspectable instead of presenting a black-box answer.

> Development candidate 0.1.0. The original A–F specification is the acceptance authority; G–L remain reserved. See the [evidence ledger](evidence/ledger.json) for exact evidence and residual qualification gaps.

## Scientific architecture

![Data flow from typed problem to solver diagnostics and scientific evidence](docs/assets/architecture.svg)

## Scientific laboratories

![Analytic illustrations of six supported numerical problem families](docs/assets/laboratories.svg)

| Integration & approximation | Linear algebra | Dynamics |
|---|---|---|
| Trapezoid, Simpson, Gauss–Legendre, adaptive quadrature | Dense / complex systems, LU, QR, Cholesky, SVD | Euler, RK4, RK45, DOP853 |
| Linear, PCHIP, cubic, barycentric, Chebyshev | Rank, conditioning, least squares, eigenpairs | Radau, BDF, terminal events |
| Finite differences, scalar and vector roots | Sparse direct, CG, GMRES | 1D Poisson, heat, stability regions |

22 editable numerical experiments provide analytic fixtures, recorded solver diagnostics, linked scientific plots and portable data. The numerical core is usable independently of the browser and plotting dependencies.

The laboratory also supports checked NPZ/CSV input arrays, explicit trusted in-process callbacks, Runge/conditioning/derivative/heat refinement studies, and verified publication bundles. See [array contracts](docs/ARRAYS.md), [laboratories](docs/LABORATORIES.md), [publishing](docs/PUBLISHING.md), and [recovery](docs/RECOVERY.md).

## Measured performance and compact evidence

![Measured F6 latency and F7 bundle sizes](docs/assets/performance.svg)

The F6 same-host paired benchmark on 100,000 sampled trapezoid points measured **173.67 ms** for the standard SDK (3.78× faster than baseline) and **90.52 ms** for repeated prepared binary solves (7.22× faster against the corresponding typed baseline). All compared scientific digests matched. Binary timing excludes one-time preparation. The separate F7 native benchmark measured 282.70 ms for the standard SDK, above the original 250 ms target; these are distinct benchmark runs, not guaranteed machine-independent latencies.

F7 compact persistence reduced the measured full result JSON from 9,860,149 to 2,003 bytes and the complete checked bundle from 28,192,883 to 18,334,737 bytes (35.0% smaller). Eligible float64 vectors are linked to existing checked NPZ arrays, not discarded. Loading reconstructs the original scientific record and verifies its hashes, masks, metadata and CSV. Default v1 bundles remain unchanged; compact v2 requires the updated reader.

[Paired benchmark evidence](https://github.com/SaridakisStamatisChristos/AetherNumerics/actions/runs/47640622930) · [F7 native evidence](https://github.com/SaridakisStamatisChristos/AetherNumerics/actions/runs/47644735519) · [Performance architecture](docs/F6-PERFORMANCE.md) · [Independent review repairs](docs/F7-INDEPENDENT-REVIEW.md)

## Quick start

Python 3.11 or 3.12 recommended. No account, external model, GPU or cloud service is needed. The numerical core does not require the studio extras.

```bash
python -m venv .venv
# Activate .venv using the command appropriate to your shell.
python -m pip install ".[studio]"
aethernumerics doctor --json
aethernumerics serve --workspace workspace
```

Open **http://127.0.0.1:8777** for the editable local studio. For native offline installation use the [wheelhouse and installer instructions](docs/INSTALL.md). MP4 encoding needs separately installed FFmpeg and ffprobe; PNG and SVG do not.

### SDK and reproducible evidence

```python
from aethernumerics import solve
from aethernumerics.gallery import template

result = solve(template("R01"))
print(result.termination, result.acceptance)
print(result.outputs["root"], result.diagnostics)
result.export("results/root")
```

### Reusable binary64 inputs and compact persistence

```python
import numpy as np
from aethernumerics import prepare_arrays, solve, load_bundle

x = np.linspace(0, 1, 100000)
problem = prepare_arrays({
    "id": "sampled",
    "kind": "sampled_quadrature",
    "method": {"id": "trapezoid"},
    "inputs": {"nodes": x, "values": 2*x + 1},
    "budget": {"max_iterations": 100000},
})
result = solve(problem)
result.export("results/sampled-compact", compact=True)
assert load_bundle("results/sampled-compact").scientific_digest() == result.scientific_digest()
```

Preparation snapshots supported sampled quadrature, interpolation and approximation inputs into immutable binary64 buffers. Ordinary SDK calls still accept the original portable problem formats. For CLI persistence, add `--compact` to `solve`; `export --format json` restores standalone JSON.

### Headless workflow

```bash
aethernumerics new --template root-sqrt2 --out root.json
aethernumerics solve root.json --out results/root
aethernumerics inspect results/root
aethernumerics render results/root --format svg --out root.svg
aethernumerics exchange pack results/root --out portable
aethernumerics exchange verify portable
```

## Scientific assurance

- Separate solver termination, numerical acceptance and analytic reference comparisons; scalar roots use a fixed initial residual scale and distinguish adjacent floats from iteration exhaustion.
- Eigenvector basis conditioning is checked separately from individual eigenpair residuals; ill-conditioned bases remain candidate-only.
- Preserve observed trace identity; no fabricated intermediate solver steps.
- Bounded expressions, named resource-limit diagnostics, cooperative cancellation and isolated studio workers.
- Adaptive quadrature distinguishes integration warnings from unrelated warnings; malformed project entries cannot hide valid projects.
- Distinguish machine-readable scientific digests from run and presentation identities.
- Preserve failures in refinement studies and immutable result bundles.
- Native Windows and Ubuntu qualification includes clean offline wheels, real Chromium, publishing, performance evidence and exact-version dependency advisories.

**Latest code qualification:** F7 candidate `a871923` — 182 scoped tests passed (browser test deferred to native jobs), all seven native jobs passed. This is measured qualification evidence, not a claim that every original handoff criterion has been formally closed.

[CI and native evidence](https://github.com/SaridakisStamatisChristos/AetherNumerics/actions) · [Acceptance ledger](evidence/ledger.json) · [Observed failures](evidence/failures.md)

The architecture and laboratory figures are original analytic illustrations; the performance graphic uses the measured CI values cited above. They are not application screenshots. Actual browser screenshots and native media probes are produced in the qualification artifacts.

## Documentation

[Master handoff and G–L roadmap](docs/MASTER-HANDOFF.md) · [Scientific contracts](docs/CONTRACTS.md) · [Install](docs/INSTALL.md) · [SDK](docs/SDK.md) · [CLI](docs/CLI.md) · [Studio](docs/STUDIO.md) · [Exchange](docs/EXCHANGE.md) · [Benchmarks](benchmarks/README.md)

## License

Original application code, documentation and original analytic assets are licensed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE) and [dependency review](docs/DEPENDENCIES.md) for boundaries. Third-party dependencies retain their own licenses. The application wheel does not redistribute FFmpeg or a dependency wheelhouse.

## Roadmap

A–F: numerical core, studio, publishing and initial qualification. F6: compatible data-path optimization. F7: independent review repairs and optional compact persistence.  
G–L: advanced precision, integration, sparse methods, nonlinear dynamics, PDE/FEM and research services. See the [master handoff](docs/MASTER-HANDOFF.md).
