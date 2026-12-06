# Neutral numerical exchange

A verified exchange bundle contains result.json, arrays.npz (non-pickled numeric arrays plus masks), arrays.json (shape/dtype/units/scientific hash), table.csv (long-form index/real/imag/valid/units), manifest.json and exchange.json.

It also contains three materialized neutral formats: grid-table.json (column, field and unit metadata), mathstudio-series.json (explicit sampled coordinates, masks, and units; no interpolation), and scholar-evidence.json (diagnostics, status, provenance, source identity). The verifier recomputes these derived representations from the original checked result, not only their file hashes. These are neutral consumer contracts and are **not** claims of qualified native integration with neighboring repositories. No neighboring repository is changed.

Use `aethernumerics exchange pack result --out portable` and `aethernumerics exchange verify portable`.
Neutral MathStudio packets include time-major recorded scalar fields, sampled stability grids with explicit masks, complex eigenvalue coordinate series, and observed function evaluations. These are neutral fixtures, not a claim that external consumer scene APIs have been qualified. Presentation identity is recorded separately from scientific identity.

Scholar packets include the original normalized scientific problem and its hash, including expression grammar, method and numeric parameters. Older neutral packets remain readable through exact historic derivation checks. Native consumer API integration remains outside the neutral fixture qualification.
