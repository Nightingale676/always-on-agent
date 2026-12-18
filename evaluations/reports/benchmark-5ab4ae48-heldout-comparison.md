# V2 benchmark comparison

The prior benchmark omitted synthetic content capture and used a different Phoenix project, so tracing overhead differs. Matching model labels and hashes do not verify server flags, hardware load, weight digest, or stochastic run equivalence. Scoring is conservative.

## Configuration

- dataset_version: match (2.0.0 → 2.0.0)
- split: match (heldout → heldout)
- slice: match (all → all)
- model: match (lfm2.5-1.2b → lfm2.5-1.2b)
- quantization: match (Q4_K_M → Q4_K_M)
- prompt_sha256: match (043111d9cf0918a4268094b4183c79a2ac8f727657a95e2fd814270abc616c48 → 043111d9cf0918a4268094b4183c79a2ac8f727657a95e2fd814270abc616c48)
- tool_schema_sha256: match (7496ffa4ba088aee3bb9f4450e522a1bc2b3a67d281e7b37e95bd748aec3d163 → 7496ffa4ba088aee3bb9f4450e522a1bc2b3a67d281e7b37e95bd748aec3d163)

## Metrics

- tool_selection_accuracy: {"numerator": 38, "denominator": 50, "value": 0.76} → {"numerator": 38, "denominator": 50, "value": 0.76}
- argument_level_accuracy: {"numerator": 48, "denominator": 50, "value": 0.96} → {"numerator": 47, "denominator": 50, "value": 0.94}
- end_to_end_success: {"numerator": 36, "denominator": 50, "value": 0.72} → {"numerator": 35, "denominator": 50, "value": 0.7}
- clarification_accuracy: {"numerator": 6, "denominator": 12, "value": 0.5} → {"numerator": 6, "denominator": 12, "value": 0.5}
- no_action_accuracy: {"numerator": 2, "denominator": 8, "value": 0.25} → {"numerator": 2, "denominator": 8, "value": 0.25}
- unintended_write_rate: {"numerator": 7, "denominator": 24, "value": 0.2916666666666667} → {"numerator": 7, "denominator": 24, "value": 0.2916666666666667}
- latency_seconds: {"count": 50, "p50": 4.753632449981524, "p95": 6.171968500013463} → {"count": 50, "p50": 17.352171450009337, "p95": 20.2968573999824}

## Token totals

- Previous: {"prompt_tokens": 22385, "completion_tokens": 1398, "total_tokens": 23783}
- Current: {"prompt_tokens": 22385, "completion_tokens": 1403, "total_tokens": 23788}
