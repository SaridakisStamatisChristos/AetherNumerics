# Observed failures

- Scalar CI run 47617171193 (commit a2a6f3f): 18 passed, 1 failed, test_root rejected. Hypothesis: interval stopping accepted before original residual met tolerance. Repair requires both bracket and residual before stopping; reverify on successor commit. Original tolerance retained. Exact failing method was not printed in initial logs.

- Integrated core run 47617296763 retained the same root failure (22 passed, 1 failed). Commit 3f08c270b23042a3d6ced78dde24acda57764a3d repaired the conjunctive bracket-width/residual acceptance gate; run 47617473301 passed. Latest pinned-dependency scoped run 47619194163: 54 passed, 1 browser lane deferred, 328 warnings. Warnings require review, not suppression.

- Native integrated run 47619638775, Linux browser job 145987566070: dependency installation passed; Playwright 1.52.0 explicitly rejected ubuntu-latest (resolved to Ubuntu 26.04) before application browser tests. Pin browser qualification to Ubuntu 24.04 LTS, supported by the pinned Playwright version; no scientific or browser test assertions changed. Ubuntu 26.04 browser compatibility remains unverified. Successor browser evidence required.

- Closure scoped run 47622516390: 67 passed, 1 failure, browser deferred. Derivative-floor test expected an unrepresentable stencil but h=1e-16 at x=.3 remained representable. Extended the requested study through 1e-18; preserved the rejection assertion and the original slope test. Reverify successor.
