# Pocket implementation and architecture audit

## 1. Executive summary

Audited Windows checkout `main` at `2ee165e` on 17 December 2026. Git reported a clean tracked and untracked working tree at the start. The active prototype is a **Windows-hosted, single-request tool router with a real ESP32 scratchpad and a separate reminder worker**. The user physically verified a Liquid-created item appearing on the TFT, rotary navigation and completion, and Windows BLE reconnection. A separate Android BLE diagnostic also worked. Direct microphone capture, Android hosting, autonomous research and persistent observability are absent. Normal use still depends on the laptop.

Status labels below describe individual capabilities. Hardware verification refers to prior user evidence unless expressly stated. This audit ran desktop tests and did not compile, flash or physically exercise the board. The README describes the current prototype. The handoff is historical and includes proposed functionality and superseded joystick wiring.

## 2. Current architecture

~~~mermaid
flowchart LR
  CLI["Windows live_main.py"] --> AG["Prompt, Liquid, Pydantic, reminder check"]
  AG <-->|"localhost HTTP"| L["llama.cpp"]
  AG --> EX["Executor"]
  EX --> DB[("SQLite")]
  EX --> C["Console"]
  DB <--> BR["Windows Bleak bridge"]
  BR <-->|"BLE scratchpad updates and ACKs"| ESP["ESP32-S3 encoder and TFT"]
  ESP --> SER["USB serial demo capture message"]
  DB --> W["Reminder polling worker"]
  W --> DB
  W --> C
~~~

The USB capture message ends at diagnostics. The reminder worker does not call Liquid. The BLE bridge transfers scratchpad state, not audio or agent sessions.

## 3. Repository inventory

