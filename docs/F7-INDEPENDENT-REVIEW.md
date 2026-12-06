# F7 — independent review repairs

Source: user-provided Claude evaluation of 2d21d50. Baseline native qualification 47640622931, scoped 47640623026 and paired 47640622930 all succeeded. The review findings are separate from CI status.

1. Scalar root residual gate: initial endpoint scale for bracketed solvers, initial residual for Newton; use residual_atol + residual_rtol*scale, finite saturation only above binary64 range. Keep termination distinct from acceptance and never infer continuity from a sign change.
2. Adjacent representable endpoints: geometric convergence, choose best observed endpoint, apply independent residual gate. True iteration exhaustion retains its original label.
3. Eig: inspect singular values of the eigenvector matrix, report condition number and conservative 1/sqrt(eps) guard. Ill-conditioned basis with small individual residuals remains candidate-only, not a certificate of exact defectiveness. Repeated eigenvalues with independent vectors can pass.
4. Project listing isolates malformed/foreign entries while explicit retrieval still diagnoses errors.
5. Adaptive quad only treats IntegrationWarning and QUADPACK failure messages as numerical failure; unrelated warnings are retained separately.
6. Safeguarded Newton reuses midpoint residual and observed endpoints.
7. Budget failures report the named limit and required/allowed values; the existing 10k default and panel accounting stay unchanged.
8. Compact result persistence: opt-in `numerics.bundle/v2`, with exact finite float64 output vectors and matching provenance vectors linked to checked existing NPZ members. Legacy v1 remains default. Compact import reconstructs the full v1 Result, verifies both scientific digests, array metadata, NPZ bytes, masks, and CSV. CLI JSON export and neutral exchange normalize to full standalone v1 JSON. No changes to the in-memory Result or public scientific digest. CSV and NPZ remain separately checked exchange representations.

Regression verification and full native qualification required before merge. Main remains unchanged until explicit approval.

Regression suite: `tests/test_f7_independent_review.py` reproduces scaled roots across four methods, adjacent floats with both rejected and accepted residuals, true iteration exhaustion, discontinuity, extreme scale, midpoint evaluation accounting, ill-conditioned and independent eigenvector bases, invalid project filenames, distinct warning categories, named budget boundaries, compact 100k result size, legacy exchange, and rehashed compact tampering. An old test expecting the large defective Jordan matrix to be accepted is corrected to assert individual residual acceptance and basis rejection explicitly.

Observed CI: scoped runs 47644149013 and 47644325509 each passed all 156 existing tests. The new review-regression run 47644478872 found one invalid test expression, `1e308*x`: the restricted interpreter intentionally limits literal constants to 1e100. The overflow gate test now supplies the finite 1e308 coefficient as a supported parameter, preserving the original expression restriction. The native benchmark lane reports actual compact JSON and whole bundle byte counts using the 100k-point regression, with no change to the original numerical benchmarks.

Final code qualification at a871923f5c28d6f3f9241aef91ef3d1d377aa290: scoped run 47644735560 observed 182 passed, one native browser deferred. All seven jobs in native run 47644735519 passed. The measured 100k compact result JSON was 2,003 bytes versus 9,860,149; complete bundle 18,334,737 versus 28,192,883 bytes. Native standard trapezoid median 0.2827044505 s remains above the original 0.25 s target. No change to numerical code in the documentation successor.
