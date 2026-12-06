# F7 — independent review repairs

Source: user-provided Claude evaluation of 2d21d50. Baseline native qualification 47640622931, scoped 47640623026 and paired 47640622930 all succeeded. The review findings are separate from CI status.

1. Scalar root residual gate: initial endpoint scale for bracketed solvers, initial residual for Newton; use residual_atol + residual_rtol*scale, finite saturation only above binary64 range. Keep termination distinct from acceptance and never infer continuity from a sign change.
2. Adjacent representable endpoints: geometric convergence, choose best observed endpoint, apply independent residual gate. True iteration exhaustion retains its original label.
3. Eig: inspect singular values of the eigenvector matrix, report condition number and conservative 1/sqrt(eps) guard. Ill-conditioned basis with small individual residuals remains candidate-only, not a certificate of exact defectiveness. Repeated eigenvalues with independent vectors can pass.
4. Project listing isolates malformed/foreign entries while explicit retrieval still diagnoses errors.
5. Adaptive quad only treats IntegrationWarning and QUADPACK failure messages as numerical failure; unrelated warnings are retained separately.
6. Safeguarded Newton reuses midpoint residual and observed endpoints.
7. Budget failures report the named limit and required/allowed values; the existing 10k default and panel accounting stay unchanged.
8. Compact result persistence: separate opt-in version, pending implementation; legacy v1 remains default.

Regression verification and full native qualification required before merge. Main remains unchanged until explicit approval.
