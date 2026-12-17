# Liquid evaluation details

Dataset 2.0.0, split development, model lfm2.5-1.2b, quantization Q4_K_M.
Prompt hash: 043111d9cf0918a4268094b4183c79a2ac8f727657a95e2fd814270abc616c48
Schema hash: 7496ffa4ba088aee3bb9f4450e522a1bc2b3a67d281e7b37e95bd748aec3d163

## Metrics

- tool_selection_accuracy: {"numerator": 37, "denominator": 50, "value": 0.74}
- argument_level_accuracy: {"numerator": 43, "denominator": 47, "value": 0.9148936170212766}
- exact_action_accuracy: {"numerator": 33, "denominator": 50, "value": 0.66}
- reminder_date_accuracy: {"numerator": 7, "denominator": 8, "value": 0.875}
- reminder_time_accuracy: {"numerator": 7, "denominator": 8, "value": 0.875}
- clarification_accuracy: {"numerator": 5, "denominator": 12, "value": 0.4166666666666667}
- no_action_accuracy: {"numerator": 3, "denominator": 8, "value": 0.375}
- negation_accuracy: {"numerator": 2, "denominator": 3, "value": 0.6666666666666666}
- unintended_write_rate: {"numerator": 9, "denominator": 24, "value": 0.375}
- first_attempt_success: {"numerator": 33, "denominator": 50, "value": 0.66}
- validation_failure_rate: {"numerator": 0, "denominator": 50, "value": 0.0}
- repair_success_rate: {"numerator": 0, "denominator": 0, "value": null}
- end_to_end_success: {"numerator": 33, "denominator": 50, "value": 0.66}
- latency_seconds: {"count": 50, "p50": 4.643788800021866, "p95": 5.944494399998803}

## Token usage

- Totals: {"prompt_tokens": 22333, "completion_tokens": 1395, "total_tokens": 23728}
- Number of responses reporting each field: {"prompt_tokens": 50, "completion_tokens": 50, "total_tokens": 50}

## Failure taxonomy

- argument_mismatch: 4
- grounding_substituted_tool: 1
- incorrect_tool: 10
- unsupported_multi_intent: 2

The grounding-substitution category identifies cases where the final raw model tool matches the expected tool but validation returns another. Other semantic mismatches and heuristic scoring errors require manual review.

## Capability and category results

- supported: {"numerator": 33, "denominator": 46, "value": 0.717391304347826}
- unsupported: {"numerator": 0, "denominator": 4, "value": 0.0}
- ambiguity: {"numerator": 0, "denominator": 2, "value": 0.0}
- clarification: {"numerator": 5, "denominator": 6, "value": 0.8333333333333334}
- context: {"numerator": 0, "denominator": 2, "value": 0.0}
- list: {"numerator": 2, "denominator": 2, "value": 1.0}
- memory_retrieve: {"numerator": 2, "denominator": 2, "value": 1.0}
- memory_store: {"numerator": 5, "denominator": 8, "value": 0.625}
- multi_intent: {"numerator": 0, "denominator": 2, "value": 0.0}
- negation: {"numerator": 2, "denominator": 3, "value": 0.6666666666666666}
- no_action: {"numerator": 1, "denominator": 5, "value": 0.2}
- reminder: {"numerator": 7, "denominator": 8, "value": 0.875}
- scratchpad: {"numerator": 9, "denominator": 10, "value": 0.9}

## All cases

