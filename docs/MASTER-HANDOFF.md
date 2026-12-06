# AetherNumerics — Master Implementation Handoff

**Wave III / 10 · Revision 1.0 · 4 December 2026**  
**Target:** https://github.com/SaridakisStamatisChristos/AetherNumerics  
**Predecessor:** AetherEconomics. **Successor:** none in Wave III.  
**Authority:** specification, read-only inspection and reference calculations only. No repository changes. A–F = initial functional release; G–L = expansions. Exactly 60 packages. All implementation gates remain OPEN.

## 1. Product vision and boundary

AetherNumerics is the reusable numerical-computation foundation of the Aether scientific ecosystem and an interactive numerical-analysis laboratory. Its distinctive product is not another wrapper that returns a number from SciPy, but a contract-rich calculation: a mathematical problem, explicitly chosen algorithm and admissibility conditions, finite resource budget, result, independent diagnostics, reproducible trace, and a scientifically honest rendering. Users should be able to compare numerical methods, observe when conditioning limits accuracy, construct convergence experiments and use the exact same computation from an external Python scientific engine. The SDK must be useful without any web server, renderer, or installed neighboring engine. The local browser workstation is a first-class application, not a demonstration page.

### 1.1 User workflows

- **Quadrature:** define a function and interval or import sampled data; inspect endpoint behavior, evaluate trapezoid, composite Simpson, Gauss–Legendre or adaptive quadrature; compare estimated and actual error when a reference exists; refine a grid or tolerance and export evaluations, subdivisions where genuinely observed, and a signed-area animation. Detect inconsistent sampling and domain failures before displaying an answer.
- **Approximation:** enter samples, select linear, PCHIP, cubic or barycentric polynomial interpolation, choose extrapolation deliberately, compare with a low-degree Chebyshev approximation, inspect node placement and error; contrast Runge oscillation with Chebyshev nodes without implying monotonic improvement for every function.
- **Roots and nonlinear systems:** enter a bracket or initial vector, compare bisection, Brent, Newton and bounded vector root methods; view actual observed brackets, residual histories and termination reason. A sign change over a pole is not evidence of a zero; small residual alone does not determine root error. An absent root or unsupported domain is a valid result, not a UI crash.
- **Linear algebra:** import a matrix and right-hand side; choose direct dense, least squares or sparse solution; see rank, backward error and conditioning; inspect singular vectors, factorization residuals, eigenpair residuals and matrix structure. A tiny residual on an ill-conditioned matrix does not certify forward accuracy.
- **Differential equations:** build scalar or vector IVPs, choose explicit or implicit methods, compare step-size or tolerance regimes, inspect events and actual accepted times, plot phase portraits and error envelopes. Use bounded one-dimensional manufactured PDE cases to study stability and spatial/temporal discretization independently. Do not infer solver steps from an arbitrary sampling grid.
- **Research and teaching:** create a sweep, assign an analytic or high-precision reference, choose error norm and refinement law, record every result (including failures), fit observed convergence slopes only on declared regimes, publish a plate or film with data and method provenance. Save experiment configurations, not merely a screenshot.
- **Developer:** call a small typed Python SDK, or invoke a headless command from another Aether engine. Receive arrays with units and masks, diagnostics, evidence and explicit status; never depend on frontend internals. External applications can remain on their own implementations until equivalence is qualified.

### 1.2 Scope and non-goals

Initial A–F: float64 real scalar/vector problems and dense real/complex linear algebra; deterministic finite-grid quadrature, adaptive finite-interval quadrature, interpolation and Chebyshev approximation, finite differences, bracketed and local roots, dense factorization/least squares/eigenanalysis, sparse linear solves and iterative methods, explicit/implicit IVPs, event detection, bounded 1D heat/Poisson laboratory, convergence studies, editable workbench, CLI/SDK, portable exports, actual CPU-rendered stills and video. G–L: high precision and certified bounded interval operations, advanced quadrature and approximation, structured sparse and matrix-free methods, nonlinear/time integration, general-purpose finite-element numerical experiments, ecosystem services and scalable execution. No new universal numerical library, no claim of general exact arithmetic, no unrestricted symbolic CAS, no general CFD/electromagnetic solver, no automatic theorem proving, no optimization replacement, no arbitrary Python execution from projects, no automatic calibration or data fabrication. No paid API, mandatory cloud, GPU, Blender, Node build, account, or remote service. Native Windows and Ubuntu, Python 3.11/3.12 initially. Two-day sprint is an ambitious sequencing target, not permission to weaken gates. Scientific errors take priority over features or polish.

### 1.3 Requirement and claim ledger

| ID | Hard obligation | Ownership | Required evidence |
|---|---|---|---|
| R01 | Offline CPU SDK, native Windows/Ubuntu | A1,F1,F3 | Clean wheel and wheelhouse tests, network-denied execution |
| R02 | Typed problems, safe expressions, immutable inputs/results | A2–A5 | Schema and malformed-input tests, deterministic manifest, atomic persistence |
| R03 | Integration, approximation, differentiation, roots | B1–B5 | Analytic fixtures, convergence and adversarial tests |
| R04 | Dense/sparse algebra and conditioning | C1–C5 | Independent residuals, ranks, eigenpair/orthogonality checks |
| R05 | IVPs, event handling, 1D PDE/stability | D1–D5 | Analytic/manufactured cases and independent balance/step checks |
| R06 | Real editable UI, rendering and animation | E1–E5 | Browser tests, data/figure linkage, observed exports |
| R07 | SDK/CLI and reusable contracts | A4,F2,L1 | Installed package examples, parity and adapter round trips |
| R08 | Error, stability, evidence semantics | A5,F3,F5,L5 | Oracle, property, regression and falsification reports |
| R09 | Advanced numerical capabilities | G–L | Individual feature gates and integrated qualification |
| R10 | Performance and licensing | A1,F4,L4 | Actual measured workloads, lockfiles, SBOM, notices |
| R11 | No duplication/neighbor modification | F2,K,L | Neutral interchange, compatibility manifests; no changes to other repos |

States OPEN, VERIFIED, PARTIAL, UNVERIFIED, FAILED, N/A with rationale. A reference computation run while writing this document is not a test of a future implementation. The user authorizes planning only. Use Trillion Protocol as a reasoning discipline, R7 contract/evidence closure, Algorithm Foundry reference and falsification methods, Trillion Developer++ dependency planning and separate assurance passes, Cognitive Expansion Operator conceptual cross-checks, Aether Synthesis identity/provenance discipline, OmO native planning fallback (no real OmO runtime exposed). No assertion of independently spawned agents or independent provider certification.

## 2. Existing software, reuse and ecosystem boundaries

