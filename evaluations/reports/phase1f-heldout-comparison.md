# Phase 1F experiment comparison

| Experiment | Tool | End-to-end | Unintended writes | Clarification | Abstention |
| --- | --- | --- | --- | --- | --- |
| baseline | 38/50 | 35/50 | 7/24 | 6/12 | 2/8 |
| final | 37/50 | 27/50 | 1/24 | 5/12 | 2/8 |

The no-write denominator includes only cases that do not expect a write.
Strict lexical scoring can reject semantically equivalent arguments; review these cases individually.
Full per-case results and category metrics are in the JSON report.
- baseline: 3 scratchpad, memory or reminder argument mismatches require human review: v2-heldout-018, v2-heldout-012, v2-heldout-009
  Failure categories: {'unsupported_multi_intent': 2, 'incorrect_tool': 10, 'argument_mismatch': 3}
  Supported success: 35/46; unsupported handling: 0/4; latency P50/P95: 17.35s / 20.30s; reported token totals: {'prompt_tokens': None, 'completion_tokens': None, 'total_tokens': None}.
- final: 3 scratchpad, memory or reminder argument mismatches require human review: v2-heldout-024, v2-heldout-018, v2-heldout-009
  Failure categories: {'unsupported_multi_intent': 2, 'incorrect_tool': 11, 'argument_mismatch': 3, 'unexpected_database_state': 7}
  Supported success: 27/46; unsupported handling: 0/4; latency P50/P95: 17.69s / 21.28s; reported token totals: {'prompt_tokens': 28185, 'completion_tokens': 1402, 'total_tokens': 29587}.
