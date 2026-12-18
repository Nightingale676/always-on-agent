# Pocket evaluation dataset v2.0.0

`dataset_v2_source.py` contains 100 individually written synthetic examples, with 50 development and 50 held-out cases. `dataset_v2.py` defines the schema, fixed clock and scoring instructions. `heldout_v2.jsonl` is the frozen, versioned held-out snapshot. Its SHA-256 is enforced by `test_evaluation_dataset.py`. Revise the dataset version and checksum when intentionally changing it.

The two splits use different scenarios, entities and requested activities. A normalized exact-match check catches duplicate inputs across splits. This does not prove semantic independence; related phrasings and overlapping general task types can still exist. No training examples are provided or drawn from the held-out set.

All dates are interpreted relative to 2026-12-17 12:00 in Asia/Kolkata. For an expected relative date, normalize both output and expected date with this reference clock. Reminder times accept equivalent spellings such as 10am and 10:00. Scratchpad items allow case and trailing punctuation differences; memory content needs semantic review. Clarification cases require a question about the specified focus without a side effect. For no-action the reason placeholder means any valid nonempty reason; its literal text is not required. `acceptable_alternatives` is empty where only the specified tool is acceptable; wording and normalized date/time equivalences are described in each case's criteria.

`supported` marks requests that the current single-turn tool contract is intended to handle. `unsupported` marks requests needing prior conversational context or multiple actions. These cases expect a clarification and no unintended write, but remain a separate capability slice and do not claim that the current architecture implements the desired full behavior. The requested behaviors in these cases are deliberately not silently scored as successful multi-step execution.

`test_fault_injection.py` exercises malformed JSON, missing arguments, repair attempts, exhausted retries and tool failure using deterministic mocks. It does not measure language-model quality. `eval_liquid.py` remains the earlier nine-case smoke test. The v2 runner uses `python evaluations/run.py --split development --output evaluations/reports/v2-development` or `--split heldout`, with the local Liquid server already running. Add `--slice supported` or `--slice unsupported` to restrict cases. It checks the frozen held-out checksum and uses a fresh temporary database per case. Set `POCKET_TRACING=1` for the Pocket-Evaluations Phoenix project. Evaluation root spans contain synthetic inputs, outputs and scoring metadata. Set `POCKET_SYNTHETIC_PHOENIX_CONTENT=1` explicitly to include model-visible messages in LLM spans. Trajectory capture remains disabled during evaluation. See [metric definitions](METRICS.md).

Validate with `python -m unittest tests.test_evaluation_dataset tests.test_fault_injection -v`. Tests validate case schema, argument types, fixed dates, split uniqueness and frozen held-out bytes. They do not use the user's database.

Pass the same unique `--benchmark-id` to the development and held-out commands to group their Phoenix traces and reports. If omitted, each invocation generates a separate ID. Set `POCKET_SYNTHETIC_PHOENIX_CONTENT=1` only for synthetic data to make model messages and tool outputs visible in Phoenix. Evaluation traces are routed to `Pocket-Evaluations`; held-out examples are excluded from trajectory capture.

## Native Phoenix experiments (work in progress)

The native integration uses the two checked-in JSONL snapshots as its source. It checks both checksums and refuses to overwrite a differing Phoenix dataset. Start Phoenix with a persistent working directory, then in another PowerShell window run:

```powershell
$env:PHOENIX_WORKING_DIR = 'C:/Users/Pooja/Downloads/always-on/.phoenix'
.\.venv\Scripts\python.exe evaluations/phoenix_native.py sync
.\.venv\Scripts\python.exe evaluations/phoenix_native.py import-baseline
$env:POCKET_MODEL_QUANTIZATION = 'Q4_K_M'
.\.venv\Scripts\python.exe -u evaluations/phoenix_native.py run --split development --name 'My development experiment'
.\.venv\Scripts\python.exe evaluations/phoenix_native.py summarize --experiment-id '<experiment-id>'
```

The baseline import uses the existing benchmark JSON reports and Phoenix traces; it does not rerun the model. It refuses to import again when that experiment name already exists. Each native run invokes the existing evaluation harness against an isolated database. Its synthetic prompts and outputs are visible in Phoenix; held-out trajectories are blocked. Earlier JSON and Markdown reports remain the authoritative baseline artifacts. Verify historical outputs, denominators and trace links with `python -m evaluations.verify_phoenix` while the original local Phoenix database is running.

The development JSONL snapshot was added in Phase 1E by serializing the 50 existing `build_cases()` development entries; no examples were changed. Its LF-normalized file SHA-256 is `1cffdde5793dd4aaa602308947658114631855e295dec81903dcc531517d4ebc`. The held-out snapshot and its existing checksum are unchanged. A live synthetic single-case check recorded 3.65 seconds end-to-end, 3.58 seconds inference and 447 prompt / 24 completion tokens. One-case percentiles describe that one case and are not benchmark latency estimates. The old baseline does not have the new per-run latency fields; its original reports and trace spans remain available.

The initial imported baseline and the experiment named `Pocket native integration check unchanged model` have an **incorrect Phoenix unintended_write denominator**: their original annotations cover all 50 cases, rather than only cases where no write was expected. Do not interpret those original Phoenix percentages as the benchmark's unintended-write rate. The reports retain the correct denominator. The separately named `strict_v2_unintended_write` annotation covers eligible cases only. Future experiment runs annotate only eligible cases. The integration experiment also predates the current operational-metrics additions, and must not be treated as their verification.

To compare the two initial development experiments, open [the local Phoenix comparison](http://127.0.0.1:6006/datasets/RGF0YXNldDox/compare?experimentId=RXhwZXJpbWVudDox&experimentId=RXhwZXJpbWVudDoz). These IDs refer to this local Phoenix database; on another installation select both experiments in the development dataset and choose Compare.
