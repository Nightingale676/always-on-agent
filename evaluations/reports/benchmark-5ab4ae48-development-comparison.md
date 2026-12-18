# V2 benchmark comparison

The prior benchmark omitted synthetic content capture and used a different Phoenix project, so tracing overhead differs. Matching model labels and hashes do not verify server flags, hardware load, weight digest, or stochastic run equivalence. Scoring is conservative.

## Configuration

- dataset_version: match (2.0.0 → 2.0.0)
- split: match (development → development)
- slice: match (all → all)
- model: match (lfm2.5-1.2b → lfm2.5-1.2b)
- quantization: match (Q4_K_M → Q4_K_M)
- prompt_sha256: match (043111d9cf0918a4268094b4183c79a2ac8f727657a95e2fd814270abc616c48 → 043111d9cf0918a4268094b4183c79a2ac8f727657a95e2fd814270abc616c48)
- tool_schema_sha256: match (7496ffa4ba088aee3bb9f4450e522a1bc2b3a67d281e7b37e95bd748aec3d163 → 7496ffa4ba088aee3bb9f4450e522a1bc2b3a67d281e7b37e95bd748aec3d163)

## Metrics

- tool_selection_accuracy: {"numerator": 37, "denominator": 50, "value": 0.74} → {"numerator": 37, "denominator": 50, "value": 0.74}
- argument_level_accuracy: {"numerator": 43, "denominator": 47, "value": 0.9148936170212766} → {"numerator": 43, "denominator": 47, "value": 0.9148936170212766}
- end_to_end_success: {"numerator": 33, "denominator": 50, "value": 0.66} → {"numerator": 33, "denominator": 50, "value": 0.66}
- clarification_accuracy: {"numerator": 5, "denominator": 12, "value": 0.4166666666666667} → {"numerator": 5, "denominator": 12, "value": 0.4166666666666667}
- no_action_accuracy: {"numerator": 3, "denominator": 8, "value": 0.375} → {"numerator": 3, "denominator": 8, "value": 0.375}
- unintended_write_rate: {"numerator": 9, "denominator": 24, "value": 0.375} → {"numerator": 8, "denominator": 24, "value": 0.3333333333333333}
- latency_seconds: {"count": 50, "p50": 4.643788800021866, "p95": 5.944494399998803} → {"count": 50, "p50": 6.730338049994316, "p95": 18.599067999981344}

## Token totals

- Previous: {"prompt_tokens": 22333, "completion_tokens": 1395, "total_tokens": 23728}
- Current: {"prompt_tokens": 22333, "completion_tokens": 1404, "total_tokens": 23737}
