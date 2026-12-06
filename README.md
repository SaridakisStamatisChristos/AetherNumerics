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

- Separate solver termination, numerical acceptance and analytic reference comparisons.
- Preserve observed trace identity; no fabricated intermediate solver steps.
- Bounded expressions, resource estimates, cooperative cancellation and isolated studio workers.
- Distinguish machine-readable scientific digests from run and presentation identities.
- Preserve failures in refinement studies and immutable result bundles.
- Native Windows and Ubuntu qualification includes clean offline wheels, real Chromium, publishing, performance evidence and exact-version dependency advisories.

[CI and native evidence](https://github.com/SaridakisStamatisChristos/AetherNumerics/actions) · [Acceptance ledger](evidence/ledger.json) · [Observed failures](evidence/failures.md)

The figures above are original analytic illustrations, not application screenshots or measured performance results. Actual browser screenshots and native media probes are produced in the qualification artifacts.

## Documentation

[Master handoff and G–L roadmap](docs/MASTER-HANDOFF.md) · [Scientific contracts](docs/CONTRACTS.md) · [Install](docs/INSTALL.md) · [SDK](docs/SDK.md) · [CLI](docs/CLI.md) · [Studio](docs/STUDIO.md) · [Exchange](docs/EXCHANGE.md) · [Benchmarks](benchmarks/README.md)

## License

Original application code, documentation and original analytic assets are licensed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE) and [dependency review](docs/DEPENDENCIES.md) for boundaries. Third-party dependencies retain their own licenses. The application wheel does not redistribute FFmpeg or a dependency wheelhouse.

## Roadmap

A–F: numerical core, studio, publishing and initial qualification.  
G–L: advanced precision, integration, sparse methods, nonlinear dynamics, PDE/FEM and research services. See the [master handoff](docs/MASTER-HANDOFF.md).
