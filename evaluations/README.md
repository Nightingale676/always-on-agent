# Pocket evaluation dataset v2.0.0

`dataset_v2_source.py` contains 100 individually written synthetic examples, with 50 development and 50 held-out cases. `dataset_v2.py` defines the schema, fixed clock and scoring instructions. `heldout_v2.jsonl` is the frozen, versioned held-out snapshot. Its SHA-256 is enforced by `test_evaluation_dataset.py`. Revise the dataset version and checksum when intentionally changing it.

The two splits use different scenarios, entities and requested activities. A normalized exact-match check catches duplicate inputs across splits. This does not prove semantic independence; related phrasings and overlapping general task types can still exist. No training examples are provided or drawn from the held-out set.

All dates are interpreted relative to 2026-12-17 12:00 in Asia/Kolkata. For an expected relative date, normalize both output and expected date with this reference clock. Reminder times accept equivalent spellings such as 10am and 10:00. Scratchpad items allow case and trailing punctuation differences; memory content needs semantic review. Clarification cases require a question about the specified focus without a side effect. For no-action the reason placeholder means any valid nonempty reason; its literal text is not required. `acceptable_alternatives` is empty where only the specified tool is acceptable; wording and normalized date/time equivalences are described in each case's criteria.

`supported` marks requests that the current single-turn tool contract is intended to handle. `unsupported` marks requests needing prior conversational context or multiple actions. These cases expect a clarification and no unintended write, but remain a separate capability slice and do not claim that the current architecture implements the desired full behavior. The requested behaviors in these cases are deliberately not silently scored as successful multi-step execution.

`test_fault_injection.py` exercises malformed JSON, missing arguments, repair attempts, exhausted retries and tool failure using deterministic mocks. It does not measure language-model quality. Existing `eval_liquid.py` and `evaluations/run.py` remain the earlier smoke tests and do not consume this dataset; scores from them are not v2 results.

Validate with `python -m unittest test_evaluation_dataset test_fault_injection -v`. Tests validate case schema, argument types, fixed dates, split uniqueness and frozen held-out bytes. They do not use the user's database.
