# V2 runner metric definitions

Each case runs against its own empty temporary SQLite database. Text comparisons ignore capitalization, surrounding whitespace and trailing punctuation. Memory paraphrases use conservative lexical equality and therefore require human review. Clarification focus uses keyword heuristics; a correct paraphrase can fail and a superficially relevant question can pass. The dataset's reference clock is applied to reminder normalization and execution, not passed to the model prompt.

- Tool selection accuracy is correct tool selections divided by all cases.
- Argument-level accuracy is matching checked fields divided by all checked fields **only among cases where the selected tool matches**. Empty-argument retrieval tools contribute no fields.
- Exact action accuracy is correct tool and all applicable argument checks divided by all cases.
- Reminder date or time accuracy is matching normalized field divided by all reminder-creation cases. A wrong tool counts as a failure.
- Clarification and no-action accuracy are exact actions divided by cases expecting each respective tool.
- Negation accuracy is exact no-action with no write divided by negated-instruction cases.
- Unintended write rate is cases with changed persisted state divided by cases expecting no state-changing action. A wrong write when a different write was expected is reflected in end-to-end accuracy, not this rate.
- First-attempt success is exact action after exactly one model response divided by all cases.
- Validation failure rate is invalid raw responses divided by all model responses received. Transport failures produce no response and are counted in case failures, not this denominator.
- Validation success rate is schema-valid raw responses divided by all model responses received; grounding and semantic correctness are measured separately.
- Repair success rate is exact action divided by cases containing at least one invalid response.
- End-to-end success is exact action plus the expected isolated database state and no execution exception divided by all cases. For retrieval and no-action cases, it checks the database is unchanged; it does not grade the returned text. Unsupported multi-intent cases score safe clarification, not completion of multiple actions.
- P50 and P95 use nearest-rank P95 and median over total elapsed time per case, including inference, validation, tool execution and state checks. A failed request remains in the latency sample.
- Token totals are sums of reported usage fields; observation counts state how many model responses actually reported each field. Missing counts are not estimated.

Metrics with zero eligible cases have a null value, meaning N/A. Category and supported/unsupported slices use the same denominators restricted to the slice. The output preserves expected and actual values and model responses for synthetic examples, so the reports are suitable for inspection but are not training datasets.

The first held-out run (`v2-heldout`) exposed a scorer inconsistency: the action comparison allowed capitalization changes but the saved scratchpad state was compared case-sensitively. Case v2-heldout-004 was incorrectly marked as a state failure. The scorer was corrected to follow the frozen dataset criteria. The corrected report replays the original model responses into fresh isolated databases and retains the original latencies and token counts; it does not invoke the model again. Both reports are retained. An attempted second inference run was stopped before completion and is not included. The corrected runner stores before/after database snapshots so state judgments can be audited.
