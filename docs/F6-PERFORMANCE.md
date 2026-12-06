# F6 — compatible numerical data-path optimization

Baseline: 9c845dc0d226878fb87ca1528504773f91a95da7, native qualification 47638249964.
The 100k sampled trapezoid median was 1.1189827245 s; array kernel 0.0002670895 s. These separate phase measurements are not additive. Target: <0.25 s warm end-to-end on the reference profile. Do not equate array-kernel time with SDK latency.

Hard invariants: same public JSON schema, problem/result digests, exact binary64 values including signed zero, finite checks, rejection of booleans/strings/oversized integers, full scientific provenance, every recorded node/value/contribution, strict resource checks, read-only results and legacy bundle interoperability. No reduction in samples or changes to quadrature summation.

Batch F6.1 removes redundant formatting used only to check finite JSON and redundant original-problem hashing, and specializes homogeneous immutable float vectors. Actual canonical bytes remain the original standard JSON encoding. The digest is derived once from the validated Result provenance; external Result validation still checks the supplied digest. Subsequent batches may add an explicit bytes-backed input path, without changing portable JSON identities.

Verification: existing scoped and schema tests plus differential baseline/candidate measurements on the same host and exact same workload; record all outputs and hashes. No speed claim until measured. Separate native qualification before merge. G–L untouched.

## F6.2: reusable binary snapshots

`prepare_arrays(problem)` accepts a validated sampled quadrature, interpolation or Chebyshev problem (or a dictionary with explicit one-dimensional float64 NumPy arrays). It copies all numerical vectors into immutable little-endian binary64 buffers, validates the portable problem once, and retains the original canonical JSON digest. Repeated `solve(prepared)` calls read these buffers directly and reconcile result provenance by bytewise vector equality and exact canonical metadata. No mutable source alias survives; even writeability flags cannot make bytes-backed views writable. Each returned result retains the same complete v1 JSON data, masks, trace and provenance. Public result imports still rehash canonical JSON. The portable JSON validator does not start accepting NumPy arrays implicitly.

The binary mode deliberately separates one-time preparation from repeated solve latency. Ordinary raw SDK calls are still benchmarked separately. No digest migration, new dependency, lossy float conversion or reduced observation count. Prepared support is limited to the three sampled array families; other methods continue on the general validated path.

First paired CI run 47639535685 on b2ecb70772f6efb5f4fbbeb9d330dd775c858c63: raw baseline 0.736633097 s, candidate 0.2499818635 s; typed baseline 0.7393698805 s, candidate 0.2533996235 s. All repeated and warmup scientific digests matched, scoped run 47639535523 observed 138 passed and one native browser deferred. Target was only narrowly achieved in raw mode; successor remeasurement required.

Failure records: scoped run 47639986773 on 3b099349 showed seven prepared-result digest mismatches. Diagnostic run 47640203288 identified canonical JSON drift (`wall_seconds` default integer 30 versus explicitly validated float 30.0); Python numeric equality hid the difference. Earliest invalidated phase: prepared metadata reconstruction. Preserve omitted/default fields using exclude_unset and decode the small shell with the standard JSON parser before normal Python validation. The tests retain bytewise comparison and cover omitted, explicit integer and explicit float budget values for raw and typed inputs. No hash or parity gate is relaxed.