Read-only GitHub inspection retrieved [AetherMathStudio README](https://github.com/SaridakisStamatisChristos/AetherMathStudio/blob/main/README.md), blob `94fe02105a8894d8d263d6b2aa25d944de7a403c`. It describes a typed scene model, safe expressions, FastAPI local editor, bounded subprocesses, plots, bisection, linear/PCHIP/cubic interpolation, normalized FFT, quadrature refinement, RK4/RK45, 1D heat/wave and sparse Poisson, plus symbolic, topology, educational publishing and CA functionality. Its README reports a verified release matrix; no fresh CI check here. Do not rip out or rewrite its numerical scene implementation. Numerical algorithms with the same mathematical name may coexist temporarily; consolidate only through an explicitly qualified adapter with identical domain, boundary and output semantics. MathStudio owns scene authorship, mathematical education, symbolic transformations and its current renderer. Numerics owns method selection, accuracy evidence, matrix/problem types, diagnostic traces, refinement, solver plugins and portable numerical service contracts. AetherMathStudio need not depend on Numerics for its standalone operation.

[AetherScholar](https://github.com/SaridakisStamatisChristos/Aetherscholar-/blob/main/README.md), blob `cc6fcabb87811499c070bb6acc12594899ddab4d`, owns literature, citations and claim/evidence records. [AetherCircuit](https://github.com/SaridakisStamatisChristos/AetherCircuit/blob/main/README.md), blob `9ae497472c56eaf930ccff015827ac21aed9eb89`, owns MNA circuit topology, mixed-signal constraints and transient circuits; numerical factorization may later use Numerics but circuit stamping and DAE semantics remain in Circuit. Target, Grid, Optimization, Statistics, Geometry, Physics and Fluid README lookups returned 404; this does not establish nonexistence. Their intended interfaces from earlier handoffs are not observed APIs. Thermo, Electromagnetics, Materials and Bio retain constitutive models, physics and domain-specific discretizations; Numerics provides reusable generic solvers and verification metrics. Graph owns graph-specific algorithms, Optimization owns objectives, constraints and optimality, Statistics owns statistical models, Atlas owns geographic transforms, Geometry owns geometry/topology, Economics and CIVITAS own economic semantics and simulation. No forced migration or circular dependencies. No neighboring repository changes authorized.

### 2.1 Alternatives and selection

| Component | Candidate and decision | Reason / limitation |
|---|---|---|
| Array and dense algebra | NumPy + SciPy (required) | Reuse mature BLAS/LAPACK and numerical primitives; avoid inverse-based solves, version-specific hidden semantics |
| Scalar and vector solvers | SciPy integrate/interpolate/optimize/sparse | Thin typed adapter with independent diagnostics; no reimplementation of production Brent, LU, SVD, Radau, etc. |
| Pedagogical methods | Small transparent bisection, trapezoid, Simpson, Euler, RK4, finite differences and 1D stencil assembly | Needed for observed traces and independent formula tests; strictly bounded and not branded superior |
| High precision | mpmath optional G; python-flint optional G | mpmath is arbitrary precision, not automatically a proof; ball arithmetic only within qualified operations and explicit rounding |
| Sparse multigrid | PyAMG optional I | No generic preconditioner claims; baseline SciPy remains |
| FEM | scikit-fem optional K | Reuse assembly, not duplicate geometry or full multiphysics; qualify element/boundary semantics |
| Visualization | Matplotlib Agg and local SVG; static browser JS | CPU deterministic scene model, accessible inspector, offline assets; no CDN |
| Julia/MATLAB/Octave | Existing mature numerical environments | Useful comparators, not required at runtime; no attempt to clone complete language/environment |
| PETSc/SUNDIALS | Advanced external solver candidates only | Native Windows packaging and feature parity nontrivial; not required A–L baseline |
| Numba/CuPy | Optional L, only qualified kernels | CPU authoritative; no hidden precision/solver changes |

Official documentation checked: [SciPy user guide](https://docs.scipy.org/doc/scipy/tutorial/), [root_scalar](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.root_scalar.html), [solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html), [mpmath precision](https://mpmath.org/doc/current/technical.html), [mpmath root caveat](https://mpmath.org/doc/current/calculus/optimization.html), [scikit-fem documentation](https://scikit-fem.readthedocs.io/en/stable/index.html). These are API/domain references, not proof of installed dependencies, licensing closure, or application compatibility. Verify precise versions in each platform lock. Proposed original code license Apache-2.0 subject to owner approval; audit actual distribution licenses including BLAS, transitive libraries, fonts, browser assets and video codecs. Never require proprietary MATLAB or commercial licenses.

## 3. Mathematical and scientific contracts

### 3.1 Numeric domain and evidence

Default IEEE binary64, finite real arrays except explicitly complex-enabled algebra. Complex JSON values use `{ "re": ..., "im": ... }`; NPZ stores native complex dtype without pickle. Reject object arrays, silent complex-to-real conversion, NaN/Inf input, boolean-as-number, lossy integers beyond exact binary64 range unless explicitly requested, incompatible shapes and hidden broadcasting. Missing/undefined values use a separate validity mask and reason enum. Unbounded interval endpoints in advanced methods are explicit enum values, not JSON infinities. Preserve signed zero if it affects semantics; canonical hashing defines exact bytes and normalized metadata separately. Coordinates and values carry explicit units; generic numerical routines do not infer physical dimensions or nondimensionalize silently. Mixed-unit systems require user-supplied scaling or consistent normalized coordinates and report conversion maps. No implicit scale-dependent `1e-12` as universal tolerance.

Compare values via `abs(a-b) <= atol + rtol*abs(b)` with an explicitly defined reference scale. For vectors use declared norm and scale; default infinity norm for residuals. Record tolerances separately for residual, step, event, rank, time and error estimates. Reject negative, nonfinite or contradictory tolerances; zero allowed only where meaningful; clamp backend-specific limits only by explicit warning and record effective values. Distinguish reference error, estimated discretization error, floating roundoff, solver residual and statistical uncertainty. Do not render estimated errors as rigorous bounds unless proof or directed-rounding certificate applies. Exact analytic value may be approximated for display but preserve expression and precision. No claims of mathematical truth from a passing floating calculation.

Result fields include `termination` (completed, converged, max_iterations, budget_exhausted, invalid_domain, singular, breakdown, unsupported, cancelled, failed), `acceptance` (verified_against_reference, residual_accepted, estimate_only, candidate_only, rejected, not_applicable), `diagnostics` and `limitations`. Converged describes method-specific stopping, not proof. Failure can contain a last valid candidate with its own status. A result cannot be published as success if required independent postchecks failed. Recompute residual from original data rather than transformed factors alone. Internal resource accounting includes function/Jacobian evaluations, accepted iterates when exposed, wall-clock and peak allocation measurements with scope. Backend calls may not expose complete internal history: leave trace incomplete explicitly.

### 3.2 Integration and differentiation

For ordered nodes a=x0<...<xn=b, composite trapezoid is sum of `(x[i+1]-x[i])*(f[i]+f[i+1])/2`; Simpson uniform composite uses even n>=2, h=(b-a)/n, weights 1,4,2,...,4,1 and h/3. Nonuniform sample Simpson is not the same contract; initial release rejects it. For smooth f, trapezoid has O(h²) and Simpson O(h⁴) global error under derivative assumptions; demonstrate, do not assert order for singular or nonsmooth integrands. Gauss–Legendre order n integrates polynomials of degree <=2n-1 in exact arithmetic, transform nodes/weights from [-1,1] and test monomials with tolerance. Reverse limits negate signed result; equal bounds return zero without evaluating singular endpoints. Sample ordering is mandatory; no automatic sorting without explicit user action. Adaptive quadrature reports backend estimated absolute error and warning/status; integrate split intervals only when breakpoints are within domain and sorted. A finite sampled integrand cannot prove continuity; poles/discontinuities and highly oscillatory behavior are limitations. Do not silently use principal value for divergent integral. Evaluate finite endpoints only when the chosen rule requires them. Advanced improper and oscillatory integrations require method-specific contracts.

Central derivative `(f(x+h)-f(x-h))/(2h)` has O(h²) truncation for sufficiently smooth f, one-sided first order for bounded domain, centered second derivative has O(h²). h must be positive, representable as distinct neighbors; near cancellation error can grow as h decreases. Use actual representable spacing or reject asymmetry when formula requires it; no hidden h substitution. For nonuniform sampled data use explicit finite-difference weights, not uniform formula. Richardson extrapolation `(2^p D(h/2)-D(h))/(2^p-1)` assumes known leading error order and smooth regime. Do not certify derivative at abs(0). Complex-step method only for analytic-compatible functions; not valid for `abs`, branch cuts or nonanalytic operations. For Jacobians specify column j perturbation and output shape (m,n), scale per variable, no mutation.

### 3.3 Interpolation and approximation

Strictly increasing distinct finite knots, one sample value per knot; require at least two for linear/PCHIP and declared cubic boundary policy (natural, clamped or not-a-knot; choose natural default). Periodic splines require matching endpoint values within declared tolerance and explicit period. Default extrapolation disabled; queries outside support return domain failure, not silent clamping. PCHIP shape preservation applies to monotone samples on intervals, not a global uncertainty guarantee. Cubic interpolation may overshoot. Barycentric evaluation avoids raw Vandermonde inversion; exact-node queries return stored value, near duplicate nodes report conditioning; bounded degree <=64 A–F. Chebyshev basis uses mapped x in [-1,1], disclose interpolation versus least-squares approximation and degree, use stable library evaluation; no equivalent accuracy claim for monomial coefficients. Compare equispaced and Chebyshev nodes on identical evaluation grid including held-out points; nodal error alone is not generalization. Distinguish interpolation, approximation, regression (Statistics owns inference), and extrapolation. Uniform best approximation is not claimed unless solved and certified appropriately.

### 3.4 Root contracts

Bisection and Brent require finite endpoint values, opposite signs (test signs without multiplying to avoid overflow) or exact endpoint zero; continuity on bracket is an explicit assumption, not automatically established by sample evaluations. Use overflow-safe midpoint and detect adjacent float endpoints. Preserve brackets and evaluate final residual. Stop based on declared interval or step tolerances and report residual separately. Bisection interval error bound assumes continuity and retained sign bracket; a pole can fool bracket-width test, so reject final nonfinite or residual failure when residual is required. Multiple/even roots may have no sign change; report this without claiming none exist. Newton accepts derivative or controlled finite differences, guards zero derivative, out-of-domain step and cycling; no hidden bracket fallback unless method `safeguarded` selected. Use finite root candidate and report `residual_accepted` only after original evaluation. Vector roots solve F(x)=0; dimension n=m for initial root solver, arbitrary m,n for least squares explicitly separate; scaling of F and x declared. Rank deficiency, nonzero residual minima and singular Jacobians are not roots. No guarantee of all roots or uniqueness from local methods.

### 3.5 Linear algebra

For Ax=b, use scipy.linalg.solve or sparse methods, never inverse multiplication. Matrix shape, dtype, finite values, structure and symmetry verified to declared tolerance; Hermitian via conjugate transpose. For SPD verify Cholesky or admissible evidence, not positive diagonal only. Report `r=b-Ax`, normwise backward-error indicator `eta=||r||∞/(||A||∞||x||∞+||b||∞)`; zero denominator yields 0 only for zero residual, otherwise undefined. For multiple RHS report each; componentwise optional advanced. Condition number `kappa2=sigma_max/sigma_min`; rank via stated `rcond*sigma_max`, default max(m,n)*eps, report threshold and singular spectrum. Infinite mathematical condition encoded as status, not JSON Inf. Forward error cannot be inferred from residual without conditioning; if reference present report actual error. LU permutation convention must state `A=P L U` for scipy.linalg.lu; QR reduced `A=Q R`, Q^H Q=I; SVD `A=U diag(s) Vh`; sign/phase and degenerate subspace nonuniqueness; reconstruction and orthogonality instead of elementwise vector identity. Least squares via QR/SVD-backed lstsq, no normal equations default; rank-deficient solution explicitly minimum-norm when qualified; check normal residual A^H(Ax-b), not zero residual for inconsistent problem. Eigenpairs residual `||Av-lambda v||/(||A||*||v||+|lambda|*||v||)` when denominator positive; sort deterministically for display only, align complex pair and repeated eigenspaces; no unique eigenvectors asserted for degeneracy. Nonnormal matrices can have sensitive eigenvalues even with residuals small. Sparse CSR canonicalize duplicate entries by checked summation and sort indices; reject out-of-range indices, nonfinite sums; no dense fallback beyond explicit budget. CG only SPD, GMRES general square; report preconditioner and independent unpreconditioned final residual. Backend info code not sufficient. Memory guard before factorization and densification; sparse fill-in is not bounded by input nnz alone. Iterative stopping compares original norm and stated tolerance; record callback kind (preconditioned residual vs iterate) and never label as actual residual without recomputation.

### 3.6 Differential equations

IVP y'=f(t,y), finite initial vector, finite t0/tf, initial t0=tf returns y0, otherwise direction explicit. Output t_eval sorted consistently, no duplicates, within interval; initial state exact copy. Euler and RK4 use user step h and a final shortened step, recording actual accepted steps. Global orders 1 and 4 respectively under smoothness/stability assumptions. SciPy RK45/DOP853, Radau/BDF where supported, real finite vectors A–F; require correct Jacobian shape and sparsity pattern; no complex stiff promises. Adaptive rtol/atol are local error controls, not guaranteed global bounds. Event function has direction and terminal flag; direction follows solver convention in integration order, test forward/backward. Multiple roots within a step or tangencies may be missed; max_step explicitly configurable; terminal event produces truncated result and status, not fabricated extension. t_eval grid is sampled output; actual accepted steps obtained by solve without t_eval with dense output when needed, do not equate them. Nonfinite RHS, blowup, discontinuous forcing and singular domain stop with explicit reason; never clip state to make plots smooth.

Test equation y'=lambda*y gives explicit Euler R(z)=1+z, stable iff |1+z|<=1 (boundary marginal); RK4 R(z)=1+z+z²/2+z³/6+z⁴/24; backward Euler R(z)=1/(1-z); A-stability claim scoped to test equation and method, not unconditional accuracy. For complex z show magnitude heatmap and exact contour. Distinguish stiff heuristic from mathematical classification. A fixed-grid method must reject a deliberately unstable run when stability protection is enabled; an explicitly labelled demonstration may run with overflow stop. No adaptive tolerance comparison across methods at different actual error without disclosure.

### 3.7 PDE and convergence

Initial 1D uniform nodal Dirichlet Poisson `-u''=f`, interior stencil `(2u_i-u_{i-1}-u_{i+1})/h²`; boundary contributions moved to RHS with correct signs. Use sparse assembly and independently evaluate residual. Analytic `u=sin(pi*x)` on [0,1] yields f=pi² sin(pi*x); report discrete and continuous errors separately. Heat `u_t=alpha*u_xx`, alpha>0, homogeneous Dirichlet on [0,L], FTCS `u_i^{n+1}=u_i^n+mu*(u_{i-1}^n-2u_i^n+u_{i+1}^n)`, mu=alpha*dt/h² <=0.5. Backward Euler solve `(I+dt*alpha*A)u^{n+1}=u^n`; unconditional linear stability does not imply accuracy. Use `sin(pi*x/L)*exp(-alpha*pi²*t/L²)`. Compare semi-discrete exact modal decay to isolate temporal error, refine dt proportional to h² for spatial convergence study, ensure actual final times align. Norms for sampled field L2 discrete `sqrt(h sum e_i²)` (interior homogeneous boundary convention), L∞; include norm, grid, reference interpolation and units. Neumann/mixed boundaries and 2D methods advanced K; no fake flux or conservation from a Dirichlet solution (boundary exchange generally nonzero). Manufactured source uses declared analytic derivative and boundary. Observed p=log(e_h/e_h2)/log(h/h2) only positive finite errors, refinement and regime comparable; zero/error floor gives undefined, not infinite order. Use at least 3 resolutions and predeclared slope window; keep nonmonotone results and do not cherry-pick.

## 4. Architecture, ownership and data contracts

The package is a modular monolith, not a distributed solver service. The dependency direction is API/UI/CLI → application orchestration → typed registry → method adapters and diagnostics → arrays/BLAS. Rendering consumes completed results; it never changes scientific values. A core installation does not load browser or plotting dependencies on SDK import. Use `pyproject.toml` extras `studio`, `test`, `precision`, `sparse`, `fem`, `accelerated`; default install includes NumPy, SciPy and Pydantic for the validated SDK. The standard install scripts install `.[studio]`; missing extras produce structured capability diagnostics. Avoid version ranges that silently change method semantics; lock separately by OS/Python and verify each resolved wheel. No mandatory external runtime except Python; FFmpeg/ffprobe optional for MP4. Use matplotlib's Agg backend before importing pyplot; bundled fonts with license and deterministic glyph handling. No Node compilation required for static JS.

```mermaid
flowchart LR
  P[Problem JSON or Python typed object] --> V[Validation / expression compiler]
  U[Browser studio] --> J[Local job coordinator]
  C[CLI] --> S[SDK]
  J --> S
  V --> S
  S --> M[Method registry]
  M --> R[NumPy / SciPy / transparent reference methods]
  R --> D[Independent residual and evidence diagnostics]
  D --> T[Immutable result bundle]
  T --> W[CSV / JSON / NPZ]
  T --> F[Render spec / SVG / PNG]
  F --> A[Frame clock / FFmpeg]
  T --> X[Portable Aether exchange]
```

### 4.1 Repository topology

```text
AetherNumerics/
  pyproject.toml                 # package, extras, entrypoint
  README.md LICENSE NOTICE AGENTS.md CLAUDE.md
  requirements/                  # per-platform constraints, wheel hashes
  scripts/{install.sh,install.ps1,numerics.sh,numerics.ps1}
  src/aethernumerics/
    __init__.py sdk.py cli.py capabilities.py errors.py
    core/{types.py,validate.py,expressions.py,units.py,registry.py,budgets.py}
    core/{arrays.py,manifest.py,results.py,diagnostics.py,storage.py}
    methods/{quadrature.py,interpolation.py,approximation.py,differentiation.py,roots.py}
    methods/{dense.py,decompositions.py,eigen.py,sparse.py,iterative.py}
    methods/{ivp.py,events.py,stability.py,pde1d.py,convergence.py}
    experiments/{plans.py,runner.py,references.py,gallery.py}
    render/{spec.py,figures.py,frames.py,video.py}
    studio/{app.py,jobs.py,static/}
    exchange/{manifest.py,grid.py,mathstudio.py,scholar.py}
    advanced/                    # G–L only, independently imported extras
    examples/                    # packaged editable JSON and small arrays
  schemas/{problem-v1.json,result-v1.json,experiment-v1.json,exchange-v1.json}
  tests/{unit,reference,properties,adversarial,integration,browser,release}/
  benchmarks/{cases.py,run.py,README.md}
  docs/{CONTRACTS.md,INSTALL.md,SDK.md,CLI.md,STUDIO.md,EXCHANGE.md,ASSURANCE.md}
  evidence/{ledger.json,README.md} # actual immutable records, never synthetic PASS
  .github/workflows/{ci.yml,release.yml}
```

Names may adapt to existing target structure after inspection; record an ADR and preserve public contracts. Avoid 60 artificial directories or empty advanced module stubs. Never create a feature flag that advertises unavailable implementations as working. Public capabilities list is derived from registry and successful backend import, not from roadmap text.

### 4.2 Problem and array format

`numerics.problem/v1`: `id` UUID or safe slug, `revision` integer, `kind` tagged enum, `title`, `inputs` typed union, `method` stable id and option map, `tolerances` namespaced, `budget` explicit evaluation/iteration/memory/time limits, `reference` optional analytic/fixture descriptor, `units` map, `provenance` records, `render` separate visualization settings. Unknown fields in scientific inputs rejected; future versions rejected with supported version list. Presentation metadata may evolve separately without changing scientific digest. Example:

```json
{
  "schema":"numerics.problem/v1","id":"root-sqrt2","revision":1,
  "kind":"scalar_root","title":"Bracketed square root",
  "inputs":{"function":{"expr":"x*x-2","variables":["x"],"parameters":{}},"bracket":[1,2],"assumptions":["continuous on [1,2]"]},
  "method":{"id":"bisection","options":{}},
  "tolerances":{"x_atol":1e-10,"x_rtol":0,"residual_atol":1e-9},
  "budget":{"max_evaluations":200,"max_iterations":100,"max_memory_bytes":268435456,"wall_seconds":30},
  "reference":{"kind":"builtin","id":"sqrt2"},"units":{"x":"1","f":"1"},
  "provenance":[{"kind":"analytic_fixture","id":"sqrt2-v1"}],"render":{"theme":"paper"}
}
```

Define tagged unions for sampled quadrature (nodes/values), callable-expression quadrature (bounds, breakpoints), interpolation (nodes, values, queries), approximation (basis, domain, degree, training and evaluation nodes), derivative (point, step, boundary), scalar root (bracket or initial guess), vector root (expressions, initial, scales), dense/sparse matrix (array refs, RHS, structure), IVP (variables, RHS expressions, initial vector, t_span, sampling, events), Poisson/heat (grid, source/initial/boundary, diffusivity, step and solver), convergence (base problem, named parameter, levels, reference, error norm). No arbitrary Python formula execution in JSON. AST parser allows numeric constants, names from declared variables/parameters, arithmetic and a short fixed list of scalar functions sin/cos/tan/exp/log/sqrt/abs with explicit domain; disallow attributes, indexing, imports, comprehensions, lambdas, arbitrary calls, assignments. Limit AST depth, nodes, expression length, exponent magnitude and sample sizes; no eval/exec; recursive evaluator or closed IR, finite checks at operation boundaries. Trusted SDK callbacks are separate nonportable objects, never serialized as source code, no browser upload execution. Document reproducibility limit for callbacks with external state. Handle division by zero, invalid log, overflow and singularities explicitly. No use of arbitrary user input as filename or shell arguments.

Arrays small inline with dtype/shape or relative references to numeric NPZ/CSV files; canonical scientific hash includes dtype, shape, byte order, exact C-order payload, mask, units and schema version. Use content addressing, never `allow_pickle=True`; preflight zip member names/size/count, reject object dtype and excessive decompression, symlink escapes, traversal, duplicate members. Sparse interchange uses shape, rowptr, column indices, data, dtype, sorted/canonical policy; COO import explicitly sums duplicates using safe checking. CSV has named columns and sidecar unit metadata; no inference of time axis, missing value, locale, precision or physical dimension. NPZ authoritative for binary arrays. Workspace writes use temporary files on same filesystem, flush/replace, manifest last; output directories never overwritten without explicit versioned new revision. Hash all files; verify before importing; reject stale revision on save with 409 and show reload/clone options.

### 4.3 Result and experiment schema

`numerics.result/v1`: problem digest, normalized scientific inputs digest, run id, start/end timestamps (not scientific hash), method requested/effective, backend/version, dtype/precision, effective tolerances/budgets, termination, acceptance, warnings, outputs (scalar or typed array refs), diagnostics (norms, residual, estimated error, reference error, rank/condition etc as applicable, explicitly null with reason if unavailable), trace descriptor `{kind, observed, completeness, fields, artifact}`, resource counters, provenance, output manifest. Keep result on invalid-domain termination with diagnostics and any valid partial data; UI must not display null as zero. For exact reference fixtures store known analytic expression, evaluator version and domain; for high precision store digits and decimal strings, not just cast float. For a method that returns a solver estimate, acceptance `estimate_only`; for independent reference comparisons use `verified_against_reference` only within tested case and declared tolerances. An unvalidated theoretical order is a label, not a measurement.

`numerics.experiment/v1` contains fixed problem digest, explicit variation axes (at most 2 in A–F), ordered levels, replicate seeds if applicable, reference method/fixture, common grid and norm, comparison metrics, predeclared slope fit window, failure policy, max jobs and concurrency; each child has stable key derived from parameters and method. Sweep excludes wall time from scientific digest but preserves measured wall time; do not skip failed levels or reuse stale results from different method versions. Every child result is independently checkable. Resumability uses manifest checks, not cached boolean flags. Re-run invalid child without changing its identity; publish final table with failure counts and reasons.

### 4.4 SDK and API

The names are normative proposed public API, not existing code:

```python
from aethernumerics import Problem, Budget, Tolerances, solve, compare, capabilities
p = Problem.model_validate_json(open('root.json', encoding='utf8').read())
r = solve(p)                       # immutable typed Result
assert r.termination in {'converged', 'completed'}
print(r.diagnostics, r.acceptance)  # independently inspect, not just success
r.export('out/root')               # new result directory
# Trusted callable support via separate typed constructors; not a serializable project.
```

`solve(problem, *, cancel=None, progress=None) -> Result`, `validate(problem)-> ValidationReport`, `compare(plan)-> ExperimentResult`, `load_bundle(path, verify=True)`, `render(result, spec, out)`, `capabilities()-> Mapping`, `make_problem(kind, **kwargs)`; exceptions confined to invalid arguments/configuration and I/O; method failures represented in Result. Do not mix web and Python cancellation tokens. SDK no network or global mutable solver state; seed PCG64/SeedSequence only for stochastic advanced sampling, record stream identity. Control BLAS thread count at process launch; library calls may be numerically reproducible within tolerance across platforms, bitwise only on qualified environment. Large outputs use memory budget and streaming. Worker subprocess via spawn on both OS, no shell; explicit executable, allowlisted env, per-job scratch and timeouts. Parent validates terminal manifest before publishing, kills worker on timeout/cancel and quarantines incomplete artifacts. Never mark canceled work complete. OS-specific hard memory enforcement may not be identical; report soft budget vs enforced limit. Preview cancels stale jobs, not committed run. Limit concurrent jobs default 1, advanced <=4 with explicit budgets.

Loopback FastAPI routes: `GET /api/v1/capabilities`, `GET /api/v1/gallery`, `POST /api/v1/projects`, `GET /api/v1/projects/{id}`, `PUT /api/v1/projects/{id}` with revision, `POST /api/v1/validate`, `POST /api/v1/jobs` (202, id), `GET /api/v1/jobs/{id}` (state), `POST /api/v1/jobs/{id}/cancel`, `GET /api/v1/results/{id}/manifest`, `GET /api/v1/results/{id}/artifact/{safe_id}`. Errors `{code,message,field_path,details}` without stack or arbitrary path. Bind 127.0.0.1 configurable port default 8777, no remote access; local session capability token, origin/Host validation, CSRF-resistant mutating requests, no broad CORS. No arbitrary filesystem browsing or external URL imports, workspace-scoped upload with size limits. Use bounded polling, not mandatory websocket. HTTP adapter invokes the same SDK; server never changes effective tolerances behind user input.

CLI installed entry point `aethernumerics`: `doctor --json`, `gallery list`, `new --template root-sqrt2 --out project.json`, `validate project.json`, `solve project.json --out results/root`, `compare experiment.json --out results/study`, `inspect results/root`, `render results/root --format svg --out plot.svg`, `animate results/root --plan timeline.json --out frames`, `video frames --fps 30 --out study.mp4`, `export results/root --format csv --out table.csv`, `exchange pack results/root --out portable`, `serve --workspace workspace --port 8777`. Exit 0 valid command/result meeting its declared acceptance policy, 2 invalid input, 3 nonconverged/rejected, 4 dependency or resource error, 5 cancellation, 6 I/O or manifest failure. `doctor` may exit 0 with optional dependency absent; explicit `--require video` fails if missing. stderr diagnostics and machine-readable stdout for `--json`; no mixed progress logs in JSON. Use real commands from installed wheel; adapt only with migration docs.

## 5. Graphical workstation and scientific publishing

Three-column desktop workspace: left experiment gallery and problem tree, center linked scientific plots, right inspector and solver status. Toolbar has New/Open/Save/Clone, validate, run/cancel, compare, export, undo/redo for editing. Responsive stacking on smaller screens; keyboard navigation, focus, accessible labels, high-contrast paper/dark themes, clear validity legend. Inspector presents method selector filtered by declared capabilities, parameter fields with units and domain hints, tolerances, budgets, reference and error norm, effective method and status; invalid input highlights fields before execution. Separate experiment state from render state; pan/zoom does not alter computed result; edit input creates new revision and previous result labelled stale. Computations never run on every keystroke; debounce validation, explicit Run for expensive tasks. Numeric table is always available, selectable rows cross-highlight plot points. Show matrix heatmap, spectrum, residual norm, convergence log-log with slope window, numerical vs reference overlay, absolute/signed error, step-size history, quadrature samples and interpolation nodes, root bracket bars, phase trajectories, heat field and stability regions. Log axes exclude zero/negative values with explicit count and alternate linear panel; invalid samples gaps, not zeros. Diverging palette centered at zero for signed errors, perceptually uniform sequential palette for magnitude, fixed scales for comparison and animation unless explicitly requested per-frame. Axis labels include units, method and effective parameters; no unlabeled smoothed lines for raw discrete values.

Single shared render specification references result and plot types, axis ranges, camera, label positions, palette, font and layout. Browser preview may use interactive canvas/SVG; exported stills use deterministic Matplotlib Agg/SVG. Cross-render tests compare plotted data, domain and label semantics, not demand bit-identical anti-aliasing. Scientific annotations are source-linked (reference formula, run id, selected sample). Export SVG with real vectors for line/shape plots (raster for dense heatmap disclosed), PNG 1920x1080 and 1080x1920, CSV/JSON/NPZ for data, optional PDF only if supported and checked. Frame plans use integer frame index, rational fps, duration in frames, interpolation type and source result hash. Actual algorithm traces only when recorded; interpolation between samples is visual, not extra numerical steps. Bisection steps can be shown discretely, convergence curves reveal recorded refinements, PDE snapshots interpolated only as presentation with label. 15-second 30fps demonstration => 450 frames, ffprobe confirms count/duration/resolution. No optical-flow hallucination or generated scientific values. Numbered PNG sequence is valid output even without FFmpeg. Use deterministic frame ordering and no stale temporary frame reuse; ffmpeg called via argument array with trusted path, H.264 yuv420p with even dimensions, no audio default, explicit codec availability check. Provide contact sheet, manifest, and captions in optional SRT; user can compose in AetherPaper/Atlas/animation tools through neutral file export.

### 5.1 Editable experiment catalogue (A–F)

| ID | Model and editable controls | Reference and visual |
|---|---|---|
| Q01 | Integral x², [0,1], n or order | 1/3; trapezoids and convergence |
| Q02 | exp(x), signed/reversed interval, n | exp(b)-exp(a); error comparison |
| Q03 | sin(x), finite adaptive tolerances | cos(a)-cos(b); evaluation dots |
| Q04 | Gauss–Legendre polynomial degree/order | exact monomial integral; nodes/weights |
| P01 | Runge function 1/(1+25x²), node family/degree | dense reference, errors and oscillation |
| P02 | monotone samples with PCHIP/linear/cubic | knot exactness, extrema check; comparison |
| P03 | exp(x) Chebyshev fit, degree and sample grid | held-out true values; approximation spectrum |
| P04 | derivative sin(x), x and h sweep | cos(x), U-shaped error where observed |
| R01 | x²-2, bracket, tolerance | sqrt(2), bracket/residual history |
| R02 | discontinuous 1/x, crossing bracket | rejection/no certificate; domain diagram |
| R03 | nonlinear system x²+y²=1, x-y=0 | selected roots ±1/sqrt(2), residual contours |
| L01 | SPD 2x2 Ax=b, perturbations | hand solution, residual/conditioning |
| L02 | Hilbert matrix n, known x=ones | reference x, forward/backward error |
| L03 | rank-deficient least squares | minimum norm analytical, singular spectrum |
| L04 | sparse tridiagonal Poisson, n | sine manufactured solution, residual profile |
| O01 | exponential IVP y'=-y, method, h | exp(-t); step and global error |
| O02 | oscillator y''=-omega²y, method, h | cosine/sine; phase and energy drift |
| O03 | event y'=1 crossing level | known t, terminal output |
| O04 | stiff linear two-mode decay | exp(-t), exp(-100t); steps/accuracy |
| D01 | heat sine mode, alpha, grid/dt | analytic and semi-discrete decay, animation |
| D02 | 1D Poisson sin mode, grid | analytic solution and order |
| S01 | Euler/RK4/BE stability region | exact amplification formulas; contour |

Each packaged project must validate, run, render and export from a clean offline installation; edit one meaningful parameter and assert changed scientific result, not just label. R02 expects failure and displays it as such; success of the demonstration is correct detection. Examples use synthetic analytic data with no external data dependencies.

## 6. Implementation campaigns A–L

Exactly 60 subcampaigns; A–F initial, G–L advanced. Every gate is future implementation work, not a claim of execution. Each package includes production behavior, documentation, tests, and traceable evidence. Dependencies listed are direct prerequisites, transitive prerequisites implicit. Implement scoped gates before dependents. Each package must register its requirement IDs, changed files, commands, observed outputs and unresolved items in the evidence ledger. All acceptance criteria are conjunctive unless expressly optional. Test the actual production path, not a disconnected demonstration. Use separate evidence and adversarial passes; fix failed gates before promotion, retaining counterexamples.

### Campaign A — Foundation and scientific contracts

#### A1 — Package and environment baseline

**Dependencies:** None.

**Implementation requirements:** Create Python 3.11/3.12 package with NumPy/SciPy/Pydantic core and isolated studio extras; resolve per-platform constraints, no hidden downloads; expose version and doctor capability probe. Establish minimal test command before adding methods.

**Deliverables:** pyproject, locks, scripts, doctor and environment test. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Installed wheel imports without plotting/browser and doctor accurately reports optional dependencies; network-denied core import succeeds; no GPU present is not an error. Verify package version against metadata, Python/platform report and documented command.

#### A2 — Typed problems and arrays

**Dependencies:** A1.

**Implementation requirements:** Implement tagged input union and schemas for every A–F kind; explicitly validate dtype, shape, masks, finiteness, indices, units and method options. Prevent silent coercion and unsupported shape broadcasting; estimate data allocation before loading.

**Deliverables:** core/types.py, arrays.py, validate.py, JSON schemas. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Round-trip every gallery kind; reject unknown kind/field, bool-as-number, NaN, duplicate indices where prohibited, shape mismatch, oversized arrays and unsafe paths. Schema-generated and runtime validation agree on 100 generated cases.

#### A3 — Restricted expressions

**Dependencies:** A2.

**Implementation requirements:** Implement allowlisted AST to evaluator, named parameters and scalar/vector domain checks, finite result validation and expression complexity caps. Keep callable SDK distinct from portable expressions. Capture x value and operation when a mathematical domain fails; do not leak implementation stack to UI.

**Deliverables:** core/expressions.py, grammar documentation, evaluator tests. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** 100 seeded admissible polynomial expressions match independent direct arithmetic; malformed syntax, attribute traversal, import, giant exponent, unknown variable and divide-by-zero are rejected. Verify vector and scalar evaluation agree on valid samples. No eval/exec.

#### A4 — Registry and SDK contract

**Dependencies:** A2,A3.

**Implementation requirements:** Implement method capability descriptors, public solve/validate/compare interfaces and typed result lifecycle. Dispatch by explicit method ID and input kind; unsupported combinations are rejected before numerical execution. Separate method metadata from installed capability probe. Inject cancellation/progress at documented safe checkpoints.

**Deliverables:** sdk.py, registry.py, errors.py, SDK tests. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Registry tests reject unsupported method/kind/dtype, unknown options and unavailable extras. Same valid request via direct and serialized SDK agrees on digest and result. Cancellation produces a non-success status, no partial result mislabeled complete.

#### A5 — Persistence and scientific assurance kernel

**Dependencies:** A2,A4.

**Implementation requirements:** Define scientific and presentation hashes, result manifests, finite budget counters, trace kinds and independent postcheck plumbing. Atomic save with manifest last and immutable content-addressed arrays; error states distinguish convergence, residual and estimate-only. Separate timing and display metadata from mathematical identity.

**Deliverables:** core/results.py, diagnostics.py, manifest.py, storage.py, budgets.py. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Altered file, wrong shape, corrupted hash, traversal and pickle payload rejected. Interrupt write before commit and recover previous revision. Hash stable across reformatting, different on changed method/tolerance/data. Failure cannot publish success. Test zero budget and resource caps.

### Campaign B — Integration, approximation and roots

#### B1 — Sampled and fixed-rule quadrature

**Dependencies:** A3,A5.

**Implementation requirements:** Implement nonuniform trapezoid, uniform even-panel Simpson, Gauss–Legendre n-point quadrature and signed interval handling. Store sample or node/weight arrays and contribution totals, not fake adaptive steps. Guard bounds and order; use stable summation when necessary.

**Deliverables:** methods/quadrature.py, Q01,Q02,Q04, fixture tests. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** x² integral Simpson 1/3 within 1e-14; Gauss n=4 exact on degree 0–7 to 1e-12; reverse sign, equal bounds, nonuniform trapezoid, odd Simpson panel rejection. Smooth x² trapezoid refinement observed p≈2.

#### B2 — Adaptive integration and diagnostic comparison

**Dependencies:** B1,A5.

**Implementation requirements:** Wrap SciPy quad finite interval with explicit tolerance, breakpoints, evaluation budget and warning translation. Return estimated absolute error separately from analytic reference error; record sampled evaluation locations if instrumented. No principal-value assumption and no fabricated subinterval trace.

**Deliverables:** adaptive adapter, Q03, method docs. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** sin over [0,pi] agrees with 2 to 1e-10; reversed bounds and split integral agree; tolerance/limit failure retains diagnostic; singular pole or declared invalid domain does not produce certified result. Test budget exhaustion and warning propagation.

#### B3 — Interpolation and Chebyshev approximation

**Dependencies:** A3,A5.

**Implementation requirements:** Wrap linear, PCHIP, natural/clamped cubic and barycentric interpolation with strict knots and no default extrapolation. Chebyshev fit/evaluation uses mapped domain, degree cap and held-out sample grid. Report nodal and off-grid errors distinctly, retain coefficients/basis and exact node values.

**Deliverables:** methods/interpolation.py, approximation.py, P01–P03. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Linear exact on affine data; PCHIP monotone on dense grid; natural cubic has zero endpoint second derivative within tolerance; polynomial interpolation exact through nodes; duplicates and extrapolation rejected. Compare Runge errors on shared dense grid, no universal improvement assertion.

#### B4 — Finite differences and error floor

**Dependencies:** A3,A5.

**Implementation requirements:** Implement centered/one-sided derivatives and second derivative with representability and domain checks; Richardson estimate for declared smooth regime; preserve actual step and failure reason. Produce derivative-vs-h table and identify roundoff floor without pretending estimates are certified.

**Deliverables:** methods/differentiation.py, P04, reference fixtures. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** sin derivative cos at x=.3 within 1e-7 for h=1e-4; central p≈2 on smooth interval; reject h that rounds to same x, invalid stencil, zero step. abs at 0 is explicitly not differentiability-certified. Compare one-sided first order on exp.

#### B5 — Scalar and vector root laboratory

**Dependencies:** B4,A5.

**Implementation requirements:** Implement transparent bracketed bisection and SciPy Brent/Newton and vector root adapter; use explicit sign test, midpoint, derivative failure, residual recheck and optional safeguarded method. Record observed trace kind and bounded eval count; enforce domain and scaled residual contracts.

**Deliverables:** methods/roots.py, R01–R03. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** sqrt2 residual and bracket width satisfy stated tolerances; exact endpoint and adjacent-float cases terminate; 1/x crossing domain rejected, flat derivative and no sign change reported. Vector circle/line residual <=1e-9; no claim of all roots. Exhaust budget and inspect status.

### Campaign C — Linear algebra and conditioning

#### C1 — Dense solve and backward error

**Dependencies:** A5.

**Implementation requirements:** Use SciPy dense solve with explicit matrix structure and multiple RHS, finite shape/structure checks and no inverse. Recompute residual using original A,b and document normwise error; rank/condition diagnostics with caps. Distinguish singular from ill-conditioned and candidate from accepted solution.

**Deliverables:** methods/dense.py, L01,L02, diagnostics tests. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Known 2x2 solution exact within 1e-13; seeded well-conditioned 20x20 cases residual scaled <=1e-12; singular rejected; Hilbert test shows why tiny backward error does not certify forward error. Complex Hermitian test, zero RHS and nonfinite rejection.

#### C2 — Factorizations and rank

**Dependencies:** C1.

**Implementation requirements:** Wrap LU, reduced QR, Cholesky and SVD with explicit permutation and complex adjoint conventions. Return factors and independent reconstruction/orthogonality checks; define rank cutoff and report singular spectrum; cap dimensions for full factors. Non-SPD Cholesky reports invalid structure.

**Deliverables:** methods/decompositions.py, factorization examples. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** A=P L U, Q^H Q=I, A=USVh and LL^H=A reconstructed relative error <=1e-12 on qualified well-conditioned fixtures. Rectangular rank-deficient and complex cases, repeated singular values checked by invariant not vector identity. Indefinite matrix rejected.

#### C3 — Least squares and conditioning experiments

**Dependencies:** C2.

**Implementation requirements:** Use QR/SVD-backed lstsq, no normal equations default. Report rank, minimum-norm semantics, residual and normal residual; expose condition spectrum and perturbation experiment with exact reference x. Distinguish approximate regression fit from statistical inference; do not report confidence intervals.

**Deliverables:** least squares adapter, L03, condition inspector. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Rank-one [[1,1],[2,2]] b=[2,4] gives [1,1]; inconsistent example satisfies A^H r≈0 without zero residual. Wide matrix solution orthogonal to nullspace. Perturbation changes forward error while residual remains small; singular/zero dimensions handled.

#### C4 — Dense eigenanalysis

**Dependencies:** C2.

**Implementation requirements:** Support symmetric/Hermitian eigh and general eig with explicit structure check, normalized eigenvectors, complex values and deterministic display ordering. Compute residual for each pair and orthogonality only for suitable Hermitian case; repeated modes compare subspaces and residual, not arbitrary vector sign.

**Deliverables:** methods/eigen.py, spectral example, tests. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Diagonal and rotation matrices yield correct real/complex spectra, pair residual <=1e-12; Hermitian orthogonality <=1e-12; repeated eigenspace and nonnormal case displayed without unique vector claim. Incorrect Hermitian declaration rejected; zero eigenpair scale defined.

#### C5 — Sparse direct and iterative solves

**Dependencies:** C1,C2.

**Implementation requirements:** Validate CSR/COO shapes and canonical duplicate reduction; sparse direct solve, CG for verified/declared qualified SPD, GMRES for general. For large matrices require structure provenance or bounded SPD test and label unverified assumption. Record callbacks correctly and recheck original residual; guard densification and fill risks.

**Deliverables:** methods/sparse.py, iterative.py, L04. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Tridiagonal Poisson and seeded sparse SPD agree with dense oracle on small cases; independent residual meets atol+rtol scale. Reject indefinite CG fixture unless explicit educational trial; GMRES maxiter returns nonconvergence. Duplicate COO, zero rows, malformed indices and memory guard tested.

### Campaign D — Differential equations and convergence

#### D1 — Transparent fixed-step IVP methods

**Dependencies:** A3,A5,B4.

**Implementation requirements:** Implement Euler and classical RK4 with finite scalar/vector RHS, signed direction, final shortened step, actual times and evaluation counters. Guard zero/negative magnitude, t+h=t, state overflow and excessive work. Record every accepted step within budget and separate output samples.

**Deliverables:** methods/ivp.py, O01,O02. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Exponential decay global order near 1 and 4 over declared grids; oscillator numerical energy drift reported; exact t0=tf result, reverse integration and nondividing step reach correct endpoint. Invalid RHS shape/nonfinite returns failure; cancellation safe.

#### D2 — Adaptive and stiff IVP adapters

**Dependencies:** D1,C5.

**Implementation requirements:** Wrap solve_ivp RK45/DOP853/Radau/BDF with finite effective tolerance vectors, optional Jacobian and sparsity, accepted-step trace separated from dense-output sampling. Translate failure and backend status; capture nfev/njev/nlu when returned; no fictional rejected-step count.

**Deliverables:** adaptive IVP adapter, O04. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Two-mode decay matches analytic at common grid <=1e-6 for qualified tolerance; stiff method succeeds under prescribed budget; wrong Jacobian shape and RHS domain rejected. Validate t_eval ordering and reverse integration; compare actual steps against sampled grid.

#### D3 — Event detection and trajectory diagnostics

**Dependencies:** D2.

**Implementation requirements:** Configure event direction/terminal and explicit max_step; preserve event times/states and terminal truncation. Plot phase coordinates and invariants only for declared model; handle multiple events, simultaneous times and missing event without extrapolation. Expose detection limitations for roots missed within step.

**Deliverables:** methods/events.py, O03, event docs. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** y'=1, y0=0, event y-2 at t=2 within 1e-8; terminal stops output, wrong direction not reported; forward/backward event convention tested. Multiple crossings and tangent event limitations documented. No states beyond final accepted time.

#### D4 — 1D Poisson and heat laboratory

**Dependencies:** C5,D1.

**Implementation requirements:** Assemble uniform Dirichlet Poisson, FTCS and backward Euler heat on homogeneous boundaries with sparse operator. Independent stencil residual; distinguish discrete modal and continuous solution. Stability gate for FTCS mu<=.5 and explicitly labeled unstable demonstrations; no physical domain claim.

**Deliverables:** methods/pde1d.py, D01,D02. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Poisson sine errors decrease ~4x per h halving; heat discrete modal amplification agrees step-by-step; stable FTCS and BE end time exact; unstable input refused in guarded mode. Nonhomogeneous Poisson boundary fixture verifies RHS sign; grids too small and oversized rejected.

#### D5 — Stability regions and convergence engine

**Dependencies:** B1,B2,B3,B4,B5,C3,C4,D3,D4.

**Implementation requirements:** Implement amplification functions and comparison plans with common grid/norm, predeclared slope window and all failure rows. Explicitly label estimate vs actual error; report p only positive finite errors, no cherry-picking. Time/space separation uses semi-discrete reference.

**Deliverables:** methods/stability.py, convergence.py, experiments/runner.py, S01. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Euler R(-3) magnitude 2, RK4 R(-2)=1/3, BE R(-3)=.25; contour matches analytical test. Synthetic error h^p returns p; zeros invalid; 3-level heat convergence and tolerance sweep preserve failures, method and effective parameters.

### Campaign E — Interactive workstation and publishing

#### E1 — Scientific rendering and result tables

**Dependencies:** D5.

**Implementation requirements:** Build renderer consuming immutable result arrays and masks; linked error/reference, matrix, eigen, step, root, integration, stability and field plot types; units and scientific metadata in labels. Use fixed range and invalid-gap handling; vector and raster distinction. No renderer recomputation of science.

**Deliverables:** render/spec.py, figures.py, data tables, themes. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Render all 22 examples (including rejected demonstration) to valid SVG/PNG; inspect plots for units, bounds, mask and actual trace identity. Verify line data equal stored result, log zeros annotated, matrix orientation correct; no missing font or CDN.

#### E2 — Frame-addressed numerical animation

**Dependencies:** E1.

**Implementation requirements:** Define integer frame clock and timeline, bisection/discrete refinement, quadrature samples, trajectory, stability and PDE animation; label interpolation separately. Generate deterministic numbered frames and manifests; use FFmpeg/ffprobe if installed, no mandatory video dependency for science.

**Deliverables:** render/frames.py, video.py, sample timeline. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Render 450 frame 15s/30fps example or equivalent declared profile and verify count, duration and resolution; no unrecorded trace steps. Cancel/restart without stale frames; absent FFmpeg yields structured unavailable, PNG still works. Inspect first/middle/last frames.

#### E3 — Local workspace and jobs API

**Dependencies:** A5,D5.

**Implementation requirements:** Implement loopback FastAPI server and isolated worker subprocess, workspace revision and atomic saves, cancel/timeout/manifest protocol; allowlisted artifacts, request token, Host/Origin checks and bounded request size. Expose capabilities and errors with typed schema; no server compute in request handler.

**Deliverables:** studio/app.py, jobs.py, API tests. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Two concurrent edits conflict rather than overwrite; cancellation and killed worker leave no completed artifact; invalid path, Host/Origin, token and large upload rejected. SDK/API same scientific digest and values. Native Windows spawn test required.

#### E4 — Interactive scientific editor

**Dependencies:** E1,E3.

**Implementation requirements:** Implement gallery, method-specific form, validation, run/cancel, result table and linked plots; parameter sweep builder, stale result badge, light/dark theme, keyboard access and save/clone. Browser assets local; no arbitrary script execution. Distinguish solver status, residual and reference evidence.

**Deliverables:** studio/static, browser tests, screenshot evidence. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Browser opens new Q01, edits n, runs, compares values, exports, reloads; repeats for matrix and heat examples. Rejected R02 visible, no false success. Verify actual event trace, stale revision, cancel and responsive layout with real browser offline.

#### E5 — Experiment gallery and publishing workflow

**Dependencies:** E2,E4.

**Implementation requirements:** Package all 22 editable scenarios with references and limits; add figure/video presets, export CSV/JSON/NPZ and publication manifest. Shared run hashes, captions and source provenance; demo narrative uses results not invented values. Provide headless equivalent for each UI route.

**Deliverables:** examples/, render presets, docs/STUDIO.md, export tests. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Every gallery case validates and meets its expected status; edit parameter changes numerical data, export/import round-trip preserves hash and masks. At least one real still/contact sheet and video from clean install, browser and CLI parity. R02 expected rejection test.

### Campaign F — Initial release qualification

#### F1 — Installation and offline packaging

**Dependencies:** A1,E5.

**Implementation requirements:** Provide Bash/PowerShell installers, wrappers, optional wheelhouse workflow and doctor. No admin required for Python venv; do not download extras silently. Build wheel with all schemas/static examples, clean install outside repo, no cwd assumptions.

**Deliverables:** scripts, wheel, locks, docs/INSTALL.md. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Native Windows and Ubuntu 3.11/3.12 install and run commands from path containing spaces; core import without studio; offline wheelhouse fresh venv and blocked-network run. Missing optional FFmpeg explained, no install failure. Uninstall cleanly removes venv only.

#### F2 — Headless SDK and ecosystem exchange

**Dependencies:** E5,F1.

**Implementation requirements:** Complete CLI parity, neutral exchange manifest, CSV/NPZ/JSON with units, shapes, hashes and algorithm semantics. Provide AetherGrid table, MathStudio scene-compatible neutral series and Scholar evidence packet; no unobserved native API claim. SDK examples independently runnable.

**Deliverables:** cli.py, exchange/, docs/SDK.md, CLI.md, EXCHANGE.md. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** All documented commands work from installed wheel; invalid input exit 2, failed root exit 3, missing optional exit 4; round-trip portable data retains scientific hash. Mock native adapter explicitly marked fixture; actual neighbor integration unverified unless tested.

#### F3 — Scientific regression and adversarial qualification

**Dependencies:** F2.

**Implementation requirements:** Run independent analytic references, property tests, deterministic replay, metamorphic scaling/permutation tests, malformed and boundary suite, event and stability falsifiers. Reference oracle not identical production call; retain minimized failures. CI native OS matrix and real browser, video lane.

**Deliverables:** tests, CI workflow, evidence ledger. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** All hard scientific gates in A–F and executable references pass; no skip hiding core failure, no test weakening. At least 100 seeded property examples per applicable family, raw results pinned to revision. Actual CI jobs observed before release claim.

#### F4 — Performance, dependency and provenance review

**Dependencies:** F2.

**Implementation requirements:** Measure dense/sparse, ODE, sweep, render and worker startup workloads; compare equivalent raw SciPy baseline and transparent method only where semantics match. Report median/p95, memory, versions and workload; SBOM and third-party notices, verify offline assets and package files.

**Deliverables:** benchmarks/, SBOM, NOTICE, report. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Reproduce benchmark with raw records and correctness gate before timing; no unobserved target called achieved. Every distributed asset has license/provenance; missing mandatory dependency or incompatible license blocks. Report optional exclusions with rationale.

#### F5 — Initial release closure

**Dependencies:** F3,F4.

**Implementation requirements:** Reconcile requirement ledger, actual CI commit, artifact checks, user guide and release limitations; independent assurance pass attacks convergence, residual, native packaging and trace claims. Preserve failed cases and exact commands; produce v1.0 candidate only if all hard gates verified.

**Deliverables:** release checklist, evidence manifest, README, handoff. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** All A–F prerequisites reachable and verified or explicit approved deviation, clean install and actual E2E evidence. No hidden advanced extras required. Unknown evidence remains UNVERIFIED; stop with partial disposition rather than declare release. Record commit/tag only with authority.

### Campaign G — Precision and validated numerical analysis

#### G1 — Arbitrary-precision numerical context

**Dependencies:** F5.

**Implementation requirements:** Add optional mpmath adapter for finite scalar roots, integrals and selected dense examples. Precision explicit decimal digits, parse source strings before float conversion, use scoped context or isolated process; preserve decimal result and rounding provenance. No global mutable precision leakage.

**Deliverables:** advanced/precision.py, precision fixtures. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** 1/7 at 50 digits and sqrt2 reference compare to independent decimal/Fraction calculation; two concurrent precision settings isolated. Input already rounded binary64 labeled as such. Missing extra gracefully rejected, no silent float fallback.

#### G2 — Floating-point error and compensated reductions

**Dependencies:** G1,C1.

**Implementation requirements:** Provide naive/pairwise/compensated/reference sum comparison, scaled norms and cancellation experiment; document representability, ulp, overflow and subnormal behavior. Reuse math.fsum where applicable; no guarantee of exact sum. Componentwise backward error with zero denominators.

**Deliverables:** advanced/roundoff.py, error atlas. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** [1e16,1,-1e16] distinguishes naive and fsum; exact Fraction sums on 100 bounded arrays, scaled norm avoids overflow on representable case. Underflow/overflow flagged, signed zero semantics preserved. Compare backward error original equation, not transformed residual alone.

#### G3 — Bounded interval and ball arithmetic

**Dependencies:** G1,A3.

**Implementation requirements:** Qualify optional python-flint Arb for supported rational, polynomial and elementary operations; exact decimal/rational input semantics, outward enclosure, precision and domain. Interval division crossing zero rejected, no mpmath findroot enclosure claim. Separate ball result from statistical interval.

**Deliverables:** advanced/enclosures.py, capability and proof-boundary docs. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Known rational and sqrt enclosures contain independently computed high-precision reference; width shrinks for well-conditioned examples with precision. Invalid domain and zero-containing divisor rejected; backend unavailable is unsupported. Test actual outward rounding and conversion on both OS before advertising certification.

#### G4 — Validated bracket isolation

**Dependencies:** G3,B5.

**Implementation requirements:** For bounded univariate polynomial or monotone interval function, use interval sign/range tests and bisection with explicit existence/uniqueness premises; retain undecided cells and caps. Do not equate small residual or interval containing zero with existence; sign-change proof needs continuity.

**Deliverables:** advanced/root_isolation.py, certificates. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** x²-2 positive interval isolates root with sign endpoints and derivative interval excluding 0; even root not falsely discarded or certified. Pole and unresolved derivative reported unknown. Verify endpoints against exact rational sign for polynomial fixtures.

#### G5 — Precision escalation and comparison lab

**Dependencies:** G2,G4,D5.

**Implementation requirements:** Add user-selected precision ladder and tolerance budgets, compare float64/high-precision/ball results on cancellation and ill-conditioned fixtures; distinguish agreement from certification. Preserve all attempts and method changes, prohibit auto switching that changes semantics without recording.

**Deliverables:** precision experiment plans, editor panels, exports. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Same decimal input at 30/60/100 digits produces recorded convergence table; unresolved cases remain unresolved, explicit ball enclosure separate. Float64 comparison never called exact. Reproducible export and unavailable-backend tests.

### Campaign H — Advanced integration and approximation

#### H1 — Improper and oscillatory quadrature

**Dependencies:** F5,B2.

**Implementation requirements:** Qualify supported infinite interval transforms and SciPy weighted oscillatory integration with explicit convergence assumptions, tail behavior and endpoint singularities. Do not reinterpret divergent integral as principal value. Report warnings, subdivisions and errors only as exposed.

**Deliverables:** advanced/quadrature.py, cases. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** exp(-x) on [0,∞)≈1, 1/sqrt(x) on [0,1]≈2 under declared integrable singularity, divergent 1/x from 0 not accepted. Oscillatory sin integral analytic at declared frequencies; forced budget failure preserved.

#### H2 — Multidimensional integration and QMC

**Dependencies:** H1,A5.

**Implementation requirements:** Add bounded tensor Gauss quadrature and seeded scrambled Sobol for boxes (dimension caps, powers of two, explicit transforms and Jacobians). Separate deterministic quadrature error from random-scramble replicate variability; no iid SE for individual QMC points. Track seed streams and evaluations.

**Deliverables:** advanced/multidim.py, experiments. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Product polynomial integrates analytically in 2D/3D; exact volume scaling; QMC seeded reproducibility and independent scramble groups. Reject invalid dimension/bounds, nonfinite integrand, budget overflow; report uncertainty only from qualified independent replicates.

#### H3 — Advanced splines and rational approximation

**Dependencies:** B3,F5.

**Implementation requirements:** Support smoothing spline with explicit smoothing parameter and weights, periodic spline with endpoint match, and bounded rational approximation via qualified algorithm with denominator/pole diagnostics. Differentiate fit from exact interpolation and inference; evaluate on held-out grid.

**Deliverables:** advanced/approximation.py, docs. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Periodic sine value/derivative continuity at seam; smoothing parameter changes residual on fixed data, no stochastic interpretation. Rational test 1/(1+x²) and pole crossing rejected. If algorithm cannot certify no pole, label sampled diagnostics only.

#### H4 — Spectral approximation and differentiation

**Dependencies:** B4,H3.

**Implementation requirements:** Implement Chebyshev nodes/basis and derivative evaluation; FFT periodic differentiation with declared normalization, endpoint not duplicated, real/complex Nyquist convention and aliasing caveat. Reuse NumPy/SciPy FFT; nonperiodic functions not silently wrapped.

**Deliverables:** advanced/spectral.py, spectra plots. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Derivative sin(kx) matches analytic on periodic grid to 1e-10 for resolved k; Chebyshev polynomial derivative exact within tolerance. Aliased frequency and Nyquist real derivative convention explicitly tested. Nonuniform sample rejection.

#### H5 — Approximation and integration research suite

**Dependencies:** H2,H4,G2.

**Implementation requirements:** Integrate multidimensional, spectral and advanced approximation panels; compare error vs work and memory under fixed domain/accuracy. Provide analytic and high-precision oracle cases when G installed; preserve failure and method applicability, no runtime dependency on optional precision for basic H.

**Deliverables:** experiment gallery, reference reports. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** All H methods run or explicitly unavailable according to extras; comparison includes endpoints and off-grid points, numerical vs analytic values, evaluation count. Same accuracy metric across methods, no claim of general spectral convergence for nonsmooth functions.

### Campaign I — Sparse and matrix-free numerical methods

#### I1 — Sparse operator and matrix-free API

**Dependencies:** F5,C5.

**Implementation requirements:** Introduce LinearOperator-backed trusted SDK callbacks with shape/dtype and adjoint contracts; declarative structured operators for portable problems, no serialized Python closures. Estimate memory and avoid materialization; adjoint tests for supported algorithms.

**Deliverables:** advanced/operators.py, SDK docs. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Tridiagonal operator matvec and rmatvec match explicit CSR on 100 seeded vectors; matrix-free solve matches dense fixture, reject wrong shape and missing required adjoint. Large operator proves no dense allocation via instrumentation.

#### I2 — Preconditioners and Krylov research

**Dependencies:** I1.

**Implementation requirements:** Wrap Jacobi, ILU and optional PyAMG with method compatibility; preconditioner setup and solve time separately measured. CG preconditioner must be SPD or explicitly unsupported; GMRES restart and callback semantics pinned. Original residual checked, no default preconditioner claims.

**Deliverables:** advanced/preconditioners.py, benchmark. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Poisson and nonsymmetric fixtures meet same original residual target with/without preconditioner; zero diagonal and ILU failure handled. Compare iterations, setup and total time, no speed claim from iterations alone. Missing PyAMG leaves baseline intact.

#### I3 — Sparse eigenvalues and singular subspaces

**Dependencies:** I1,C4.

**Implementation requirements:** Wrap eigsh/eigs/svds with k<n guards, shift-invert cost and convergence exceptions; sort values and preserve partial candidates. Check independent residual, orthogonality and subspace where justified. No dense hidden fallback for large input.

**Deliverables:** advanced/sparse_spectral.py, examples. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Diagonal sparse spectrum known, path Laplacian eigenvalues analytic, residual accepted at stated tolerance. Repeated eigenvalues compare span; partial ARPACK nonconvergence shown. Reject invalid k, singular shift and unsupported complex selection.

#### I4 — Structured systems and iterative refinement

**Dependencies:** I2,G2.

**Implementation requirements:** Add banded/tridiagonal solver and iterative refinement using original residual and higher precision where qualified; explicit band-storage convention, factor reuse only for matching matrix digest. Compare backward/forward error and stagnation; no automatic precision promise.

**Deliverables:** advanced/structured.py, fixtures. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Banded system equals dense on small cases; cached factor invalidated on matrix change; refinement improves or reports stagnation on predeclared cases. Singular banded and incompatible RHS rejected. Memory scales with bandwidth in measured bounded fixtures.

#### I5 — Sparse research and scalability laboratory

**Dependencies:** I3,I4.

**Implementation requirements:** Add sparse structure visualizations, convergence trace types, controlled size/bandwidth and conditioning experiments; demonstrate preconditioned versus unpreconditioned at equal residual and include factor setup. Capture memory and sparse fill; no matrix screenshots imply dense storage.

**Deliverables:** sparse lab, benchmark protocol. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Run sizes 1k/10k and bounded 100k sparse if resource allows; verify residual and no hidden densification; failed cases retained. Export operator metadata and actual residual history. Report machine and raw timing, no universal superiority.

### Campaign J — Advanced nonlinear and time integration

#### J1 — Advanced nonlinear systems

**Dependencies:** F5,B5,C5.

**Implementation requirements:** Support scaled trust-region root/least-squares interfaces via SciPy, sparse Jacobian and bounds only for least squares, distinguish residual root from local minimizer. Derivative audit via finite differences; report rank and scaling, no claim of global solution.

**Deliverables:** advanced/nonlinear.py, docs. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Known coupled system solved within tolerance; inconsistent equations return nonzero-residual candidate not root; rank-deficient and bound-active fixtures; scaling transformation preserves mathematical root. Jacobian shape and callback limits tested.

#### J2 — Implicit and stiff integration research

**Dependencies:** J1,D2.

**Implementation requirements:** Expose Jacobian/sparsity, method tolerances, linear stability and stiffness indicators; compare Radau/BDF vs explicit at common sampled reference and error target. Optional external integrator only if independently installed and qualified. No DAE equivalence claim.

**Deliverables:** advanced/stiff.py, work-accuracy tests. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Linear stiff reference matches exact matrix exponential within declared error; Jacobian wrong sign/shape detection and solver failure. Include evaluation/factorization counts and actual sampled error; no fabricated rejected steps or universal stiffness threshold.

#### J3 — Structure-preserving time integration

**Dependencies:** D1,F5.

**Implementation requirements:** Implement velocity Verlet for separable Hamiltonian with declared mass and conservative forces; compare RK4 and Euler, time reversal and energy drift. Symplectic property is method-specific, not exact energy conservation. Guard nonseparable or dissipative problems.

**Deliverables:** advanced/hamiltonian.py, oscillator study. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Harmonic oscillator convergence second order, forward/backward reversibility within floating tolerance, bounded energy error on specified stable step and horizon. Unstable dt and invalid force domain rejected. No guarantee for arbitrary Hamiltonian.

#### J4 — Boundary value and continuation methods

**Dependencies:** J1,J2.

**Implementation requirements:** Wrap SciPy solve_bvp for bounded first-order systems and boundary residual; parameter continuation with explicit previous solution and branch identity, step control and failure reporting. Multiple branches/folds not automatically found; no silent interpolation outside solved mesh.

**Deliverables:** advanced/bvp.py, continuation examples. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** y''=-pi²sin(pi*x), zero boundary yields sin(pi*x) error <=1e-5; independent BC residual; failure max nodes preserved. Simple parameter family follows known solution; alternate initial guesses recorded, no uniqueness claim.

#### J5 — Time and nonlinear research workbench

**Dependencies:** J2,J3,J4.

**Implementation requirements:** Create work-accuracy plots, stability and conserved-quantity diagnostics, continuation branch panels and event annotations; distinguish numerical drift vs physical dissipation. Common reference times and units, accepted steps not sampled points.

**Deliverables:** advanced gallery, editor, data export. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Compare stiff and nonstiff cases using same true error; show nonconvergent BVP as failure, no truncated branch hidden. Export full trajectory and actual step sequence, reference norms and budget. Browser/SDK parity verified for each method family.

### Campaign K — PDE and finite-element numerical laboratory

#### K1 — 2D manufactured elliptic PDE

**Dependencies:** F5,D4,I2.

**Implementation requirements:** Implement bounded rectangular finite-difference Poisson for Dirichlet boundary, sparse Kronecker or stencil assembly; axis orientation and spacing explicit; independent residual and manufactured reference. No unstructured geometry or CFD claims.

**Deliverables:** advanced/pde2d.py, fixtures. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** sin(pi*x)sin(pi*y), source 2pi²u, second-order observed grid convergence; unequal hx/hy and nonzero boundary test; transpose/orientation verified; sparse memory guard rejects oversized dense request.

#### K2 — Conservative diffusion and mixed boundaries

**Dependencies:** K1,D4.

**Implementation requirements:** Implement cell-centered finite-volume scalar diffusion with positive piecewise coefficient and harmonic interface conductance, Dirichlet/Neumann/Robin sign conventions, pure Neumann compatibility/gauge. Explicit stability uses actual row conductance/cell capacity. Domain engines own physical coefficients.

**Deliverables:** advanced/diffusion.py, balance diagnostics. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Layered slab analytic constant flux and resistance; isolated zero-flux transient total mass conserved to scaled tolerance; incompatible Neumann RHS rejected, gauge explicit; boundary cell stability counterexample tested. No unphysical clipping.

#### K3 — Finite-element numerical experiments

**Dependencies:** K1,K2.

**Implementation requirements:** Qualify optional scikit-fem P1 triangle assembly for scalar Poisson with conforming mesh and tagged Dirichlet boundary, affine map orientation and quadrature rules. Reuse Geometry for future mesh exchange, validate mesh rather than silently repair; no general structural mechanics claim.

**Deliverables:** advanced/fem.py, mesh exchange. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Manufactured smooth solution L2 error order ~2 and H1 ~1 on declared refinement; constant/linear patch test; degenerate triangle and missing boundary tag rejected. Optional backend tests native Windows/Ubuntu; absent extra is unsupported.

#### K4 — PDE refinement and a posteriori diagnostics

**Dependencies:** K2,K3,H4.

**Implementation requirements:** Provide separate mesh/time refinement, residual indicator and discrete balance, reference field alignment and error norms with quadrature; no indicator called rigorous bound unless constants and hypotheses verified. Optional FEM mesh refinement only qualified family; record mesh and element count.

**Deliverables:** advanced/pde_analysis.py, report tools. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Manufactured scalar diffusion study separates time and space orders, nonnested meshes compare on common physical points; conservation residual matches independent flux sum. Zero-error and unresolved convergence labeled; all failed levels included.

#### K5 — Field exchange and numerical PDE authoring

**Dependencies:** K4,E5.

**Implementation requirements:** Export scalar fields with coordinates, association (node/cell), boundary tags, units, validity, time grid and mesh hashes; interactive mesh/field, contour and flux views, animate actual states. Domain-specific electromagnetic/thermal/flow equations not imported implicitly.

**Deliverables:** field exchange schema, editor, examples. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Round-trip rectangular field and triangle mesh preserves orientation, tags and units; actual frame export with fixed color scale and masked invalid values. Native adapters remain qualification tasks; neutral consumers verified with fixture parser. No interpolated frames labeled solver states.

### Campaign L — Ecosystem services and research qualification

#### L1 — Reusable solver service and compatibility contracts

**Dependencies:** F5,K5,I5,J5,G5,H5.

**Implementation requirements:** Stabilize public versioned SDK and neutral exchange, method capability negotiation, array ownership, cancellation and reproducibility. Add adapters for actual observed neighbor APIs only after read-only inspection; no circular dependency or neighbor modification. Maintain compatibility matrix keyed to revision.

**Deliverables:** sdk compatibility suite, integration docs. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Contract tests for Grid tables, MathStudio numerical scene series, Scholar evidence and solver consumers; unavailable repositories explicitly marked unverified. Golden old schema round trip and version rejection; optional missing engine does not break standalone mode.

#### L2 — Bounded parallel and accelerated execution

**Dependencies:** L1,I5.

**Implementation requirements:** Profile hotspots before adding Numba or CuPy optional backend for selected fixed-grid/vector kernels; no GPU mandatory, explicit backend selection, dtype and tolerance parity, thread budget. Parallel sweeps preserve ordered child IDs and independent seed streams; avoid nested BLAS oversubscription.

**Deliverables:** advanced/accelerate.py, parallel runner. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** CPU serial vs parallel result parity, cancellation and no stale publication; optional GPU verified on actual hardware with CPU error comparison and separate transfer timing. Absent hardware marks lane unverified, CPU remains functional; no fabricated performance win.

#### L3 — Resumable research and evidence bundles

**Dependencies:** L1,L2.

**Implementation requirements:** Persist immutable sweep children, validated manifest/digest and environment; resume only exact compatible configuration. Provide research report generator with failure counts and declared error norm, reference provenance and measured slope; attach Scholar packet and video stills without overstating certainty.

**Deliverables:** research bundle, resume and provenance tests. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Interrupt after two of four children, resume completes only missing children; corrupt child and changed solver version invalidate reuse. Recomputed aggregate matches independently assembled table, missing values not silently omitted. Cross-platform replay tolerance stated.

#### L4 — Advanced packaging, performance and licenses

**Dependencies:** L2,L3.

**Implementation requirements:** Qualify all advertised extras individually on native OS, preserve CPU-only minimal build; lock dependencies and asset provenance, benchmark actual scale with equivalent baseline, memory and error. Separate unavailable GPU/FEM/precision lanes and provide exact reproduction commands.

**Deliverables:** advanced CI, SBOM, benchmark evidence. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Every advertised feature has observed compatible install/runtime or marked unsupported; no green core CI used as proof of optional feature. Benchmark raw records include warmup, sample count, hardware/BLAS and original residual. Licenses verified for distributed assets.

#### L5 — Final research edition closure

**Dependencies:** L4.

**Implementation requirements:** Re-audit all A–L packages and scope, reconstruct dependency DAG and claim ledger, independently attack strongest accuracy/portability/performance claims; compare old release behavior and schema compatibility. Produce versioned release candidate, complete docs and next-step limitations only after observed evidence.

**Deliverables:** final evidence manifest, release notes, assurance report. Include scoped unit/reference/adversarial tests and update contracts and evidence ledger.

**Acceptance criteria:** Exactly 60 subcampaigns closed with applicable evidence, all hard gates observed or user-approved scoped deviation; no optional untested capability advertised verified. Current head CI and actual export artifacts checked. Do not merge/tag/deploy without authority; preserve partial state if blocked.

## 7. Engineering execution, verification and operational gates

### 7.1 Delivery sequencing

A1–A5 establish the package and scientific types before methods. B/C can proceed independently once their dependencies close; D1 uses B4 and D2 uses C5; D5 is the integrated numerical checkpoint. E1/E3 may proceed independently after D5, then E2/E4/E5 integrate. F1/F2 qualify real packaging and interchange; F3 and F4 independently test science and operational evidence; F5 is the only initial release gate. In the first half of the proposed sprint prioritize core/SDK and reference checks, in the second prioritize editor and integrated qualification. Do not spend the first half on UI decoration, extra solver languages, external services or acceleration. This is a recommended execution order, not an observed completion schedule. If the time budget is insufficient, report the exact remaining packages rather than declare a smaller product complete. Advanced G–L remain independently scoped, each starting from verified F5; follow the explicit DAG rather than pretending campaigns are all parallel. Never require precision, FEM, GPU or separate Aether apps to run the initial release.

Each package has an evidence record with fields `{package_id, requirements, candidate_commit, state, test_commands, test_artifact_hashes, expected, observed, independent_oracle, scope, limitations, failures, next_action}`. Distinguish observed remote CI, local runtime, static inspection, analytic derivation and future intended behavior. Tests covering same backend and same formula are not independent; report common-cause dependency. For proof of a formula provide assumptions and derivation; for implementation evidence combine analytic references, independent residual calculations, small exhaustive/randomized checks and differential tests. No automatic promotion of an evidence record on a subsequent commit: revalidate changed contract and dependent gates. Preserve previous accepted evidence and failed witness with superseding record. On failure identify earliest invalidated package, fix the minimal causal defect, rerun affected and dependent gates; stop repeating unchanged failed repairs after three attempts. Do not weaken tests to green or hide failures with skip/xfail unless approved as non-applicable and documented. No external mutation in this handoff. Implementation session must separately respect authority for PR/merge/release.

### 7.2 Test matrix and independent verification

- Unit tests for each typed model, boundary, numeric result and status transition. Scientific tests cover signed/reversed/zero intervals, monotone and duplicate knots, overflow-safe bracket signs, adjacent float midpoint, nonrepresentable derivative steps, singular and rank-deficient systems, Hermitian declaration errors, sparse duplicate accumulation and malformed indices, complex eigenpairs, terminal event and time direction, explicit diffusion CFL edge and boundary values. Verify that fixture errors are not mistaken for backend failures. Include zero arrays, zero RHS, empty and singleton cases with documented admissibility; reject zero-dimensional matrices unless the contract explicitly defines their result.
- Analytic references: Q01–Q04, P01–P04, R01–R03, L01–L04, O01–O04, D01/D02 and S01. Test polynomial integrals with rational oracle and Gauss moments independently of backend implementation. Use hand-derived exact solutions for 2x2 matrices and rank-one least squares, manufactured x for random SPD, exact eigenspaces for rotation/diagonal, analytic IVPs, discrete modal heat factor and continuous sine mode. Estimate numerical order from predeclared grids; convergence checks are specific to those regimes. Compare small sparse operators to explicitly constructed independent dense stencils; derive RHS from exact solution. For future FEM use analytic/manufactured fields and an independent integrated residual, not the assembly routine as oracle.
- Property/metamorphic: sign reversal and interval splitting; affine function exactness; knot permutation rejected until explicitly sorted; linearity where supported; scalar scaling of A,b and unit changes; permutation of rows/columns with consistent transforms; conjugate/Hermitian identities; QR/SVD residual and subspace invariance; deterministic seed replay and time reversal only for qualified method; monotonic refinement where analytically justified. Use Hypothesis and seeded generators; record seed and shrunk examples; at least 100 valid cases per applicable family and targeted invalid families. Keep random testing separate from proofs. Include zero-reference relative error undefined, true residual vs preconditioned, rank-threshold sensitivity, nearly singular and nonnormal examples.
- Integration: SDK/CLI/browser parity on same immutable problem and result; save/reload and manifest tamper; network disabled; test no pickle; malicious ZIP, path traversal, symlink, invalid Host/Origin, stale edit; worker cancellation, process death, timeout and interrupted export; missing FFmpeg/backend; ensure partial result and error accurately displayed. UI browser tests use actual installed application with Chromium and no CDN. Test two tabs stale edit and browser reload. Video actual frame count and final artifact probe; export manifest linkage and first/middle/last-frame inspection. Do not accept mocked FFmpeg in final video gate.
- Qualification matrix: Ubuntu + Windows, Python 3.11 and 3.12 core unit/reference/property tests; installed wheel SDK/CLI and clean venv tests on each; browser e2e at least one supported Python per OS; FFmpeg lane with real encoder on both OS; offline wheelhouse lane; advanced optional extras only when relevant campaign reached. Test code paths on native OS, not just WSL. Pin GitHub Actions to reviewed commit hashes and dependencies to reproducible locks. Scoped PR CI fast path during development, full matrix at F5/L5 and any cross-platform-sensitive change. GitHub artifacts include test reports, scientific results, screenshots, manifests, video evidence, benchmark JSON and environment. Green workflow from older revision cannot close current gate. Avoid mandatory internet at runtime; initial dependency preparation can use package download with explicit user choice.

### 7.3 Performance targets and measurement protocol

Targets below are proposed engineering budgets, not measured performance or claims. Reference host: modern x86-64 4 physical cores, 16 GB RAM, SSD, CPU only, one BLAS thread unless noted. Also run a constrained 2-core/4 GB smoke profile. Record actual CPU model, RAM, OS, Python, BLAS implementation/threads, SciPy/NumPy versions, compilation flags for any accelerated code, seed, data generator, numeric tolerance, matrix structure, method options, warm/cold state and result hash. Exclude network downloads from runtime metrics and report installation separately. No speed claim without correctness gate and equivalent semantics. Benchmark at least five warmups for short cases where practical and 20 independent timed repeats; for longer tasks at least five repeats with stated limitations; report median, p95 (small sample caveat), min/max and actual measurement method. Use perf_counter; peak process RSS where available, Python tracemalloc only for Python allocations and clearly labeled. Measure process startup, validation, solve, postcheck, serialization and render separately as well as end-to-end. Use identical input arrays and tolerances for raw SciPy baseline and adapter, count postchecks separately; raw SciPy does not provide equivalent provenance, so do not claim superiority or compare unequal scopes. Large matrix condition estimation can dominate solve; allow explicit diagnostic budget with `unverified` condition, never silently omit required diagnostics. Performance budget failure leads to profiling or explicit scoped limitation, not relaxed numerical acceptance.

| Workload | Target / resource limit | Verification metric |
|---|---|---|
| Scalar root, smooth bounded analytic function, 100 evals | <100 ms warm SDK | same residual and bracket policy |
| 100k sampled trapezoid, binary64 | <250 ms warm SDK | independent contribution sum, no dropped samples |
| 10k interpolation nodes / 100k evaluation points PCHIP | <1 s | identical domain and values |
| Dense 256x256 solve one RHS | <1 s with diagnostics | independent backward error, no inverse |
| Sparse SPD tridiagonal n=10k direct solve | <1 s, <256 MB incremental | sparse residual, no dense allocation |
| IVP 2D smooth oscillator, 10k output samples | <2 s | analytic common-grid error |
| 1D heat 256 cells/1000 steps | <3 s, bounded output selection | exact declared grid/step count, modal reference |
| 30-child small convergence sweep | <20 s | no missing child or stale digest |
| 1920x1080 plot | <2 s warm render | correct data, units and mask |
| Local browser startup | <5 s warm / <15 s cold | installed browser-ready UI, no network |
| 450 1080p video frames | measure, target <180 s reference host | actual frame count/duration/resolution |
| I5 sparse 100k unknowns | measure with configured memory ceiling | original residual, explicit method and preconditioner |

Large jobs must preflight memory using dimensions, dtype, sparse nnz, output shape, number of frames and concurrent children; do not assume exact sparse fill-in size. Use process-level limits where supported, cancellation/timeout and a conservative ceiling when not. Provide preview smaller only by explicit user-selected resolution or distinct preview mode; never reduce scientific solve silently. Default A–F 256 MiB data budget per job, 30 s preview and 120 s normal budget (configurable; advanced workloads may raise with explicit user action), 1 worker. Video separate render budget with disk estimate and free-space check. Reject excessively large shape before multiplication overflow (Python ints for products). For benchmarking avoid timing hidden sample downsampling; report actual dimensions. CPU is the reference path; GPU optional L2 only if profiling justifies and actual device parity/performance observed.

### 7.4 Installation and operating instructions to implement

Windows PowerShell from repository root (actual paths must match scripts):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
.\scripts\numerics.ps1 doctor
.\scripts\numerics.ps1 new --template root-sqrt2 --out root.json
.\scripts\numerics.ps1 solve root.json --out results\root
.\scripts\numerics.ps1 serve --workspace workspace --port 8777
```

Ubuntu from repository root (Python 3.11/3.12 and venv support already installed):

```bash
bash scripts/install.sh
bash scripts/numerics.sh doctor
bash scripts/numerics.sh new --template root-sqrt2 --out root.json
bash scripts/numerics.sh solve root.json --out results/root
bash scripts/numerics.sh serve --workspace workspace --port 8777
```

Installer creates local `.venv`, validates interpreter, installs pinned wheels/extras and package with controlled flags, refuses wrong ABI rather than fallback to unpinned build. Scripts use quoted repository-relative paths, propagate errors and exit codes, work from any documented cwd, no administrator requirement, no remote script execution. `--wheelhouse PATH` / `-Wheelhouse PATH` mode uses `pip --no-index --find-links`, hashes checked against actual lock for target OS/Python, includes application wheel and build-independent dependencies. Document explicit preparation with `pip download` for matching platform and package wheel built under qualified environment; no guarantee a Linux wheelhouse works on Windows. Local static assets/fonts shipped in wheel. Launch browser at http://127.0.0.1:8777/ only after readiness; port configurable, no conflict with other Aether apps by default. Stop Ctrl+C; worker termination verified. FFmpeg and ffprobe separately installed via trusted local package or path, no auto-download; doctor reports codec support and version. Core works offline and without FFmpeg. Optional G–L extras documented with separate install and qualification commands. No arbitrary Python project imports; trust SDK callbacks explicitly. Preserve user workspaces on reinstall; uninstall instructions delete `.venv` only unless user chooses otherwise.

### 7.5 Licensing and provenance

Proposed Apache-2.0 original code; inspect existing LICENSE before change, obtain owner confirmation if conflicting. Review actual resolved dependencies and distributions, not assumptions from project brand. NumPy/SciPy generally BSD-family, Pydantic MIT, Matplotlib PSF-based, mpmath BSD-family, optional scikit-fem, PyAMG, python-flint, Numba/CuPy and their native libraries each require exact distribution license review. Record package/version/source URL, artifact SHA-256, license/SPDX, modifications and notice obligations. BLAS vendor, compiler runtime, font licenses and optional codec distributions matter. Do not bundle FFmpeg or codecs by default; local executable use does not authorize redistribution. If dependency license incompatible with intended product, isolate optional external adapter or choose permissive alternative; never silently strip notices. Use synthetic analytic data and original code for gallery. User-supplied datasets require source/license fields where known; export can preserve data attribution without automatically publishing files. No third-party model assets needed. Generate SPDX/CycloneDX SBOM for installed core and separate extras, record vulnerability scan date and offline limitations. Security review scoped to local loopback and file ingestion; cloud auth, multi-tenant infrastructure, Kubernetes and enterprise operational controls N/A with rationale. No production, commercial or SOTA certification claimed by this document.

## 8. Ecosystem exchange contract

Neutral `aether.numeric.exchange/v1` bundle: `manifest.json` with `producer`, version/revision, problem/result digests, algorithm ID, effective tolerances, backend, evidence/acceptance, field and axis descriptors, units, associations, source/reference provenance, artifact hashes and optional `consumer_hints`; arrays in NPZ, table CSV plus schema, optional SVG/PNG/video and captions. Consumer must validate version, bytes, dtype/shape/order, units, masks and declared status before interpreting. Unknown future fields in presentation can be ignored; unknown scientific semantics rejected. No pickled functions, executable model source or arbitrary imports. Reference values distinguished from computed outputs. Result failures remain failures after exchange. Provide portable examples and independently written consumer fixture.

- AetherGrid: table rows for sampled nodes, coefficients, errors, residuals, comparison results; units in sidecar and explicit validity flags; no hidden column sorting or automatic formulas. Native adapter pending actual Grid API access.
- AetherMathStudio: export sampled function, curve, vector field, scalar mesh/trajectory and numerical experiment metadata; optional scene adapter only after inspecting its actual schemas and comparing domain, node count, orientation, masks, parameter semantics and result hash. Maintain MathStudio standalone behavior; its broad authoring stays independent. Do not replace its existing solver methods in this session.
- AetherScholar: evidence package with claim scope (numerical reference result vs observed run), problem specification, assumptions, equations, citations, revision, backend versions, test and export hashes; no fabricated DOI, quote or verification status. Scholar owns claim/source linking and literature ingestion.
- Physics/Fluid/Thermo/Electromagnetics/Bio/Materials/Circuit/Control: provide solver SDK (dense/sparse, IVP, root, interpolation, generic PDE stencils when applicable), diagnostics with original problem scaling, optional factor reuse keyed by exact matrix identity; each domain owns governing equations, constitutive parameters, geometry, conservation checks and specialized boundary conditions. Do not exchange a discretized state without its association/time/units. No claim that generic solvers cover Maxwell, Navier–Stokes, stiff DAE, multibody or quantum dynamics without qualification. Circuit MNA stays separate; no ODE wrapper presented as DAE support.
- Optimization and Statistics: solver primitives, derivatives, least squares and conditioning only; optimization retains objective/constraint and optimality semantics, Statistics retains likelihood/inference/uncertainty. AetherNumerics' least-squares result is not an inferential regression report. Graph and Geometry retain topology, robust predicates and network/mesh construction. Atlas retains GIS/CRS. Economics/CIVITAS retain domain model and accounting. Optional adapters cannot introduce circular runtime requirements or modify neighbors.

Version compatibility tests use pinned actual repository revisions when accessible, and mock neutral fixture consumers separately labeled when not. AetherNumerics core service must remain importable alone. Future unified ecosystem dependency migration requires explicit separate authorization, parity tests and release strategy. Do not mistake matching field names for semantic compatibility. No use of private implementation details without declared adapter contract.

## 9. AGENTS.md — complete initial repository instructions

```markdown
# AetherNumerics agent instructions

## Objective and authority
Implement the approved AetherNumerics Master Implementation Handoff, A–F first, G–L only when explicitly instructed. This project is local-first, CPU-capable, Windows/Ubuntu-compatible numerical SDK and workstation. No mandatory external service, GPU, Blender or Node build. Do not modify neighboring repositories. Follow existing repo instructions where compatible; surface conflicts with the handoff. Do not commit, push, merge, tag, release or change license without applicable user authority.

## Workflow
1. Inspect actual branch/head, code, tests, CI and manifests. Record baseline and reconcile stale checkpoints, not assume a blank repo.
2. Maintain package DAG and requirement/evidence ledger, choose next ready subcampaign. Core code first, then editor/exports/packaging. Keep changes scoped, complete real behavior, no TODO placeholders or speculative infrastructure.
3. Reuse NumPy/SciPy and optional qualified libraries. Small transparent methods only where educational traces or independent references justify them. Preserve method-specific domains and exact result schema.
4. Execute scoped tests and independent oracles. Record commands/environment/current revision, expected/observed results, failures. Run adversarial checks before claiming pass; preserve counterexamples. Fix earliest causal defect and rerun dependent gates. Do not lower scientific tolerances merely to make tests pass.
5. Run full native OS matrix at F5/L5 and cross-platform-sensitive changes. Actual CI and artifacts required; no passing claim from workflow configuration alone. Keep release candidate evidence tied to exact revision.
6. Stop with explicit PARTIAL/BLOCKED when evidence missing; no fabricated results, benchmark claims, independent agents, completion, empirical validation or SOTA.

## Scientific invariants
Finite typed values, explicit masks, no silent coercion or precision change. Preserve original problem data, units, effective tolerances and resource budgets. Distinguish termination, residual acceptance, estimated error, forward error and certificate. Root sign-change requires continuity assumption; residual not proof of root existence/uniqueness. Linear solves recompute residual from original A,b; condition and rank separate. Never form inverse for solves. Use adjoints for complex algebra. Repeated eigenvectors compare subspaces. CG only compatible SPD. Adaptive samples are not accepted steps. Never invent trace or solver history. No stability = accuracy conflation. PDE boundaries, grid orientation and discrete vs continuum error explicit. No silent clipping, snapping, densification, extrapolation or invalid-state repair. Render only actual data; label presentation interpolation.

## Repository and interface
Python src layout; core independent of UI; SDK/CLI/server share registry and validation. JSON strict schemas; no eval/exec, pickle, arbitrary code or unsafe path. Loopback-only UI, session token, workspace confinement; subprocess budget and cancel. Atomic output and hash verification, no hidden overwrite. Native Windows spawn; POSIX and PowerShell paths supported. Keep static assets local. Dependency additions require rationale, pinned versions, license and provenance. Optional backends unavailable = explicit unsupported; no silent substitute. CPU reference remains.

## Test and evidence commands
Use documented repository-native commands after inspection. Expected baseline: `python -m pip install -e '.[studio,test]'`, `python -m pytest -q`, `python -m build`, `aethernumerics doctor --json`. Run installed-wheel smoke outside repository. Include reference fixtures and property/adversarial tests, browser e2e and real video. Benchmark only after correctness; record raw timings, environment and equivalent semantics. Evidence ledger states OPEN/VERIFIED/PARTIAL/UNVERIFIED/FAILED/N/A with rationale. No fabricated evidence or hidden skip.

## Handoff
At stop report current commit, branch, exact completed/open packages, commands and evidence, failed/blocked gates, changes/assumptions, next dependency-ready work. Preserve previous verified history and supersession. Do not reopen rejected work without new evidence. Initial F5 requires all A–F hard gates; final L5 all A–L. Respect user scope and authority.
```

## 10. CLAUDE.md — complete compatibility instructions

```markdown
# AetherNumerics — implementation guidance for Claude Code

Read `AGENTS.md` and the Master Implementation Handoff as authoritative. This file is additive and does not override scientific or user authority. Work in actual repository and use existing local toolchain. Inspect Git status and branch before edits, preserve unrelated user changes, and reconcile actual evidence rather than re-reading enormous unrelated context. Use the package DAG, not speculative roadmap. Execute A–F first; G–L only if authorized. Core methods and independent tests before UI polish. Prefer stable mature NumPy/SciPy APIs. Do not copy entire external libraries or create fake backend implementations.

Every package must deliver working code, contract documentation, tests, and observed evidence. Never claim backend success, CI, benchmark or release when not observed. Keep numerical status/acceptance distinction. Recompute original residual, preserve units and reference semantics, respect rank/conditioning, strict domains, boundary/stability conditions, event limitations, trace authenticity and reproducibility. Do not silently change tolerances or replace a missing optional backend. No eval, pickle, unsafe path, arbitrary scripts, cloud or mandatory GPU. Use native OS-compatible installation and offline runtime. No changes to neighboring Aether repos.

Use concise checkpoints with changed files and exact next action, not repeated long prose. Run targeted tests per batch; full native CI at release gate, not after every minor edit unless needed. When failing, reproduce, diagnose, fix minimal cause, rerun dependent tests, preserve witness. If no access to actual CI or platform, mark UNVERIFIED. Do not invent independent verification. Respect explicit permission for any external Git mutation, release or deployment. At handoff include branch/head, package status, evidence/commands, known limitations and remaining dependencies. No placeholder-only completion, no weakened gates.
```

## 11. Initial and subsequent execution prompts

### Initial implementation

> Execute the attached AetherNumerics Master Implementation Handoff end to end. Activate Trillion Protocol. Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills. Target repository: https://github.com/SaridakisStamatisChristos/AetherNumerics. Inspect actual repository, current branch, existing code, instructions and CI. Implement Campaigns A–F in full, all 30 packages. Follow core-code-first; reuse mature NumPy/SciPy functionality and preserve all numeric domain, precision, residual, conditioning, error, convergence, stability, event, unit and reproducibility contracts. Deliver a reusable SDK, CLI and genuinely functional local-first, offline, CPU-capable interactive numerical laboratory, native Windows/Ubuntu, editable experiments and SVG/PNG/scientific-data/MP4 publishing. Distinguish solver termination, acceptance and evidence. Execute independent analytic, numerical, property-based, regression and adversarial tests. Use scoped verification during development and full native matrix at final qualification. No placeholders, fabricated benchmarks, superficial functionality or weakened gates. Do not modify neighboring repositories. Complete all initial requirements before declaring v1.0 qualified; preserve G–L.

### Expansion execution

> Continue AetherNumerics from the attached handoff and actual repository. Activate Trillion Protocol; use the same relevant skills. Verify actual F5 evidence, exact branch/head, unresolved blockers, CI and requirement ledger; do not assume older green evidence applies. Implement the authorized next campaign(s) G–L in dependency order, preserving A–F behavior and schema compatibility. Qualify precision/interval, sparse, nonlinear/time, PDE/FEM and optional acceleration individually, with analytic and independent residual checks, explicit backend availability and real measured performance. Core CPU release must remain usable without optional extras. No modification of adjacent repositories, no silent accuracy/tolerance downgrade or fake availability. Run scoped gates, then full integrated L5 qualification only after all 60 packages meet applicable requirements. Record unresolved items and exact next action; no unsupported release or SOTA claim.

## 12. Reference calculations executed during handoff preparation

The following self-contained Python reference harness was executed locally, using NumPy/SciPy/mpmath where appropriate and analytic or independent formula comparisons. It tests *expected numerical references*, not a future AetherNumerics implementation. Some checks are analytic counterexamples rather than executions of a proposed solver; the 100 SPD systems are seeded synthetic comparisons within one check group. No claim of independent provider identity, formal proof, or universal scientific validation. Actual package, native platform CI, GPU, python-flint, PyAMG and scikit-fem qualification remain open. No benchmark was executed. Reproduce in a matching environment; Python and SciPy versions for future package may differ. The first run exposed a test-harness mistake: Python 3.13's built-in `sum` uses improved summation, so it was not a naive left-to-right baseline. Replaced with explicit `(1e16+1.)-1e16` and reran all checks. This corrects the reference baseline, not a product bug. Reported passing counts apply to the rerun.

Save the code block as `reference_harness.py` and run `python reference_harness.py` in an environment with numpy, scipy, mpmath. This harness is deliberately not copied as the implementation; future tests must call actual production methods and independent oracles.

```python
"""Independent numerical reference harness, not AetherNumerics implementation."""
import math, sys, platform
from fractions import Fraction
import numpy as np
import scipy
from scipy import integrate, interpolate, linalg, optimize, sparse
from scipy.sparse import linalg as sla
from numpy.polynomial import chebyshev as cheb
from numpy.polynomial.legendre import leggauss
from scipy.stats import qmc
import mpmath as mp
checks=[]
def check(name, condition, evidence=''):
    assert bool(condition), (name,evidence)
    checks.append((name,str(evidence)))
def near(x,y,atol=1e-10,rtol=0):
    return np.allclose(x,y,atol=atol,rtol=rtol)
def slope(errors):
    return np.log2(np.asarray(errors[:-1])/np.asarray(errors[1:]))
rng=np.random.default_rng(42)
# quadrature: exact rational and analytic references
x=np.linspace(0,1,17); y=x*x
check('Q01 trapezoid',near(np.trapezoid(y,x),float(Fraction(1,3)+Fraction(1,6*16**2)),1e-15))
check('Q01 Simpson',near(integrate.simpson(y,x=x),1/3,1e-15))
nodes,w=leggauss(4)
check('Q04 Gauss moments',all(near(w@nodes**k,0 if k%2 else 2/(k+1),1e-14) for k in range(8)))
check('Q03 adaptive integral',near(integrate.quad(math.sin,0,math.pi)[0],2))
check('Q02 signed integral',near(integrate.quad(math.exp,1,0)[0],1-math.e))
errs=[abs(np.trapezoid(np.linspace(0,1,n+1)**2,np.linspace(0,1,n+1))-1/3) for n in (8,16,32,64)]
check('trapezoid order',near(slope(errs),2,1e-10),slope(errs))
# Approximation
x=np.array([0.,.2,.7,1.]); q=np.linspace(0,1,101)
check('linear interpolation affine',near(np.interp(q,x,3*x-1),3*q-1))
p=interpolate.PchipInterpolator(x,[0,1,1.1,2]); check('PCHIP monotonicity',np.all(np.diff(p(q))>=-1e-13))
s=interpolate.CubicSpline(x,[0,1,1.1,2],bc_type='natural'); check('natural spline',near(s([0,1],2),0))
b=interpolate.BarycentricInterpolator(x,x**3-2*x);check('polynomial interpolation',near(b(q),q**3-2*q,1e-13))
xx=np.cos(np.pi*(np.arange(12)+.5)/12);c=cheb.chebfit(xx,xx**3-xx,3);check('Chebyshev derivative',near(cheb.chebval(q,cheb.chebder(c)),3*q*q-1,1e-12))
# Differentiation
f=math.sin; x=.3
err=[abs((f(x+h)-f(x-h))/(2*h)-math.cos(x)) for h in (.1,.05,.025,.0125)]
check('centered derivative order',near(slope(err),2,.002),slope(err))
check('representable step counterexample',1.+2.**-60==1.)
# Roots
r=optimize.root_scalar(lambda x:x*x-2,bracket=[1,2],method='brentq',xtol=1e-12)
check('bracketed root',r.converged and near(r.root,math.sqrt(2),1e-12) and abs(r.root*r.root-2)<1e-10)
check('pole sign change is not root',(-1.)*(1.)<0 and all(abs(1/t)>=1 for t in [-1,-.5,-.1,.1,.5,1]))
r=optimize.root(lambda x:[x[0]**2+x[1]**2-1,x[0]-x[1]],[1.,1.]);check('vector root',r.success and near(r.x,[2**-.5]*2,1e-9))
# Linear algebra
A=np.array([[4.,1.],[1.,3.]]);b=np.array([1.,2.]);check('SPD solve',near(linalg.solve(A,b),[1/11,7/11],1e-14))
for i in range(100):
    A=rng.normal(size=(8,8));A=A.T@A+np.eye(8);x=rng.normal(size=8);b=A@x;z=linalg.solve(A,b,assume_a='pos');assert near(z,x,1e-12)
check('100 manufactured SPD systems',True)
A=np.array([[0.,2.],[3.,1.]]);P,L,U=linalg.lu(A);check('LU permutation',near(P@L@U,A))
A=rng.normal(size=(7,4))+1j*rng.normal(size=(7,4));Q,R=linalg.qr(A,mode='economic');check('complex QR',near(Q@R,A) and near(Q.conj().T@Q,np.eye(4)))
U,s,Vh=linalg.svd(A,full_matrices=False);check('complex SVD',near((U*s)@Vh,A) and near(Vh@Vh.conj().T,np.eye(4)))
x,res,rank,s=linalg.lstsq([[1,1],[2,2]],[2,4]);check('minimum-norm least squares',rank==1 and near(x,[1,1]))
A=np.array([[0.,-1.],[1.,0.]]);v,Q=linalg.eig(A);check('complex eigenpairs',near(np.sort(v.imag),[-1,1]) and near(A@Q,Q*v))
A=linalg.hilbert(10);b=A@np.ones(10);z=linalg.solve(A,b);eta=np.linalg.norm(b-A@z,np.inf)/(np.linalg.norm(A,np.inf)*np.linalg.norm(z,np.inf)+np.linalg.norm(b,np.inf));check('ill-conditioning counterexample',eta<1e-14 and np.linalg.norm(z-1,np.inf)>1e-6,f'backward={eta:.3g}, forward={np.linalg.norm(z-1,np.inf):.3g}')
# sparse/heat
n=32;h=1/n;xi=np.arange(1,n)*h;D=sparse.diags([-np.ones(n-2),2*np.ones(n-1),-np.ones(n-2)],[-1,0,1],format='csr')/h**2;b=np.pi**2*np.sin(np.pi*xi)
z,info=sla.cg(D,b,rtol=1e-11);check('CG manufactured discrete eigenmode',info==0 and near(z,b/(4/h**2*math.sin(math.pi/(2*n))**2),1e-10) and np.linalg.norm(D@z-b)<1e-7)
errs=[]
for n in (16,32,64,128):
    h=1/n;x=np.arange(1,n)*h;D=sparse.diags([-np.ones(n-2),2*np.ones(n-1),-np.ones(n-2)],[-1,0,1],format='csr')/h**2
    errs.append(np.max(np.abs(sla.spsolve(D,np.pi**2*np.sin(np.pi*x))-np.sin(np.pi*x))))
check('Poisson spatial convergence',near(slope(errs),2,.02),slope(errs))
n=32;h=1/n;dt=.4*h*h;u=np.sin(np.pi*np.arange(1,n)*h);v=np.pad(u,1);u1=u+.4*(v[:-2]-2*u+v[2:]);amp=1-4*.4*math.sin(math.pi/(2*n))**2
check('FTCS discrete modal amplification',near(u1,amp*u,1e-14))
check('unstable highest-frequency amplification',abs(1-4*.6)>1)
# independent fixed-step amplification reference for scalar decay
for name,step,p in [('Euler',lambda h:1-h,1),('RK4',lambda h:1-h+h*h/2-h**3/6+h**4/24,4)]:
    errors=[abs(step(1/n)**n-math.exp(-1)) for n in (10,20,40,80)]
    check(name+' global order',near(slope(errors),p,.1),slope(errors))
check('backward Euler factor',near(1/(1+3),.25))
check('RK4 stability polynomial',near(1-2+4/2-8/6+16/24,1/3))
r=integrate.solve_ivp(lambda t,y:[-y[0],-100*y[1]],(0,1),[1,1],method='Radau',rtol=1e-9,atol=1e-11,t_eval=np.linspace(0,1,21));check('stiff IVP',r.success and near(r.y,np.exp(-np.outer([1,100],r.t)),1e-8))
def event(t,y):return y[0]-2
event.terminal=True;event.direction=1
r=integrate.solve_ivp(lambda t,y:[1],(0,4),[0],events=event,max_step=.25);check('terminal event',r.status==1 and near(r.t[-1],2) and near(r.y[0,-1],2))
# Advanced: precision, integration, periodic derivative, BVP, 2D PDE
with mp.workdps(70):check('high precision sqrt2',abs(mp.sqrt(2)**2-2)<mp.mpf('1e-65'))
check('cancellation',(1e16+1.)-1e16==0 and math.fsum([1e16,1.,-1e16])==1)
check('improper integral',near(integrate.quad(lambda x:math.exp(-x),0,np.inf)[0],1))
check('integrable singularity',near(integrate.quad(lambda x:x**-.5,0,1)[0],2))
x=np.linspace(0,2*np.pi,64,endpoint=False);k=np.fft.fftfreq(64,d=1/64);d=np.fft.ifft(1j*k*np.fft.fft(np.sin(3*x))).real;check('periodic spectral differentiation',near(d,3*np.cos(3*x),1e-12))
# exact 2D separable tensor quadrature
nodes,w=leggauss(4);check('tensor quadrature',near(np.sum(np.outer(w,w)*np.outer(nodes**2,nodes**4)),4/15,1e-14))
x=np.linspace(0,1,10);r=integrate.solve_bvp(lambda x,y:np.vstack([y[1],-np.pi**2*np.sin(np.pi*x)]),lambda a,b:np.array([a[0],b[0]]),x,np.zeros((2,10)),tol=1e-7);check('BVP sine',r.success and near(r.sol(q)[0],np.sin(np.pi*q),1e-6))
n=20;h=1/n;x=np.arange(1,n)*h;D=sparse.diags([-np.ones(n-2),2*np.ones(n-1),-np.ones(n-2)],[-1,0,1],format='csr')/h**2;A=sparse.kronsum(D,D,format='csr');u=np.outer(np.sin(np.pi*x),np.sin(np.pi*x)).ravel();check('2D Poisson discrete sine mode',near(A@u,8/h**2*math.sin(math.pi/(2*n))**2*u,1e-11))
# exact rational independent FV interface resistance
res=Fraction(1,2)/1+Fraction(1,2)/4;check('layered diffusion resistance',1/res==Fraction(8,5))
# Hamiltonian Verlet reversible step
x,v=1.,0.;dt=.1
def verlet(x,v,h):
    v-=h*x/2;x+=h*v;v-=h*x/2;return x,v
z=verlet(*verlet(x,v,dt),-dt);check('Verlet reversal',near(z,[x,v],1e-14))
print('Python',sys.version.split()[0], 'NumPy',np.__version__,'SciPy',scipy.__version__,'mpmath',mp.__version__,platform.platform())
for i,(name,obs) in enumerate(checks,1):print(f'{i:02} PASS {name} {obs}')
print(f'{len(checks)}/{len(checks)} reference groups passed')

```

### Observed output

```text
Python 3.13.5 NumPy 2.3.5 SciPy 1.17.0 mpmath 1.3.0 Linux-6.18.64-x86_64-with-glibc2.41
01 PASS Q01 trapezoid 
02 PASS Q01 Simpson 
03 PASS Q04 Gauss moments 
04 PASS Q03 adaptive integral 
05 PASS Q02 signed integral 
06 PASS trapezoid order [2. 2. 2.]
07 PASS linear interpolation affine 
08 PASS PCHIP monotonicity 
09 PASS natural spline 
10 PASS polynomial interpolation 
11 PASS Chebyshev derivative 
12 PASS centered derivative order [1.99945898 1.99986475 1.99996619]
13 PASS representable step counterexample 
14 PASS bracketed root 
15 PASS pole sign change is not root 
16 PASS vector root 
17 PASS SPD solve 
18 PASS 100 manufactured SPD systems 
19 PASS LU permutation 
20 PASS complex QR 
21 PASS complex SVD 
22 PASS minimum-norm least squares 
23 PASS complex eigenpairs 
24 PASS ill-conditioning counterexample backward=3.79e-17, forward=8.5e-05
25 PASS CG manufactured discrete eigenmode 
26 PASS Poisson spatial convergence [2.00208724 2.00052153 2.00013037]
27 PASS FTCS discrete modal amplification 
28 PASS unstable highest-frequency amplification 
29 PASS Euler global order [1.03144394 1.01536564 1.00759731]
30 PASS RK4 global order [4.06021955 4.03008269 4.01495517]
31 PASS backward Euler factor 
32 PASS RK4 stability polynomial 
33 PASS stiff IVP 
34 PASS terminal event 
35 PASS high precision sqrt2 
36 PASS cancellation 
37 PASS improper integral 
38 PASS integrable singularity 
39 PASS periodic spectral differentiation 
40 PASS tensor quadrature 
41 PASS BVP sine 
42 PASS 2D Poisson discrete sine mode 
43 PASS layered diffusion resistance 
44 PASS Verlet reversal 
44/44 reference groups passed
```

The observed Poisson spatial orders were 2.00208724, 2.00052153, 2.00013037; explicit Euler temporal orders approached 1 and RK4 approached 4. The Hilbert matrix example measured backward error approximately 3.79e-17 and forward infinity error approximately 8.5e-05. This is a useful concrete falsifier of the claim that small residual alone guarantees an accurate solution. No claim that all models share these convergence orders. The FTCS high-frequency counterexample is for the standard periodic highest-frequency amplification at mu=.6 (not a general nonuniform mesh criterion). No application tests, browser tests, native platform tests, external backend or optional accelerator runs were performed here.

## 13. Structural specification audit and closure

Executed a parser over the actual Markdown campaign headings and dependency fields. Asserted exactly A1–L5 in order, exactly five packages each campaign, all four required fields (dependencies, implementation requirements, deliverables, acceptance criteria), every dependency points to an earlier existing ID, and transitive closure of F5 includes all 30 initial packages while L5 includes all 60 packages. Result: PASS, 60 IDs, 122 directed prerequisite links, F5 closure 30, L5 closure 60. Topological ordering implies acyclicity; no fabricated graph edge count. Reviewed scope separation: F5 does not depend on G–L, L1 depends on all advanced scientific lanes, L5 depends on advanced qualification. Verified mathematical fixture constants with the above execution. Reviewed status/acceptance, output trace and API semantics; no actual package schema/runtime parity yet. No repository modifications. Target and neighboring inaccessible repository interfaces remain provisional. Optional backend licenses and platform installation to be qualified at implementation. All implementation requirement evidence remains OPEN; release status not claimed. AetherNumerics completes the Wave III specification program, not implementation of the ecosystem.

### Final disposition

Specification: structurally verified; reference checks: 44/44 groups passed; implementation: UNVERIFIED (not attempted, by user instruction). Scope: initial 30 subcampaigns and subsequent 30 expansion subcampaigns, all specified. No repository or framework was modified. Current next action: create or inspect actual target repository in separate implementation session, run initial prompt and attach this file. End of Wave III.
