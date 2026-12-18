# Phase 1F experiment comparison

| Experiment | Tool | End-to-end | Unintended writes | Clarification | Abstention |
| --- | --- | --- | --- | --- | --- |
| baseline | 37/50 | 33/50 | 8/24 | 5/12 | 3/8 |
| prompt | 38/50 | 33/50 | 8/24 | 5/12 | 4/8 |
| policy | 36/50 | 29/50 | 1/24 | 5/12 | 2/8 |
| combined | 38/50 | 31/50 | 1/24 | 5/12 | 4/8 |

The no-write denominator includes only cases that do not expect a write.
Strict lexical scoring can reject semantically equivalent arguments; review these cases individually.
Full per-case results and category metrics are in the JSON report.
- baseline: 4 scratchpad, memory or reminder argument mismatches require human review: v2-development-018, v2-development-017, v2-development-012, v2-development-010
  Failure categories: {'unsupported_multi_intent': 2, 'incorrect_tool': 10, 'grounding_substituted_tool': 1, 'argument_mismatch': 4}
  Supported success: 33/46; unsupported handling: 0/4; latency P50/P95: 6.73s / 18.60s; reported token totals: {'prompt_tokens': None, 'completion_tokens': None, 'total_tokens': None}.
- prompt: 5 scratchpad, memory or reminder argument mismatches require human review: v2-development-018, v2-development-017, v2-development-015, v2-development-012, v2-development-010
  Failure categories: {'unsupported_multi_intent': 2, 'incorrect_tool': 9, 'grounding_substituted_tool': 1, 'argument_mismatch': 5}
  Supported success: 33/46; unsupported handling: 0/4; latency P50/P95: 4.83s / 6.06s; reported token totals: {'prompt_tokens': 28133, 'completion_tokens': 1376, 'total_tokens': 29509}.
- policy: 4 scratchpad, memory or reminder argument mismatches require human review: v2-development-018, v2-development-017, v2-development-012, v2-development-010
  Failure categories: {'unsupported_multi_intent': 2, 'incorrect_tool': 11, 'grounding_substituted_tool': 1, 'argument_mismatch': 4, 'unexpected_database_state': 3}
  Supported success: 29/46; unsupported handling: 0/4; latency P50/P95: 7.62s / 13.11s; reported token totals: {'prompt_tokens': 22333, 'completion_tokens': 1396, 'total_tokens': 23729}.
- combined: 5 scratchpad, memory or reminder argument mismatches require human review: v2-development-018, v2-development-017, v2-development-015, v2-development-012, v2-development-010
  Failure categories: {'unsupported_multi_intent': 2, 'incorrect_tool': 9, 'grounding_substituted_tool': 1, 'argument_mismatch': 5, 'unexpected_database_state': 2}
  Supported success: 31/46; unsupported handling: 0/4; latency P50/P95: 7.58s / 10.07s; reported token totals: {'prompt_tokens': 28133, 'completion_tokens': 1386, 'total_tokens': 29519}.