| Location | Responsibility and evidence |
|---|---|
| [live_main.py](../live_main.py#L9), [model_client.py](../pocket/model_client.py#L14) | One-shot model entry point and OpenAI-compatible localhost HTTP adapter. |
| [prompts.py](../pocket/prompts.py#L4), [tools.py](../pocket/tools.py#L78), [agent.py](../pocket/agent.py#L61) | Prompt descriptions, examples, discriminated tool union, constrained response schema and validation repair. |
| [executor.py](../pocket/executor.py#L70), [datetime_utils.py](../pocket/datetime_utils.py#L44) | Action dispatch, date and time normalization, console results. |
| [storage.py](../pocket/storage.py#L16) | SQLite schema and simple migrations, scratchpad, reminders, memories and deduplicated events. Default database beside source, overridable with `ALWAYS_ON_DB`. |
| [worker.py](../worker.py#L16), [notifier.py](../pocket/notifier.py#L4), [maintenance.py](../maintenance.py#L8) | Reminder poller, console notifier and manually invoked eviction of old completed reminders and memories. |
| [scratchpad_bridge.py](../scratchpad_bridge.py#L12), [active sketch](../sketches/field_notes_ble/field_notes_ble.ino#L398) | Windows BLE central and ESP32 peripheral. Scratchpad CLI also adds and lists items without the model. |
| Other sketches | `field_notes` is the earlier local sample UI. `pocket_demo` and `pocket_ble_demo` are bee/joystick prototypes. `pocket_ble_test` is the Android-tested diagnostic. `encoder_test` and `joystick_test` exercise inputs. `firmware/pocket_os_fixed` has sample reminders. `sketch_dec6a` ends inside `drawEyes` and is visibly incomplete. |
| Artwork and converters | Landscape PNG sources, generated RGB565 headers and `field_notes/convert_landscape.py`. Bee PNGs, expression overlays, preview, generated headers and `pocket_demo/convert_bee.py` belong to older sketches. |
| Desktop configuration and tests | `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore`. Python 3.12+, Bleak, Pydantic and tzdata. Arduino core and Adafruit GFX/ST7789 dependencies documented in README, no checked-in reproducible firmware build configuration or CI workflow. `main.py` is a fake-model harness, `hello.py` a starter script. |
| Documentation | [README](../README.md), [handoff](POCKET_CODEX_HANDOFF.md). Handoff describes intended Android, voice, discover and durable protocol work. Its example plans do not establish implementation. |

## 4. Feature status matrix

| Capability | Status | Evidence and boundary |
|---|---|---|
| ESP32-S3 TFT and hardware SPI | Implemented and verified | [setup](../sketches/field_notes_ble/field_notes_ble.ino#L398) initializes 240 × 280 ST7789, rotation 2, 20 MHz, custom GPIO. User photographs and TFT confirmation. N16R8 is the reported variant. Actual flash, PSRAM and partition configuration were not measured here. |
| Framebuffers and redraw | Implemented but unverified | [drawLandscape](../sketches/field_notes_ble/field_notes_ble.ino#L88) uses flash RGB565 art and a RAM scanline. Scratchpad uses a 212 × 20 RGB565 row canvas (8,480 bytes of pixels). Card/list updates are regional. Page transitions redraw the page. No full frame cache, measured active-build refresh latency or PSRAM allocation evidence. |
| Encoder | Implemented and verified | [readEncoder/readButton](../sketches/field_notes_ble/field_notes_ble.ino#L227). Quadrature polling, 35 ms button debounce. Short press opens Scratchpad or toggles completion. Long press at 800 ms goes Home or shows a capture notice. User verified navigation, scroll and completion. |
| Home and landscape | Implemented and verified | [drawHomeCard](../sketches/field_notes_ble/field_notes_ble.ino#L102) chooses the first unchecked synced item. User confirmed the fix and reported long text truncation. Static landscape, no timeline, weather or day-state selection. |
| Scratchpad | Implemented and verified | [drawList](../sketches/field_notes_ble/field_notes_ble.ino#L159), [bridge](../scratchpad_bridge.py#L38). Wrapped list, selection and completion backed by SQLite. Text creation occurs on host. Device edit, archive and deletion are absent. |
| Persistent device state | Not implemented | Entry arrays and selection in RAM. Reboot needs host resync. Host stores durable state. |
| Device Memory and Discover views | Not implemented | [drawPage](../sketches/field_notes_ble/field_notes_ble.ino#L193) has Home and Scratchpad. Host memory listing is separate. |
| Reminder delivery | Partially implemented | Console-only due reminder from worker, previously observed by user. Older reminder display sketch is mocked. No TFT or Android notification, acknowledgement or snooze. |
| Listening and processing | Mocked | Home long press prints serial capture JSON with `demo:true` and clears its notice after two seconds. No recording, submit on release, processing or backend status. |
| Error and disconnect display | Partially implemented | BLE pending, unconfirmed, reconnect and waiting states; explicit canvas allocation error. No unified microphone/model errors or durable offline edits. |
| Windows bidirectional BLE | Implemented and verified | User screenshots show connection, sync, reconnect and saved completion. User confirmed real Liquid item on TFT. |
| Android BLE diagnostic | Implemented and verified | Prior phone screenshots show `POCKET-TEST`, write of text visible on TFT and subscribed notify characteristic with `BUTTON`. The diagnostic sketch was subsequently removed. |
| Android production flow and laptop independence | Not implemented | No Android app, service, native runtime integration or active scratchpad interoperability test on Android. A previously reported manual Liquid run on A55 is a separate experiment. |
| USB host integration | Partially implemented | Serial at 115200 for diagnostics and demo JSON. No USB ingestion service, framing or acknowledgement in active path. |
| Local model routing | Implemented and verified | Desktop suite and live smoke test below. One selected action per request. |
| Clarification | Partially implemented | Tool prints question, and regex-based date/time grounding can substitute clarification. No retained conversation or resume. |
| Goal extraction, autonomous research and recommendation feedback | Not implemented | No goal records, search tool, goal wake policy, recommendation ranking or feedback store. A checkbox changes task completion only. |
| INMP441 capture, BLE audio, local ASR | Not implemented | No I2S driver, clip buffer, audio protocol or Whisper integration. |
| Persistent observability and training export | Not implemented | No tracing SDK, trace store, training dataset, export or tuning run. |

## 5. Anthropic architecture gap analysis

[Anthropic’s reference architecture](https://claude.com/resources/articles/building-always-on-agents) describes short runs triggered by durable events or timers, with state and outcomes carried across runs.

| Primitive | Status | Current behavior and gap |
|---|---|---|
| Durable event inbox | Partially implemented | [add_event/claim_pending_event](../pocket/storage.py#L285) persists/removes duplicates via a unique key and uses `BEGIN IMMEDIATE` for claims. Only reminders feed it. CLI and BLE bypass it. A crash leaves `processing` rows with no lease, reclaim, retries or session continuation. |
| Timers | Partially implemented | [get_due_reminders](../pocket/storage.py#L192) scans reminder records. [worker](../worker.py#L55) is manually started, defaults to 30-second polling, supports one-shot operation. No recurrence, durable next wake, agent follow-up or platform service. |
| Persistent memory | Partially implemented | [add_memory/get_memories](../pocket/storage.py#L151) persist plain records with importance, confidence and expiry metadata. [maintenance](../maintenance.py#L8) evicts. Prompt assembly has no retrieval, relevance, instructions or goal context. No consolidation, correction feedback, session history or task progress. |
| Permissions | Partially implemented | Pydantic schemas, bounded dispatch and reminder evidence checks constrain actions. No caller authentication on prototype BLE, tool policy by source, deferred authorization or scoped external credentials. |
| Durable outbox | Not implemented | Console calls and BLE snapshots go directly to their destinations. No outgoing delivery record, retry policy or user acknowledgement lifecycle. |

The worker deterministically enqueues due reminders under `reminder_due:<id>`, claims them, prints, marks the reminder complete and marks the event done in separate operations. A process interruption can strand a claim or leave delivery and completion inconsistent. An exception marks the event failed and is re-raised, exiting the loop. There is no autonomous model wake, context retrieval before inference, multi-step tool/observation loop, or notification judgment. The interactive `no_action` response is distinct from a background decision to withhold a recommendation.

## 6. Execution and communication

1. `live_main.py` reads text from argv. `LlamaCppClient.generate` posts to `/v1/chat/completions` at default `127.0.0.1:8080`. `LLAMA_SERVER_URL` and `LLAMA_MODEL` are configurable. The runtime uses JSON-schema response format, temperature 0.1, 256 output tokens and a 120-second request timeout.
2. [run_with_repair](../pocket/agent.py#L61) builds a fresh system/user message list, parses JSON, validates the tagged union and adds feedback on invalid output for up to three attempts. Transport errors occur outside the repair block. [Reminder grounding](../pocket/agent.py#L13) checks explicit today/tomorrow/ISO date and supported time spellings. It can reject valid alternate wording or match a time mentioned for a different purpose. The tool may still misread intent with valid JSON.
3. [execute_tool](../pocket/executor.py#L70) can create/list reminders, save/list memories, add a scratchpad item, ask a clarification or do nothing. `list_tasks` actually lists reminders. Dispatch goes straight to SQLite or console. A reply such as “10am” alone lacks the earlier request.
4. [run_bridge](../scratchpad_bridge.py#L47) scans for `Pocket-Scratchpad`, subscribes and sends the full SQLite snapshot. It checks changed content on its two-second receive timeout and reconnects/resends after a disconnect. Firmware re-advertises. Device staging commits on the final valid frame.
5. [GATT definitions](../sketches/field_notes_ble/field_notes_ble.ino#L31) use service `cc4e0001-8c19-4c70-a82a-f5201117a902`. Replace the first segment with `cc4e0002` for host-to-device write with response or `cc4e0003` for device-to-host notify with CCCD. No authenticated pairing in this firmware. Protocol frames are capped at 20 bytes. Host sends `B:<count>`, `I:<id>:<done>`, `T:<up to 18 text bytes>`, `E`, and `Z`. Device responds `K` or `N` to snapshot frames. Limits are 20 items, 120 printable ASCII characters each, and IDs 1–999999.
6. Encoder toggles send `S:<id>:<desired state>`. Host commits SQLite first then writes `A:<id>:<state>`. A timeout after five seconds requests `R` resync. A repeated desired-state write is idempotent in isolation. IDs identify items, not operations. No frame sequence/revision, durable deduplication ledger, guaranteed ordering across reconnections or offline write queue. A RAM snapshot can remain visible offline, but editing is gated and reboot loses it.

## 7. Test evidence

| Check | Result |
|---|---|
| `.\.venv\Scripts\python.exe -m unittest discover -v` | **21 passed in 0.466 s** outside the socket-restricted sandbox. The first sandbox run stalled at the asyncio snapshot ACK test. Tests cover bounded repair, reminder grounding, fake-model scratchpad writes, rejection of unsupported text, BLE framing and mocked ACK, SQLite safety, eviction and event deduplication. |
| `.\.venv\Scripts\python.exe -u eval_liquid.py` | **9/9 passed**, all first attempts, **2.3–3.3 s** per case against the running local endpoint. No tools executed. Covers memory save/list, reminder list/create, no action, two scratchpad phrasings and two missing-time cases. |
| Prior hardware | User verified rotary controls, BLE scratchpad, saved completion and reconnect on Windows, first unchecked Home item and display of “buy milk” from Liquid. Android evidence is for diagnostic GATT only. Historical compilation output belongs to older revisions. |
| Remaining verification | No fresh firmware build, phone lock/reboot tests, mic recordings, BLE goodput, active-firmware render timing, battery measurements or cross-device latency measurements. |

Documented and previously launched checkpoint is **LiquidAI/LFM2.5-1.2B-Instruct-GGUF Q4_K_M**, served by llama.cpp. This run used the existing localhost endpoint and did not independently attest its weight file hash or server flags. The nine inline cases in [eval_liquid.py](../eval_liquid.py#L8) are a smoke test, not a held-out dataset. Checks include some selected arguments. The script reports failures as text and does not set a failing exit status, so it is not yet a CI gate.

## 8. Missing integrations

**Observability.** Agent attempt outcomes, executor results, bridge sync messages and worker delivery are console output. The active device emits one demo capture event. Older bee demos expose serial render and memory counters. Eval prints elapsed time. None are linked by persisted run or span IDs. Model inputs and outputs, memory retrieval, tool observations, validation detail, retries, DB commits, delivery outcomes and feedback are not durably captured as trajectories. The events table is operational state, not a trace store. No OpenTelemetry, Phoenix, Langfuse or alternative tracing backend was found. Proposed path is manual OpenTelemetry spans and local Phoenix with a persistent SQLite directory, verified over restart. Log event/trace IDs, versions, durations and outcomes by default. Export reviewed, opt-in examples separately from production traces. [Phoenix storage architecture](https://github.com/Arize-ai/phoenix/blob/main/docs/phoenix/self-hosting/architecture.mdx)

**Android.** Build foreground BLE central first with permissions, device association, connection recovery, and an audio receiver. Local Whisper and a Liquid-compatible Android runtime must be integrated and measured together on the Galaxy A55, with schema-constrained inference or equivalent verification and persistent SQLite/Room state. Add app notifications, trace persistence and optional export independent of the laptop dashboard. Scheduled discovery can use deferrable work. Validate reminder timing separately against Android scheduling rules. Test screen-lock, disconnect, process death, reboot and battery restrictions with the actual phone. Companion-device presence or a connected-device foreground service is a candidate for BLE continuity. An external BLE mic still requires a viable running connection and receipt path. [Android BLE background guidance](https://developer.android.com/develop/connectivity/bluetooth/ble/background), [Android background tasks](https://developer.android.com/develop/background-work/background-tasks)

**Exa discovery.** No provider code, tool schema, tracked configuration, or discovery workflow found. Environment credentials were not read. Exa is the sole intended external discovery provider. Begin with fixtures and deterministic budget enforcement. Keep calls disabled unless free-only behavior is verified for the account, with no paid fallback. Future agent runs should obtain authorized goals, relevant memory and recent context, generate/refine queries within a budget, inspect source evidence and freshness, deduplicate URLs and opportunities, then persist a recommendation or record a no-notify result. Keep personal content out of outgoing queries by default. No Exa calls were made. [Exa pricing](https://exa.ai/pricing/)

**Agent training.** Current tests support a small baseline only. Missing are held-out splits, linked execution trajectories, tool observations, reviewed successes and failures, and privacy-safe dataset export. Use deterministic action/argument scoring, abstention and clarification metrics, and pipeline latency. Keep runtime telemetry separate from consented training trajectories. Before future SFT/LoRA, verify Liquid checkpoint, chat template, PEFT adapter and GGUF conversion compatibility. Re-evaluate the exported model. Distillation and reinforcement learning require useful teachers or verifiable rewards and broader baselines. No training was started. [Hugging Face Training Agents course](https://huggingface.co/learn/training-agents-course/unit0/introduction), [SFT on agent traces](https://huggingface.co/learn/training-agents-course/unit2/introduction)

## 9. Technical risks and dependencies

- **Pin assignment.** Active TFT uses CS 10, DC 9, RST 8, MOSI 11, SCLK 12, BL 7, with no MISO. Encoder uses CLK 5, DT 15, SW 4. GPIO 16/17/18 are unassigned in the sketch and candidates for I2S BCLK/WS/SD respectively. Verify physical header exposure and board schematic before wiring. Use 3.3 V, common ground and a defined microphone channel select matching the receiver configuration. Preserve USB and board-specific reserved pins. [ESP32-S3 I2S reference](https://documentation.espressif.com/esp32-s3_technical_reference_manual_en.pdf#page=1040), [INMP441 interface reference](https://www.schematik.io/parts/inmp441-i2s-microphone-module/with/esp32-s3)
- **Capture and buffering.** Capture actual I2S samples, handle the microphone’s 24-bit data in appropriate slots and convert to 16-bit mono for ASR. At 16 kHz the converted clip takes 32 KB/s, about 320 KB for ten seconds. Budget separate bounded DMA staging and clip storage, check PSRAM before using it and measure under concurrent TFT/BLE activity. Current button code has a hold threshold and release detection but no record/submit state machine. Avoid dropping the first spoken syllable by showing when capture actually starts.
- **Transport.** Current scratchpad protocol is built around per-frame acknowledgements and 20-byte frames. Raw mono PCM needs 256 kb/s of payload for real-time transfer. Start with capped clips sent after release over a separate, sequenced audio path. Measure negotiated MTU, goodput, missing chunks and perceived delay on A55. Consider compression or local Wi-Fi only if measurements justify it. End-to-end voice remains unverified. Intended capture stays on Pocket’s INMP441.
- **State correctness.** Address stranded inbox claims, atomic state transitions, durable delivery IDs and replay before expanding unattended actions. BLE edit acknowledgement is separate from UI display confirmation. Queue overflow, disconnect races and misordered retries need fault tests. Current ASCII and item limits affect voice transcripts and real use. Scratchpad capacity checks and insertion are separate operations.
- **Deployment and safety of data.** Host, model and bridge are separate manually managed processes. No foreground/background Android verification or single restart policy. Current unauthenticated BLE is appropriate only for the documented test data workflow. Secure sync before using private content. Keep Home, Scratchpad, Memory and Discover as intended views. Capture and errors can fit transient status surfaces.

## 10. Recommended chronological implementation order

| Order | Milestone | Evidence needed to advance |
|---|---|---|
| 1 | Freeze a baseline with labeled action/argument/abstention evals and persistent local OpenTelemetry/Phoenix. | Repeatable report and redacted trace survives restart. |
| 2 | Establish Android feasibility early on the A55. Use foreground BLE with existing scratchpad and smoke-test local Whisper and Liquid. | Working Android-to-active-firmware sync and measured runtime memory, latency and battery behavior. |
| 3 | Implement ESP32 INMP441 encoder-held capture, audio transport and Android speech-to-action. | Real press, speak, release and verified TFT update, using the phone and no laptop. |
| 4 | Harden persistence and lifecycle. Recover inbox claims, persist outgoing delivery, secure BLE, test offline/reconnect and locked-phone handling. | Interrupted operations recover without duplicate user-visible effects. |
| 5 | Surface due reminders and managed memory, and record user-controlled goals and feedback. | Acknowledged reminders and retrievable, inspectable context. |
| 6 | Add bounded autonomous discovery, first against fixtures and then verified free-only Exa. | Scheduled run searches from goals, deduplicates, and can return no recommendation. |
| 7 | Export reviewed trajectories, run held-out comparisons and only then decide on tuning. | Reproducible eval report with baseline, failures and trace evidence. |

The highest-value product proof is a physical voice capture that creates the correct item on Pocket with the laptop absent. The biggest architectural prerequisite for unattended research is durable recovery and delivery on the phone.

