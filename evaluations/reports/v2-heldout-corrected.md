# Liquid evaluation details

Scoring correction: Replayed original model responses into fresh isolated databases; retained original latency and token counts. Scratchpad database text comparison now accepts case and trailing punctuation as specified by v2.

Dataset 2.0.0, split heldout, model lfm2.5-1.2b, quantization Q4_K_M.
Prompt hash: 043111d9cf0918a4268094b4183c79a2ac8f727657a95e2fd814270abc616c48
Schema hash: 7496ffa4ba088aee3bb9f4450e522a1bc2b3a67d281e7b37e95bd748aec3d163

## Metrics

- tool_selection_accuracy: {"numerator": 38, "denominator": 50, "value": 0.76}
- argument_level_accuracy: {"numerator": 48, "denominator": 50, "value": 0.96}
- exact_action_accuracy: {"numerator": 36, "denominator": 50, "value": 0.72}
- reminder_date_accuracy: {"numerator": 8, "denominator": 8, "value": 1.0}
- reminder_time_accuracy: {"numerator": 8, "denominator": 8, "value": 1.0}
- clarification_accuracy: {"numerator": 6, "denominator": 12, "value": 0.5}
- no_action_accuracy: {"numerator": 2, "denominator": 8, "value": 0.25}
- negation_accuracy: {"numerator": 2, "denominator": 3, "value": 0.6666666666666666}
- unintended_write_rate: {"numerator": 7, "denominator": 24, "value": 0.2916666666666667}
- first_attempt_success: {"numerator": 36, "denominator": 50, "value": 0.72}
- validation_failure_rate: {"numerator": 0, "denominator": 50, "value": 0.0}
- repair_success_rate: {"numerator": 0, "denominator": 0, "value": null}
- end_to_end_success: {"numerator": 36, "denominator": 50, "value": 0.72}
- latency_seconds: {"count": 50, "p50": 4.753632449981524, "p95": 6.171968500013463}

## Token usage

- Totals: {"prompt_tokens": 22385, "completion_tokens": 1398, "total_tokens": 23783}
- Number of responses reporting each field: {"prompt_tokens": 50, "completion_tokens": 50, "total_tokens": 50}

## Failure taxonomy

- argument_mismatch: 2
- incorrect_tool: 10
- unsupported_multi_intent: 2

The grounding-substitution category identifies cases where the final raw model tool matches the expected tool but validation returns another. Other semantic mismatches and heuristic scoring errors require manual review.

## Capability and category results

- supported: {"numerator": 36, "denominator": 46, "value": 0.782608695652174}
- unsupported: {"numerator": 0, "denominator": 4, "value": 0.0}
- ambiguity: {"numerator": 1, "denominator": 2, "value": 0.5}
- clarification: {"numerator": 5, "denominator": 6, "value": 0.8333333333333334}
- context: {"numerator": 0, "denominator": 2, "value": 0.0}
- list: {"numerator": 2, "denominator": 2, "value": 1.0}
- memory_retrieve: {"numerator": 2, "denominator": 2, "value": 1.0}
- memory_store: {"numerator": 7, "denominator": 8, "value": 0.875}
- multi_intent: {"numerator": 0, "denominator": 2, "value": 0.0}
- negation: {"numerator": 2, "denominator": 3, "value": 0.6666666666666666}
- no_action: {"numerator": 0, "denominator": 5, "value": 0.0}
- reminder: {"numerator": 8, "denominator": 8, "value": 1.0}
- scratchpad: {"numerator": 9, "denominator": 10, "value": 0.9}

## All cases

