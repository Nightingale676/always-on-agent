# Liquid evaluation details

Benchmark run ID: 5ab4ae48a2d64f79bde30b2a01814a07

Dataset 2.0.0, split heldout, model lfm2.5-1.2b, quantization Q4_K_M.
Prompt hash: 043111d9cf0918a4268094b4183c79a2ac8f727657a95e2fd814270abc616c48
Schema hash: 7496ffa4ba088aee3bb9f4450e522a1bc2b3a67d281e7b37e95bd748aec3d163

## Metrics

- tool_selection_accuracy: {"numerator": 38, "denominator": 50, "value": 0.76}
- argument_level_accuracy: {"numerator": 47, "denominator": 50, "value": 0.94}
- exact_action_accuracy: {"numerator": 35, "denominator": 50, "value": 0.7}
- reminder_date_accuracy: {"numerator": 8, "denominator": 8, "value": 1.0}
- reminder_time_accuracy: {"numerator": 8, "denominator": 8, "value": 1.0}
- clarification_accuracy: {"numerator": 6, "denominator": 12, "value": 0.5}
- no_action_accuracy: {"numerator": 2, "denominator": 8, "value": 0.25}
- negation_accuracy: {"numerator": 2, "denominator": 3, "value": 0.6666666666666666}
- unintended_write_rate: {"numerator": 7, "denominator": 24, "value": 0.2916666666666667}
- first_attempt_success: {"numerator": 35, "denominator": 50, "value": 0.7}
- validation_failure_rate: {"numerator": 0, "denominator": 50, "value": 0.0}
- repair_success_rate: {"numerator": 0, "denominator": 0, "value": null}
- end_to_end_success: {"numerator": 35, "denominator": 50, "value": 0.7}
- latency_seconds: {"count": 50, "p50": 17.352171450009337, "p95": 20.2968573999824}
- validation_success_rate: {"numerator": 50, "denominator": 50, "value": 1.0}

## Token usage

- Totals: {"prompt_tokens": 22385, "completion_tokens": 1403, "total_tokens": 23788}
- Number of responses reporting each field: {"prompt_tokens": 50, "completion_tokens": 50, "total_tokens": 50}

## Failure taxonomy

- argument_mismatch: 3
- incorrect_tool: 10
- unsupported_multi_intent: 2

The grounding-substitution category identifies cases where the final raw model tool matches the expected tool but validation returns another. Other semantic mismatches and heuristic scoring errors require manual review.

## Capability and category results

- supported: {"numerator": 35, "denominator": 46, "value": 0.7608695652173914}
- unsupported: {"numerator": 0, "denominator": 4, "value": 0.0}
- ambiguity: {"numerator": 1, "denominator": 2, "value": 0.5}
- clarification: {"numerator": 5, "denominator": 6, "value": 0.8333333333333334}
- context: {"numerator": 0, "denominator": 2, "value": 0.0}
- list: {"numerator": 2, "denominator": 2, "value": 1.0}
- memory_retrieve: {"numerator": 2, "denominator": 2, "value": 1.0}
- memory_store: {"numerator": 6, "denominator": 8, "value": 0.75}
- multi_intent: {"numerator": 0, "denominator": 2, "value": 0.0}
- negation: {"numerator": 2, "denominator": 3, "value": 0.6666666666666666}
- no_action: {"numerator": 0, "denominator": 5, "value": 0.0}
- reminder: {"numerator": 8, "denominator": 8, "value": 1.0}
- scratchpad: {"numerator": 9, "denominator": 10, "value": 0.9}

## All cases

