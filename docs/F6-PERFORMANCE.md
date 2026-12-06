# F6 — compatible numerical data-path optimization

Baseline: 9c845dc0d226878fb87ca1528504773f91a95da7, native qualification 47638249964.
The 100k sampled trapezoid median was 1.1189827245 s; array kernel 0.0002670895 s. These separate phase measurements are not additive. Target: <0.25 s warm end-to-end on the reference profile. Do not equate array-kernel time with SDK latency.

Hard invariants: same public JSON schema, problem/result digests, exact binary64 values including signed zero, finite checks, rejection of booleans/strings/oversized integers, full scientific provenance, every recorded node/value/contribution, strict resource checks, read-only results and legacy bundle interoperability. No reduction in samples or changes to quadrature summation.

Batch F6.1 removes redundant formatting used only to check finite JSON and redundant original-problem hashing, and specializes homogeneous immutable float vectors. Actual canonical bytes remain the original standard JSON encoding. The digest is derived once from the validated Result provenance; external Result validation still checks the supplied digest. Subsequent batches may add an explicit bytes-backed input path, without changing portable JSON identities.

Verification: existing scoped and schema tests plus differential baseline/candidate measurements on the same host and exact same workload; record all outputs and hashes. No speed claim until measured. Separate native qualification before merge. G–L untouched.
