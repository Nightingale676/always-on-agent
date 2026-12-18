# Phase 1F development failure analysis

The 5ab4ae48 development baseline is the source of these observations. Examples are synthetic. Strict matching can classify a harmless paraphrase of a memory or task as incorrect; these cases need human review and are not proof of incorrect intent.

- Intent recognition and tool selection: greetings and knowledge questions sometimes produced clarification instead of no action.
- Missing information: a non-specific request to add an unspecified item led to a scratchpad write instead of a question.
- Negation: a request not to remember a preference led to a memory write.
- Ambiguity and missing context: "save this for later" and requests referring to a previously mentioned idea caused a write, despite the absent referent.
- Multi-intent: requests containing two separate actions produced only one, rather than asking which to handle.
- Reminder grounding: some valid explicit time requests were rejected by the separate date/time evidence check.
- Argument extraction: some valid tool choices failed strict matching because the saved text differed from the expected text; these require individual review rather than automatic semantic approval.

The prompt experiment asks the model to distinguish discussion, negation and missing context from authorization. The execution policy experiment separately checks a trusted source, request intent and content grounding. The latter uses conservative string-based rules, can block legitimate paraphrases, and cannot prove human intent. Treat it as a defense in depth for this narrow interface, not a general prompt-injection solution.

On the 50 development cases, baseline / prompt only / policy only / combined strict end-to-end results were 33 / 33 / 29 / 31. Unintended writes among the 24 cases expecting no write were 8 / 8 / 1 / 1. The combined configuration was selected before examining any new held-out results because it retained the policy's lower observed write rate while blocking fewer cases than policy alone. A remaining ambiguous development request produced an unintended memory write. Some legitimate requests were also blocked. These are measured results on a small synthetic set, not a guarantee of safety. The experiments were run with a dirty working tree; prompt and schema hashes were recorded, but the earlier policy-only experiment did not record a policy file hash. The policy used for the final validation is frozen in the subsequent local commit.
