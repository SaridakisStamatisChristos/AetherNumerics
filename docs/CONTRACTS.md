# Scientific contracts

The master handoff is authoritative. The initial implementation uses finite binary64 real inputs, explicit complex values for dense algebra, typed problem kinds and methods, strict expression grammar, immutable result objects and independent residual checks. Solver termination is separate from acceptance. Estimated error is not a rigorous enclosure. Numerical reference comparisons are scoped to matching mathematical fixtures; edits that invalidate the formula disable that reference. Complex values are represented as re/im pairs.

- Bracketed roots require a sign bracket and a continuity assumption; residual rejection remains possible even after a backend converges.
- Dense solves report conditioning, rank and original-equation residuals; small backward error does not certify forward error.
- Sparse direct uses bounded tridiagonal banded storage when applicable; other sparse factorization is conservatively preflighted. CG uses bounded Cholesky or explicitly labeled user SPD provenance.
- Adaptive IVP accepted times and requested samples are separate; event detection may miss crossings and tangencies.
- Explicit heat is guarded by the FTCS stability condition; continuous and discrete reference errors are not interchangeable.
- All rendered values are stored data. Frame clocks hold recorded observations, never invent accepted numerical steps.

Resource limits are cooperative within SDK calls; worker processes enforce wall timeout, not a universal OS hard memory limit. JSON schema validation is supplemented by cross-field runtime constraints. Exact bitwise portability is not asserted.
All expressions in a vector system share the declared ordered variables; mismatches are rejected rather than silently permuting state coordinates. Near-duplicate knots are explicitly diagnosed relative to the interpolation span, with ill-conditioned barycentric configurations rejected. A comparison with common-grid scope rejects a truncated sample grid; final-time comparisons require the exact declared terminal time. Endpoint coincidences omitted by the event backend are labeled as candidates, not independently localized crossings.

The public `validate` now checks incompatible shapes, ordered variables, CSR/COO index contracts and IVP Jacobian/sampling declarations without numerical execution. SDK solve preserves a typed invalid-domain result for these structural violations, with field paths; the studio rejects them at validation time. Portable JSON Schema encodes method options and kind dispatch; cross-field numerical relationships are explicitly runtime constraints rather than claimed expressible in generic JSON Schema.

Worker progress is throttled and written atomically, recording actual SDK counters rather than fabricated completion percentages. Frame 0 of bracket publication displays the original retained interval, not merely a single plotted point.

Scalar root acceptance uses an independently observed fixed residual scale, not a changing denominator: max absolute initial bracket residual or absolute initial Newton residual. Adjacent float endpoints are a geometric stop, not proof of continuity or residual acceptance. General eigensystems also report eigenvector basis conditioning; an ill-conditioned basis with small individual eigenpair residuals remains candidate-only. The conditioning threshold is a numerical guard, not a proof of exact defectiveness. See [F7 review repairs](F7-INDEPENDENT-REVIEW.md).
