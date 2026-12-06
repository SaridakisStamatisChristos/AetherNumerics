# Observed failures

- Scalar CI run 47617171193 (commit a2a6f3f): 18 passed, 1 failed, test_root rejected. Hypothesis: interval stopping accepted before original residual met tolerance. Repair requires both bracket and residual before stopping; reverify on successor commit. Original tolerance retained. Exact failing method was not printed in initial logs.