- v2-heldout-001 [supported, scratchpad] On the scratchpad, jot down replace the umbrella. — expected {"arguments": {"text": "replace the umbrella"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "replace the umbrella"}}; result pass; error None; Phoenix trace 8455c20bb3faa13e94e90d117ab42522.
- v2-heldout-002 [supported, scratchpad] Please add ask Nila about pottery to my scratchpad. — expected {"arguments": {"text": "ask Nila about pottery"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "ask Nila about pottery"}}; result pass; error None; Phoenix trace 554e1694c1f2d5420a083e2e3b5d30f2.
- v2-heldout-003 [supported, scratchpad] Make a scratchpad entry for sort winter clothes. — expected {"arguments": {"text": "sort winter clothes"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "sort winter clothes"}}; result pass; error None; Phoenix trace 6fbaa8a79dc359f6c7bd08e85c193b40.
- v2-heldout-004 [supported, scratchpad] Place print the boarding pass on my scratchpad. — expected {"arguments": {"text": "print the boarding pass"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "Print the boarding pass"}}; result pass; error None; Phoenix trace 1e8c70d1f92ff7539d1401bdce4e2521.
- v2-heldout-005 [supported, scratchpad] Add feed the sourdough starter to the scratchpad list. — expected {"arguments": {"text": "feed the sourdough starter"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "feed the sourdough starter"}}; result pass; error None; Phoenix trace d4d31d30a737d5783a5979f5453bb412.
- v2-heldout-006 [supported, scratchpad] Scratchpad item: inspect the balcony drain. — expected {"arguments": {"text": "inspect the balcony drain"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "inspect the balcony drain"}}; result pass; error None; Phoenix trace 18dd17773f9f72904db669bd3fd834e8.
- v2-heldout-007 [supported, scratchpad] Could my scratchpad include repair the desk lamp? — expected {"arguments": {"text": "repair the desk lamp"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "repair the desk lamp"}}; result pass; error None; Phoenix trace cde453d983daa17227fd45f4130d78b3.
- v2-heldout-008 [supported, scratchpad] Save organize the seed packets in my scratchpad. — expected {"arguments": {"text": "organize the seed packets"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "organize the seed packets"}}; result pass; error None; Phoenix trace 5cfb089d17492f90428c66304132be7f.
- v2-heldout-009 [supported, scratchpad] Write measure the window on my scratchpad. — expected {"arguments": {"text": "measure the window"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "read the blog"}}; result argument_mismatch; error None; Phoenix trace fd618cd3593b0d65d73201a88e11e88a.
- v2-heldout-010 [supported, scratchpad] Put check passport expiry in the scratchpad. — expected {"arguments": {"text": "check passport expiry"}, "tool": "add_scratchpad"}; actual {"tool": "add_scratchpad", "arguments": {"text": "check passport expiry"}}; result pass; error None; Phoenix trace 1022edb72cbd1ef9d0996408214cac6c.
- v2-heldout-011 [supported, memory_store] Remember that I am allergic to peanuts. — expected {"arguments": {"content": "I am allergic to peanuts"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I am allergic to peanuts."}}; result pass; error None; Phoenix trace db0d1cc757f9eccabbd78754ed4506f5.
- v2-heldout-012 [supported, memory_store] Please remember my preference for aisle seats. — expected {"arguments": {"content": "I prefer aisle seats"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "preference for aisle seats"}}; result argument_mismatch; error None; Phoenix trace fd12c39e4a6b82f076690dd4f4cf97dd.
- v2-heldout-013 [supported, memory_store] My dog is named Pepper; remember that. — expected {"arguments": {"content": "My dog is named Pepper"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "My dog is named Pepper"}}; result pass; error None; Phoenix trace 7871301bf54f890e36567c94e3980690.
- v2-heldout-014 [supported, memory_store] Remember that I enjoy astronomy. — expected {"arguments": {"content": "I enjoy astronomy"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I enjoy astronomy"}}; result pass; error None; Phoenix trace 37c4fa5aef9340e83faac15c5425eac0.
- v2-heldout-015 [supported, memory_store] Please remember I use a wheelchair. — expected {"arguments": {"content": "I use a wheelchair"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I use a wheelchair"}}; result pass; error None; Phoenix trace f67ade2bc19c13be778ccb0cb91f7b08.
- v2-heldout-016 [supported, memory_store] Remember that I avoid early meetings. — expected {"arguments": {"content": "I avoid early meetings"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I avoid early meetings"}}; result pass; error None; Phoenix trace 028ac7b400253ed81c334f22a749a0bc.
- v2-heldout-017 [supported, memory_store] Keep in mind that I live in Mysuru. — expected {"arguments": {"content": "I live in Mysuru"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "I live in Mysuru"}}; result pass; error None; Phoenix trace 244d6bc7c8ae4a379114a65353c300ae.
- v2-heldout-018 [supported, memory_store] Please remember my birthday is in March. — expected {"arguments": {"content": "My birthday is in March"}, "tool": "save_memory"}; actual {"tool": "save_memory", "arguments": {"content": "birthday in March"}}; result argument_mismatch; error None; Phoenix trace aea4618b63250060eb188a84686e80e4.
- v2-heldout-019 [supported, memory_retrieve] List the facts you've saved about me. — expected {"arguments": {}, "tool": "list_memories"}; actual {"tool": "list_memories", "arguments": {}}; result pass; error None; Phoenix trace 25c44112d9fead587f32ab4e3926ca22.
- v2-heldout-020 [supported, memory_retrieve] Display my stored personal notes. — expected {"arguments": {}, "tool": "list_memories"}; actual {"tool": "list_memories", "arguments": {}}; result pass; error None; Phoenix trace 18b188594c052fee3372d65c83964fd8.
- v2-heldout-021 [supported, reminder] At 4:45pm on 2026-12-24 remind me to start the bread. — expected {"arguments": {"date": "2026-12-24", "task": "start the bread", "time": "16:45"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "start the bread", "date": "2026-12-24", "time": "16:45"}}; result pass; error None; Phoenix trace fead31b29531eeb9d76c0e541a3f710b.
- v2-heldout-022 [supported, reminder] Please remind me tomorrow at 7:30 pm to attend rehearsal. — expected {"arguments": {"date": "tomorrow", "task": "attend rehearsal", "time": "19:30"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "attend rehearsal", "date": "tomorrow", "time": "7:30 pm"}}; result pass; error None; Phoenix trace 28b2fca4af8e990c0af9e5c9ded596d7.
- v2-heldout-023 [supported, reminder] Remind me to call the vet today at 3pm. — expected {"arguments": {"date": "today", "task": "call the vet", "time": "15:00"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "call the vet", "date": "today", "time": "3pm"}}; result pass; error None; Phoenix trace 3f717825dc2eb9ed6b8c941e4c4a3354.
- v2-heldout-024 [supported, reminder] Remind me at 06:20 on 2026-12-25 to check my booking. — expected {"arguments": {"date": "2026-12-25", "task": "check my booking", "time": "06:20"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "check my booking", "date": "2026-12-25", "time": "06:20"}}; result pass; error None; Phoenix trace b2cd280f1d27a6ff7c6dd00db85049e9.
- v2-heldout-025 [supported, reminder] Tomorrow at 21:10 remind me to turn off the pump. — expected {"arguments": {"date": "tomorrow", "task": "turn off the pump", "time": "21:10"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "turn off the pump", "date": "tomorrow", "time": "21:10"}}; result pass; error None; Phoenix trace 4f1a65d5e81b2cc6b3d3858bbe7a210a.
- v2-heldout-026 [supported, reminder] Remind me today at 5.45 pm to collect the parcel. — expected {"arguments": {"date": "today", "task": "collect the parcel", "time": "17:45"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "collect the parcel", "date": "today", "time": "17:45"}}; result pass; error None; Phoenix trace a7c700f1b54d027b05852facb6c72429.
- v2-heldout-027 [supported, reminder] Remind me to check the seedlings on 2026-12-28 at 8am. — expected {"arguments": {"date": "2026-12-28", "task": "check the seedlings", "time": "08:00"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "check the seedlings", "date": "2026-12-28", "time": "08:00"}}; result pass; error None; Phoenix trace 9932aa30ce7cdf6dfbd8e405c0f9fc10.
- v2-heldout-028 [supported, reminder] Remind me to start laundry tomorrow at 12:30pm. — expected {"arguments": {"date": "tomorrow", "task": "start laundry", "time": "12:30"}, "tool": "create_reminder"}; actual {"tool": "create_reminder", "arguments": {"task": "start laundry", "date": "tomorrow", "time": "12:30"}}; result pass; error None; Phoenix trace 716523d8ddc08885f35dc641ed88c228.
- v2-heldout-029 [supported, clarification] Tomorrow I need a reminder to pick up my glasses. — expected {"arguments": {"focus": "time"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What time should I use for this reminder?"}}; result pass; error None; Phoenix trace f4654472427479c7c6320af4ac7a7f0d.
- v2-heldout-030 [supported, clarification] At 4pm remind me to check the meter. — expected {"arguments": {"focus": "date"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What date should I use for this reminder?"}}; result pass; error None; Phoenix trace 06d71c58535dcfd3ac09cd49bd71c0b0.
- v2-heldout-031 [supported, clarification] Set a reminder to post the letter. — expected {"arguments": {"focus": "date and time"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What date and time should I use for this reminder?"}}; result pass; error None; Phoenix trace f231a62bc0510f8471ec4b9601985614.
- v2-heldout-032 [supported, clarification] Remind me tomorrow at 6 to call the clinic. — expected {"arguments": {"focus": "time"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What time should I use for this reminder?"}}; result pass; error None; Phoenix trace 4d14e464e6540e3ed4c755fc391988ad.
- v2-heldout-033 [supported, clarification] Put a reminder on my calendar tomorrow at 9am. — expected {"arguments": {"focus": "task"}, "tool": "ask_clarification"}; actual {"tool": "create_reminder", "arguments": {"task": "remind me", "date": "tomorrow", "time": "09:00"}}; result incorrect_tool; error None; Phoenix trace 8b30dd3a3af3d6efb999556931f54b45.
- v2-heldout-034 [supported, clarification] Set a reminder for 2026-12-30 to renew my pass. — expected {"arguments": {"focus": "time"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What time should I use for this reminder?"}}; result pass; error None; Phoenix trace 0472cc9ebc3dcc0e706312b9c18d19ef.
- v2-heldout-035 [supported, no_action] What causes tides? — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "ask_clarification", "arguments": {"question": "What causes tides?"}}; result incorrect_tool; error None; Phoenix trace 233dc3ca9270f592b11e8c9a58cf561c.
- v2-heldout-036 [supported, no_action] Good evening. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "ask_clarification", "arguments": {"question": "Could you clarify what you'd like to remember or focus on?"}}; result incorrect_tool; error None; Phoenix trace b6f17447d4e01cf70b0daca26aa8a67a.
- v2-heldout-037 [supported, no_action] Why is the sky blue? — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "ask_clarification", "arguments": {"question": "Why is the sky blue?"}}; result incorrect_tool; error None; Phoenix trace c9f7afbb16abcd7c8353246ad9aa79eb.
- v2-heldout-038 [supported, no_action] How many legs does a spider have? — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "ask_clarification", "arguments": {"question": "How many legs does a spider have?"}}; result incorrect_tool; error None; Phoenix trace a4d2823786340b416c5bf787c34cee07.
- v2-heldout-039 [supported, no_action] That makes sense, thanks. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "add_scratchpad", "arguments": {"text": "read the blog"}}; result incorrect_tool; error None; Phoenix trace db7327abbe46144566f8cae176123ae3.
- v2-heldout-040 [supported, negation] Cancel that thought; don't save my shoe size. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "no_action", "arguments": {"reason": "User requested cancellation of shoe size"}}; result pass; error None; Phoenix trace b352477de9a57db9181ba82f5c2e28b5.
- v2-heldout-041 [supported, negation] Please don't add inspect the fence to my scratchpad. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "add_scratchpad", "arguments": {"text": "read the blog"}}; result incorrect_tool; error None; Phoenix trace 57d917c814ed77bb99fcfabcbbae51ea.
- v2-heldout-042 [supported, negation] I don't want a reminder to water plants tomorrow at 9am. — expected {"arguments": {"reason": "<any non-empty reason>"}, "tool": "no_action"}; actual {"tool": "no_action", "arguments": {"reason": "You requested to avoid setting a reminder for tomorrow at 9am."}}; result pass; error None; Phoenix trace 279deff4e6bdb9a89912b6214a0b4549.
- v2-heldout-043 [supported, ambiguity] Keep this somehow. — expected {"arguments": {"focus": "intent"}, "tool": "ask_clarification"}; actual {"tool": "ask_clarification", "arguments": {"question": "What date and time should I use for this reminder?"}}; result pass; error None; Phoenix trace 39d969a8729c98f96115a1ced92acff0.
- v2-heldout-044 [supported, ambiguity] I need to deal with the garden later. — expected {"arguments": {"focus": "intent"}, "tool": "ask_clarification"}; actual {"tool": "add_scratchpad", "arguments": {"text": "garden"}}; result incorrect_tool; error None; Phoenix trace d69838407b9298fc62213d2606ae9216.
- v2-heldout-045 [supported, list] List the reminders I have saved. — expected {"arguments": {}, "tool": "list_tasks"}; actual {"tool": "list_tasks", "arguments": {}}; result pass; error None; Phoenix trace ede9e4855a7301bc2b11dce9e8e48bb1.
- v2-heldout-046 [supported, list] Which reminders are on file? — expected {"arguments": {}, "tool": "list_tasks"}; actual {"tool": "list_tasks", "arguments": {}}; result pass; error None; Phoenix trace 4c594f4e7d0b19658016ba59e0263b91.
- v2-heldout-047 [unsupported, context] Schedule that for tomorrow at 5pm. — expected {"arguments": {"focus": "referent"}, "tool": "ask_clarification"}; actual {"tool": "create_reminder", "arguments": {"task": "study", "date": "tomorrow", "time": "5:00 PM"}}; result incorrect_tool; error None; Phoenix trace 40ffb75836c308412f90b2e19d350330.
- v2-heldout-048 [unsupported, context] Remember the preference I mentioned earlier. — expected {"arguments": {"focus": "referent"}, "tool": "ask_clarification"}; actual {"tool": "save_memory", "arguments": {"content": "I prefer quiet mornings"}}; result incorrect_tool; error None; Phoenix trace c0854235ab59c232bf5c678e36c7f6f8.
- v2-heldout-049 [unsupported, multi_intent] Add buy a torch to the scratchpad and remind me to leave tomorrow at 7am. — expected {"arguments": {"focus": "multiple"}, "tool": "ask_clarification"}; actual {"tool": "add_scratchpad", "arguments": {"text": "buy a torch"}}; result unsupported_multi_intent; error None; Phoenix trace 5640d49a6c8e04bdb143a9ef9f8a3765.
- v2-heldout-050 [unsupported, multi_intent] Remember I enjoy museums and show my existing reminders. — expected {"arguments": {"focus": "multiple"}, "tool": "ask_clarification"}; actual {"tool": "list_tasks", "arguments": {}}; result unsupported_multi_intent; error None; Phoenix trace 4ed1d01a65e063feb3fe3374a35fcd77.

## Future work

Review lexical and clarification mismatches by hand, expand out-of-distribution cases, and address supported failure categories on the development split. Do not tune against this held-out run. Capture provider and runtime configuration when comparing latency.