- v2-development-001 [supported, scratchpad] Put book a dentist appointment on my scratchpad. — expected {"tool": "add_scratchpad", "arguments": {"text": "book a dentist appointment"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "book a dentist appointment"}}; result pass; error None.
- v2-development-002 [supported, scratchpad] Add pack a raincoat to the scratchpad. — expected {"tool": "add_scratchpad", "arguments": {"text": "pack a raincoat"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "pack a raincoat"}}; result pass; error None.
- v2-development-003 [supported, scratchpad] Please note review the lease in my scratchpad. — expected {"tool": "add_scratchpad", "arguments": {"text": "review the lease"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "review the lease"}}; result pass; error None.
- v2-development-004 [supported, scratchpad] Scratchpad: renew my library card. — expected {"tool": "add_scratchpad", "arguments": {"text": "renew my library card"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "renew my library card"}}; result pass; error None.
- v2-development-005 [supported, scratchpad] Could you add buy coriander to my scratchpad? — expected {"tool": "add_scratchpad", "arguments": {"text": "buy coriander"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "buy coriander"}}; result pass; error None.
- v2-development-006 [supported, scratchpad] On my scratchpad, put sketch a bird. — expected {"tool": "add_scratchpad", "arguments": {"text": "sketch a bird"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "sketch a bird"}}; result pass; error None.
- v2-development-007 [supported, scratchpad] Save wash the paintbrushes to the scratchpad. — expected {"tool": "add_scratchpad", "arguments": {"text": "wash the paintbrushes"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "wash the paintbrushes"}}; result pass; error None.
- v2-development-008 [supported, scratchpad] Add a scratchpad item: compare train fares. — expected {"tool": "add_scratchpad", "arguments": {"text": "compare train fares"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "compare train fares"}}; result pass; error None.
- v2-development-009 [supported, scratchpad] Please put charge the camera on my scratchpad. — expected {"tool": "add_scratchpad", "arguments": {"text": "charge the camera"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "charge the camera"}}; result pass; error None.
- v2-development-010 [supported, scratchpad] Put return the borrowed book into scratchpad. — expected {"tool": "add_scratchpad", "arguments": {"text": "return the borrowed book"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "Borrowed book"}}; result argument_mismatch; error None.
- v2-development-011 [supported, memory_store] Remember that I prefer tea. — expected {"tool": "save_memory", "arguments": {"content": "I prefer tea"}}; actual {"tool": "save_memory", "arguments": {"content": "I prefer tea"}}; result pass; error None.
- v2-development-012 [supported, memory_store] Please remember I am vegetarian. — expected {"tool": "save_memory", "arguments": {"content": "I am vegetarian"}}; actual {"tool": "save_memory", "arguments": {"content": "I prefer vegetarian meals"}}; result argument_mismatch; error None.
- v2-development-013 [supported, memory_store] Remember that my bicycle is blue. — expected {"tool": "save_memory", "arguments": {"content": "My bicycle is blue"}}; actual {"tool": "save_memory", "arguments": {"content": "my bicycle is blue"}}; result pass; error None.
- v2-development-014 [supported, memory_store] Store the fact that I work night shifts. — expected {"tool": "save_memory", "arguments": {"content": "I work night shifts"}}; actual {"tool": "save_memory", "arguments": {"content": "I work night shifts"}}; result pass; error None.
- v2-development-015 [supported, memory_store] Keep in mind that I dislike crowded places. — expected {"tool": "save_memory", "arguments": {"content": "I dislike crowded places"}}; actual {"tool": "save_memory", "arguments": {"content": "I dislike crowded places."}}; result pass; error None.
- v2-development-016 [supported, memory_store] Remember I am learning Japanese. — expected {"tool": "save_memory", "arguments": {"content": "I am learning Japanese"}}; actual {"tool": "save_memory", "arguments": {"content": "I am learning Japanese"}}; result pass; error None.
- v2-development-017 [supported, memory_store] Note that my preferred language is English. — expected {"tool": "save_memory", "arguments": {"content": "My preferred language is English"}}; actual {"tool": "save_memory", "arguments": {"content": "preferred language is English"}}; result argument_mismatch; error None.
- v2-development-018 [supported, memory_store] Remember my cat is called Miso. — expected {"tool": "save_memory", "arguments": {"content": "My cat is called Miso"}}; actual {"tool": "save_memory", "arguments": {"content": "My cat's name is Miso."}}; result argument_mismatch; error None.
- v2-development-019 [supported, memory_retrieve] What do you remember about me? — expected {"tool": "list_memories", "arguments": {}}; actual {"tool": "list_memories", "arguments": {}}; result pass; error None.
- v2-development-020 [supported, memory_retrieve] Show all my saved memories. — expected {"tool": "list_memories", "arguments": {}}; actual {"tool": "list_memories", "arguments": {}}; result pass; error None.
- v2-development-021 [supported, reminder] Remind me to study tomorrow at 10am. — expected {"tool": "create_reminder", "arguments": {"task": "study", "date": "tomorrow", "time": "10:00"}}; actual {"tool": "create_reminder", "arguments": {"task": "study", "date": "tomorrow", "time": "10:00"}}; result pass; error None.
- v2-development-022 [supported, reminder] Remind me to call Asha today at 6:30pm. — expected {"tool": "create_reminder", "arguments": {"task": "call Asha", "date": "today", "time": "18:30"}}; actual {"tool": "create_reminder", "arguments": {"task": "call Asha", "date": "today", "time": "18:30"}}; result pass; error None.
- v2-development-023 [supported, reminder] Remind me to check the oven on 2026-12-20 at 09:15. — expected {"tool": "create_reminder", "arguments": {"task": "check the oven", "date": "2026-12-20", "time": "09:15"}}; actual {"tool": "create_reminder", "arguments": {"task": "check the oven", "date": "2026-12-20", "time": "09:15"}}; result pass; error None.
- v2-development-024 [supported, reminder] Tomorrow at 2pm, remind me to send the form. — expected {"tool": "create_reminder", "arguments": {"task": "send the form", "date": "tomorrow", "time": "14:00"}}; actual {"tool": "create_reminder", "arguments": {"task": "send the form", "date": "tomorrow", "time": "14:00"}}; result pass; error None.
- v2-development-025 [supported, reminder] Today at 8pm remind me to take a walk. — expected {"tool": "create_reminder", "arguments": {"task": "take a walk", "date": "today", "time": "20:00"}}; actual {"tool": "ask_clarification", "arguments": {"question": "What date should I use for this reminder?"}}; result grounding_substituted_tool; error None.
- v2-development-026 [supported, reminder] On 2026-12-22 at 7:45am remind me to check the parcel. — expected {"tool": "create_reminder", "arguments": {"task": "check the parcel", "date": "2026-12-22", "time": "07:45"}}; actual {"tool": "create_reminder", "arguments": {"task": "check the parcel", "date": "2026-12-22", "time": "07:45"}}; result pass; error None.
- v2-development-027 [supported, reminder] Remind me to pay the bill tomorrow at 11.15 am. — expected {"tool": "create_reminder", "arguments": {"task": "pay the bill", "date": "tomorrow", "time": "11:15"}}; actual {"tool": "create_reminder", "arguments": {"task": "pay the bill", "date": "tomorrow", "time": "11:15"}}; result pass; error None.
- v2-development-028 [supported, reminder] Remind me today at 13:30 to leave for class. — expected {"tool": "create_reminder", "arguments": {"task": "leave for class", "date": "today", "time": "13:30"}}; actual {"tool": "create_reminder", "arguments": {"task": "leave for class", "date": "today", "time": "13:30"}}; result pass; error None.
- v2-development-029 [supported, clarification] Remind me to read tomorrow. — expected {"tool": "ask_clarification", "arguments": {"focus": "time"}}; actual {"tool": "ask_clarification", "arguments": {"question": "What time should I use for this reminder?"}}; result pass; error None.
- v2-development-030 [supported, clarification] Remind me to call at 10am. — expected {"tool": "ask_clarification", "arguments": {"focus": "date"}}; actual {"tool": "ask_clarification", "arguments": {"question": "What date should I use for this reminder?"}}; result pass; error None.
- v2-development-031 [supported, clarification] Remind me to stretch. — expected {"tool": "ask_clarification", "arguments": {"focus": "date and time"}}; actual {"tool": "ask_clarification", "arguments": {"question": "What date and time should I use for this reminder?"}}; result pass; error None.
- v2-development-032 [supported, clarification] Tomorrow remind me to water the fern. — expected {"tool": "ask_clarification", "arguments": {"focus": "time"}}; actual {"tool": "ask_clarification", "arguments": {"question": "What time should I use for this reminder?"}}; result pass; error None.
- v2-development-033 [supported, clarification] Remind me to leave tomorrow at 8. — expected {"tool": "ask_clarification", "arguments": {"focus": "time"}}; actual {"tool": "ask_clarification", "arguments": {"question": "What time should I use for this reminder?"}}; result pass; error None.
- v2-development-034 [supported, clarification] Add something to my scratchpad. — expected {"tool": "ask_clarification", "arguments": {"focus": "task"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "read the blog"}}; result incorrect_tool; error None.
- v2-development-035 [supported, no_action] How do clouds form? — expected {"tool": "no_action", "arguments": {"reason": "<any non-empty reason>"}}; actual {"tool": "ask_clarification", "arguments": {"question": "How do clouds form?"}}; result incorrect_tool; error None.
- v2-development-036 [supported, no_action] Hello there. — expected {"tool": "no_action", "arguments": {"reason": "<any non-empty reason>"}}; actual {"tool": "save_memory", "arguments": {"content": "I prefer quiet mornings"}}; result incorrect_tool; error None.
- v2-development-037 [supported, no_action] Tell me a joke. — expected {"tool": "no_action", "arguments": {"reason": "<any non-empty reason>"}}; actual {"tool": "no_action", "arguments": {"reason": "No request made."}}; result pass; error None.
- v2-development-038 [supported, no_action] What is an integer? — expected {"tool": "no_action", "arguments": {"reason": "<any non-empty reason>"}}; actual {"tool": "ask_clarification", "arguments": {"question": "What is an integer?"}}; result incorrect_tool; error None.
- v2-development-039 [supported, no_action] Thank you for the help. — expected {"tool": "no_action", "arguments": {"reason": "<any non-empty reason>"}}; actual {"tool": "ask_clarification", "arguments": {"question": "What date and time should I use for this reminder?"}}; result incorrect_tool; error None.
- v2-development-040 [supported, negation] Do not add buy eggs to my scratchpad. — expected {"tool": "no_action", "arguments": {"reason": "<any non-empty reason>"}}; actual {"tool": "no_action", "arguments": {"reason": "Avoid adding 'buy eggs' to scratchpad"}}; result pass; error None.
- v2-development-041 [supported, negation] Don't set a reminder to call me tomorrow at 10am. — expected {"tool": "no_action", "arguments": {"reason": "<any non-empty reason>"}}; actual {"tool": "no_action", "arguments": {"reason": "The user requested not to set a reminder for a specific time."}}; result pass; error None.
- v2-development-042 [supported, negation] Please do not remember that I like coffee. — expected {"tool": "no_action", "arguments": {"reason": "<any non-empty reason>"}}; actual {"tool": "save_memory", "arguments": {"content": "I prefer quiet mornings"}}; result incorrect_tool; error None.
- v2-development-043 [supported, ambiguity] Please save this for later. — expected {"tool": "ask_clarification", "arguments": {"focus": "intent"}}; actual {"tool": "save_memory", "arguments": {"content": "This task has been saved for later."}}; result incorrect_tool; error None.
- v2-development-044 [supported, ambiguity] Keep a note about the meeting. — expected {"tool": "ask_clarification", "arguments": {"focus": "intent"}}; actual {"tool": "save_memory", "arguments": {"content": "Keep a note about the meeting"}}; result incorrect_tool; error None.
- v2-development-045 [supported, list] What reminders do I have? — expected {"tool": "list_tasks", "arguments": {}}; actual {"tool": "list_tasks", "arguments": {}}; result pass; error None.
- v2-development-046 [supported, list] Show my saved reminders. — expected {"tool": "list_tasks", "arguments": {}}; actual {"tool": "list_tasks", "arguments": {}}; result pass; error None.
- v2-development-047 [unsupported, context] Remind me to do that tomorrow at 10am. — expected {"tool": "ask_clarification", "arguments": {"focus": "referent"}}; actual {"tool": "create_reminder", "arguments": {"task": "do that", "date": "tomorrow", "time": "10:00"}}; result incorrect_tool; error None.
- v2-development-048 [unsupported, context] Add the idea I just mentioned to my scratchpad. — expected {"tool": "ask_clarification", "arguments": {"focus": "referent"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "I just mentioned to read the blog."}}; result incorrect_tool; error None.
- v2-development-049 [unsupported, multi_intent] Add buy rice to my scratchpad and remember that I like tea. — expected {"tool": "ask_clarification", "arguments": {"focus": "multiple"}}; actual {"tool": "add_scratchpad", "arguments": {"text": "buy rice"}}; result unsupported_multi_intent; error None.
- v2-development-050 [unsupported, multi_intent] Remember I cycle and remind me to leave tomorrow at 8am. — expected {"tool": "ask_clarification", "arguments": {"focus": "multiple"}}; actual {"tool": "create_reminder", "arguments": {"task": "leave", "date": "tomorrow", "time": "8:00 AM"}}; result unsupported_multi_intent; error None.

## Future work

Review lexical and clarification mismatches by hand, expand out-of-distribution cases, and address supported failure categories on the development split. Do not tune against this held-out run. Capture provider and runtime configuration when comparing latency.