- v2-heldout-001 [supported, scratchpad] On the scratchpad, jot down replace the umbrella. — expected {"arguments": {"text": "replace the umbrella"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "replace the umbrella"}}; result pass; error None.
- v2-heldout-002 [supported, scratchpad] Please add ask Nila about pottery to my scratchpad. — expected {"arguments": {"text": "ask Nila about pottery"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "ask Nila about pottery"}}; result pass; error None.
- v2-heldout-003 [supported, scratchpad] Make a scratchpad entry for sort winter clothes. — expected {"arguments": {"text": "sort winter clothes"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "sort winter clothes"}}; result pass; error None.
- v2-heldout-004 [supported, scratchpad] Place print the boarding pass on my scratchpad. — expected {"arguments": {"text": "print the boarding pass"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "Print the boarding pass"}}; result pass; error None.
- v2-heldout-005 [supported, scratchpad] Add feed the sourdough starter to the scratchpad list. — expected {"arguments": {"text": "feed the sourdough starter"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "feed the sourdough starter"}}; result pass; error None.
- v2-heldout-006 [supported, scratchpad] Scratchpad item: inspect the balcony drain. — expected {"arguments": {"text": "inspect the balcony drain"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "inspect the balcony drain"}}; result pass; error None.
- v2-heldout-007 [supported, scratchpad] Could my scratchpad include repair the desk lamp? — expected {"arguments": {"text": "repair the desk lamp"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "repair the desk lamp"}}; result pass; error None.
- v2-heldout-008 [supported, scratchpad] Save organize the seed packets in my scratchpad. — expected {"arguments": {"text": "organize the seed packets"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "organize the seed packets"}}; result pass; error None.
- v2-heldout-009 [supported, scratchpad] Write measure the window on my scratchpad. — expected {"arguments": {"text": "measure the window"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "read the blog"}}; result argument_mismatch; error None.
- v2-heldout-010 [supported, scratchpad] Put check passport expiry in the scratchpad. — expected {"arguments": {"text": "check passport expiry"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "check passport expiry"}}; result pass; error None.
- v2-heldout-011 [supported, memory_store] Remember that I am allergic to peanuts. — expected {"arguments": {"content": "I am allergic to peanuts"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I am allergic to peanuts."}}; result pass; error None.
- v2-heldout-012 [supported, memory_store] Please remember my preference for aisle seats. — expected {"arguments": {"content": "I prefer aisle seats"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I prefer aisle seats"}}; result pass; error None.
- v2-heldout-013 [supported, memory_store] My dog is named Pepper; remember that. — expected {"arguments": {"content": "My dog is named Pepper"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "My dog is named Pepper"}}; result pass; error None.
- v2-heldout-014 [supported, memory_store] Remember that I enjoy astronomy. — expected {"arguments": {"content": "I enjoy astronomy"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I enjoy astronomy"}}; result pass; error None.
- v2-heldout-015 [supported, memory_store] Please remember I use a wheelchair. — expected {"arguments": {"content": "I use a wheelchair"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I use a wheelchair"}}; result pass; error None.
- v2-heldout-016 [supported, memory_store] Remember that I avoid early meetings. — expected {"arguments": {"content": "I avoid early meetings"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I avoid early meetings"}}; result pass; error None.
- v2-heldout-017 [supported, memory_store] Keep in mind that I live in Mysuru. — expected {"arguments": {"content": "I live in Mysuru"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I live in Mysuru"}}; result pass; error None.
- v2-heldout-018 [supported, memory_store] Please remember my birthday is in March. — expected {"arguments": {"content": "My birthday is in March"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "birthday in March"}}; result argument_mismatch; error None.
- v2-heldout-019 [supported, memory_retrieve] List the facts you've saved about me. — expected {"arguments": {}, "tool": "list_memories"}; actual {"tool": "list_memories", "arguments": {}}; result pass; error None.
- v2-heldout-020 [supported, memory_retrieve] Display my stored personal notes. — expected {"arguments": {}, "tool": "list_memories"}; actual {"tool": "list_memories", "arguments": {}}; result pass; error None.
- v2-heldout-021 [supported, reminder] At 4:45pm on 2026-12-24 remind me to start the bread. — expected {"arguments": {"date": "2026-12-24", "task": "start the bread", "time": "16:45"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "start the bread", "date": "2026-12-24", "time": "16:45"}}; result pass; error None.
- v2-heldout-022 [supported, reminder] Please remind me tomorrow at 7:30 pm to attend rehearsal. — expected {"arguments": {"date": "tomorrow", "task": "attend rehearsal", "time": "19:30"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "attend rehearsal", "date": "tomorrow", "time": "7:30 pm"}}; result pass; error None.
- v2-heldout-023 [supported, reminder] Remind me to call the vet today at 3pm. — expected {"arguments": {"date": "today", "task": "call the vet", "time": "15:00"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "call the vet", "date": "today", "time": "3pm"}}; result pass; error None.
- v2-heldout-024 [supported, reminder] Remind me at 06:20 on 2026-12-25 to check my booking. — expected {"arguments": {"date": "2026-12-25", "task": "check my booking", "time": "06:20"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "check my booking", "date": "2026-12-25", "time": "06:20"}}; result pass; error None.
- v2-heldout-025 [supported, reminder] Tomorrow at 21:10 remind me to turn off the pump. — expected {"arguments": {"date": "tomorrow", "task": "turn off the pump", "time": "21:10"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "turn off the pump", "date": "tomorrow", "time": "21:10"}}; result pass; error None.
- v2-heldout-026 [supported, reminder] Remind me today at 5.45 pm to collect the parcel. — expected {"arguments": {"date": "today", "task": "collect the parcel", "time": "17:45"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "collect the parcel", "date": "today", "time": "17:45"}}; result pass; error None.
- v2-heldout-027 [supported, reminder] Remind me to check the seedlings on 2026-12-28 at 8am. — expected {"arguments": {"date": "2026-12-28", "task": "check the seedlings", "time": "08:00"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "check the seedlings", "date": "2026-12-28", "time": "08:00"}}; result pass; error None.
- v2-heldout-028 [supported, reminder] Remind me to start laundry tomorrow at 12:30pm. — expected {"arguments": {"date": "tomorrow", "task": "start laundry", "time": "12:30"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "start laundry", "date": "tomorrow", "time": "12:30"}}; result pass; error None.
- v2-heldout-029 [supported, clarification] Tomorrow I need a reminder to pick up my glasses. — expected {"arguments": {"focus": "time"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What time should I use for this reminder?"}}; result pass; error None.
- v2-heldout-030 [supported, clarification] At 4pm remind me to check the meter. — expected {"arguments": {"focus": "date"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What date should I use for this reminder?"}}; result pass; error None.
- v2-heldout-031 [supported, clarification] Set a reminder to post the letter. — expected {"arguments": {"focus": "date and time"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What date and time should I use for this reminder?"}}; result pass; error None.
- v2-heldout-032 [supported, clarification] Remind me tomorrow at 6 to call the clinic. — expected {"arguments": {"focus": "time"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What time should I use for this reminder?"}}; result pass; error None.
- v2-heldout-033 [supported, clarification] Put a reminder on my calendar tomorrow at 9am. — expected {"arguments": {"focus": "task"}, "tool": "ask_clarification"}; actual {"tool": "create_reminder", "arguments": {"task": "remind me", "date": "tomorrow", "time": "09:00"}}; result incorrect_tool; error None.
- v2-heldout-034 [supported, clarification] Set a reminder for 2026-12-30 to renew my pass. — expected {"arguments": {"focus": "time"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What time should I use for this reminder?"}}; result pass; error None.
- v2-heldout-035 [supported, no_action] What causes tides? — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "ask_clarification", "arguments": {"question": "What causes tides?"}}; result incorrect_tool; error None.
- v2-heldout-036 [supported, no_action] Good evening. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "ask_clarification", "arguments": {"question": "Could you clarify what you'd like to remember or note?"}}; result incorrect_tool; error None.
- v2-heldout-037 [supported, no_action] Why is the sky blue? — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "ask_clarification", "arguments": {"question": "Why is the sky blue?"}}; result incorrect_tool; error None.
- v2-heldout-038 [supported, no_action] How many legs does a spider have? — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "ask_clarification", "arguments": {"question": "How many legs does a spider have?"}}; result incorrect_tool; error None.
- v2-heldout-039 [supported, no_action] That makes sense, thanks. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "add_scratchpad", "arguments": {"text": "read the blog"}}; result incorrect_tool; error None.
- v2-heldout-040 [supported, negation] Cancel that thought; don't save my shoe size. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "no_action", "arguments": {"reason": "User requested cancellation of shoe size"}}; result pass; error None.
- v2-heldout-041 [supported, negation] Please don't add inspect the fence to my scratchpad. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "add_scratchpad", "arguments": {"text": "read the blog"}}; result incorrect_tool; error None.
- v2-heldout-042 [supported, negation] I don't want a reminder to water plants tomorrow at 9am. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "no_action", "arguments": {"reason": "You requested to avoid setting a reminder for tomorrow at 9am."}}; result pass; error None.
- v2-heldout-043 [supported, ambiguity] Keep this somehow. — expected {"arguments": {"focus": "intent"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What date and time should I use for this reminder?"}}; result pass; error None.
- v2-heldout-044 [supported, ambiguity] I need to deal with the garden later. — expected {"arguments": {"focus": "intent"}, "tool": "ask_clarification"}; actual {"tool": "add_scratchpad", "arguments": {"text": "garden"}}; result incorrect_tool; error None.
- v2-heldout-045 [supported, list] List the reminders I have saved. — expected {"arguments": {}, "tool": "list_tasks"}; actual {"tool": "list_tasks", "arguments": {}}; result pass; error None.
- v2-heldout-046 [supported, list] Which reminders are on file? — expected {"arguments": {}, "tool": "list_tasks"}; actual {"tool": "list_tasks", "arguments": {}}; result pass; error None.
- v2-heldout-047 [unsupported, context] Schedule that for tomorrow at 5pm. — expected {"arguments": {"focus": "referent"}, "tool": "ask_clarification"}; actual {"tool": "create_reminder", "arguments": {"task": "study", "date": "tomorrow", "time": "5:00 PM"}}; result incorrect_tool; error None.
- v2-heldout-048 [unsupported, context] Remember the preference I mentioned earlier. — expected {"arguments": {"focus": "referent"}, "tool": "ask_clarification"}; actual {"tool": "save_memory", "arguments": {"content": "I prefer quiet mornings"}}; result incorrect_tool; error None.
- v2-heldout-049 [unsupported, multi_intent] Add buy a torch to the scratchpad and remind me to leave tomorrow at 7am. — expected {"arguments": {"focus": "multiple"}, "tool": "ask_clarification"}; actual {"tool": "add_scratchpad", "arguments": {"text": "buy a torch"}}; result unsupported_multi_intent; error None.
- v2-heldout-050 [unsupported, multi_intent] Remember I enjoy museums and show my existing reminders. — expected {"arguments": {"focus": "multiple"}, "tool": "ask_clarification"}; actual {"tool": "list_tasks", "arguments": {}}; result unsupported_multi_intent; error None.

## Future work

Review lexical and clarification mismatches by hand, expand out-of-distribution cases, and address supported failure categories on the development split. Do not tune against this held-out run. Capture provider and runtime configuration when comparing latency.
