# Neutral numerical exchange

A verified exchange bundle contains result.json, arrays.npz (non-pickled numeric arrays plus masks), arrays.json (shape/dtype/units/scientific hash), table.csv (long-form index/real/imag/valid/units), manifest.json and exchange.json.

AetherGrid can consume the table, AetherMathStudio can consume sampled arrays, and AetherScholar can use provenance and diagnostics. These are neutral interchange hints, not qualified native integrations. No neighboring repository is changed. Consumers must verify every hash and interpret termination and acceptance independently.