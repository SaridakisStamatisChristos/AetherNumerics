# CLI

```sh
aethernumerics doctor --json
aethernumerics gallery list
aethernumerics new --template Q01 --out q.json
aethernumerics validate q.json
aethernumerics solve q.json --out results/q
aethernumerics inspect results/q
aethernumerics render results/q --format svg --out q.svg
aethernumerics export results/q --format csv --out q.csv
aethernumerics exchange pack results/q --out portable
aethernumerics exchange verify portable
aethernumerics animate results/q --out frames
aethernumerics video frames --fps 30 --out study.mp4
aethernumerics serve --workspace workspace --port 8777
```

Use `compare plan.json --out results/study [--resume]` for a typed experiment plan. Use `schema problem|result|experiment` for JSON schema. Exit codes: 0 accepted command/result, 2 invalid input, 3 rejected/nonconverged, 4 dependency/resource, 5 cancellation, 6 filesystem. The installed qualification workflow exercises the commands.
The package includes exact generated JSON schema snapshots for `problem`, `result`, `experiment`, `array`, `publication` and `exchange`; `aethernumerics schema KIND --out file.json` exposes the live schema. `python scripts/schema_snapshots.py --check` detects drift.

Use `aethernumerics solve project.json --out result-compact --compact` to opt into binary-linked result persistence. Existing default bundles are unchanged. `inspect` and `export --format json` reconstruct full standalone result records; `exchange pack` emits the legacy standalone representation for consumers.
