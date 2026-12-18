# Pocket — a local-first personal companion

## Phase 1 work in progress

### Local training trajectories

Trajectory recording is off by default. Set `$env:POCKET_CAPTURE_TRAJECTORIES='1'` before starting `live_main.py` to write content-bearing JSONL to `.pocket-trajectories/trajectories.jsonl`. Set `POCKET_TRAJECTORY_DIR` to choose a local directory and keep it outside version control. Raw records include model-visible messages and can contain personal data. Common credential patterns are redacted, but automatic redaction cannot recognize every secret. Review files before sharing and do not put credentials into prompts.

For explicitly synthetic development runs, `POCKET_SYNTHETIC_PHOENIX_CONTENT=1` additionally sends captured event content to Phoenix when tracing and trajectory capture are both enabled. Leave this unset for private requests. The trajectory's `trace_id` is null when tracing is disabled.

Create a separate review JSONL file containing entries such as `{"run_id":"...","correct":true}`. A corrected response can be supplied as `corrected_response`. Then run `.\.venv\Scripts\python.exe trajectories.py .pocket-trajectories/trajectories.jsonl reviews.jsonl approved/train.jsonl`. Only explicitly approved examples are exported. Failed runs require a corrected response. Review every example and output location before use. The output uses TRL's conversational prompt-completion format with the original JSON response and schema retained as metadata; compatibility with a particular model's chat template is not yet validated.

Install dependencies with `uv sync`. Start the local Phoenix server with `.\.venv\Scripts\phoenix.exe serve`, then open `http://127.0.0.1:6006` and select the **Pocket** project. Set `$env:POCKET_TRACING='1'` in each PowerShell process before launching Pocket to enable telemetry. Phoenix uses its configured working directory for local persistence. The default tracing endpoint is `http://127.0.0.1:6006/v1/traces`, configurable via `POCKET_OTLP_ENDPOINT`. Tracing is disabled by default and records metadata rather than request content. Token counts are recorded only when the model server reports them.

With the local Liquid server running, run `.\.venv\Scripts\python.exe evaluations/run.py --split development --output evaluations/reports/development` or use `--split heldout` for the frozen evaluation. Each case uses a fresh temporary database. Results are written as JSON and Markdown. The [evaluation guide](evaluations/README.md) and [metric definitions](evaluations/METRICS.md) explain scoring limitations, supported slices and denominators.

Native local Phoenix datasets and experiment commands are in the [evaluation guide](evaluations/README.md). For future learning, keep reviewed real-use trajectories separate from evaluation cases; failures require explicit correction and approval, and successful execution alone does not establish correctness. Reviewed exports can later support SFT or preference experiments. No training is performed by the capture or export tools.

Tool execution applies a conservative permission check to proposed writes. The caller supplies an explicit source and user request; missing or untrusted sources, negation, unclear references and unsupported multi-action requests can cause a request for clarification. The check uses simple text rules and can reject legitimate wording; it is not a general guarantee against prompt injection. Reading tasks or memories also requires a trusted source. Policy decisions are recorded as privacy-safe trace metadata.

The reviewed policy is experimental and should not be relied on for unattended operation: the held-out evaluation still produced an unintended reminder and blocked legitimate requests. See [Phase 1F analysis](evaluations/PHASE_1F_ANALYSIS.md) for the measured trade-off and the limits of the evaluation.

The planned portable architecture uses the ESP32 for display, encoder and INMP441 capture and the Samsung A55 for BLE, Whisper and Liquid. Candidate microphone GPIO 16, 17 and 18 require physical verification. Later work covers durable inbox, timers, memory, permissions and outbox; goals and contextual memory; free-only Exa discovery; feedback; and Hugging Face trajectory training. The laptop is for development and evaluation.

Pocket is an in-progress personal agent with a small physical interface. The prototype connects an ESP32-S3, a 240 × 280 TFT and a rotary encoder to a Python agent on a laptop. The goal is to capture thoughts and tasks, manage reminders and memories, and eventually surface relevant information proactively.

## What works today

- The Field Notes firmware shows a Home screen and a scrollable scratchpad. Turn the encoder to navigate and press to interact; checked items sync back to the laptop.
- A Python BLE bridge synchronizes scratchpad items with SQLite. Home displays the first unchecked item; long Home text can still be truncated.
- A local Liquid model served by llama.cpp can route requests to tools for scratchpad items, reminders and memories. Responses are schema-validated, and reminder times are checked against the request before execution.
- A separate worker checks due reminders and prints them to its console while it is running. It does not yet send phone or device notifications.

This is a prototype: BLE is **unauthenticated**, so use only non-private test data. The device currently depends on the laptop bridge for sync; the language model runs on the laptop, not the ESP32. Phone integration, voice, secure sync and proactive discovery are future work. The older [design handoff](docs/POCKET_CODEX_HANDOFF.md) describes earlier milestones and ideas; its status and control details are historical, not a current feature list.

## Get started on Windows

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), a Bluetooth-capable computer, and a local llama.cpp server with `LiquidAI/LFM2.5-1.2B-Instruct-GGUF` (Q4_K_M). Install dependencies in PowerShell:

```powershell
cd C:\Users\Pooja\Downloads\always-on
uv sync
```

The `tzdata` dependency supplies time-zone data on Windows. The current agent time zone is Asia/Kolkata. The SQLite database defaults to `always_on.db` in this directory; set `ALWAYS_ON_DB` to use a different file. Keep your database private and back it up separately.

### Run the model and Pocket

1. In a PowerShell window, start the model server and leave it running:

   ```powershell
   llama serve -hf LiquidAI/LFM2.5-1.2B-Instruct-GGUF:Q4_K_M --host 127.0.0.1 --port 8080
   ```

   The client defaults to `http://127.0.0.1:8080`; `LLAMA_SERVER_URL` and `LLAMA_MODEL` can override its settings. Your llama.cpp installation may expose the server as `llama-server` instead of `llama serve`.

2. Power the ESP32 with the Field Notes BLE sketch already uploaded. In another PowerShell window, run the bridge:

   ```powershell
   cd C:\Users\Pooja\Downloads\always-on
   .\.venv\Scripts\python.exe scratchpad_bridge.py connect
   ```

3. In a third window, add an item through the model:

   ```powershell
   cd C:\Users\Pooja\Downloads\always-on
   .\.venv\Scripts\python.exe live_main.py "Add buy milk to my scratchpad"
   ```

   The bridge should synchronize the new item to Pocket. It reconnects if the connection drops. To inspect or add items without the model:

   ```powershell
   .\.venv\Scripts\python.exe scratchpad_bridge.py list
   .\.venv\Scripts\python.exe scratchpad_bridge.py add "Read the blog"
   ```

Current sync limits are 20 items and 1–120 printable ASCII characters per item. Model requests are one-shot: if asked for clarification, repeat the complete request with the missing detail. Structured validation and date checks reduce some errors but do not guarantee the model's interpretation is correct.

### Reminders

Run the worker in its own window to print due reminders:

```powershell
.\.venv\Scripts\python.exe worker.py --interval 30
```

It must remain running to check reminders; it currently uses a console notifier, not a background phone or Windows notification service.

## Firmware

The active prototype is [sketches/field_notes_ble/field_notes_ble.ino](sketches/field_notes_ble/field_notes_ble.ino). Open it in Arduino IDE, select the ESP32-S3 board and its port, and install the ESP32 board package, Adafruit GFX, and Adafruit ST7735 and ST7789 libraries. The sketch uses the ESP32 BLE library supplied with the board package. The pin constants at the top of the sketch document the current display and encoder wiring; verify them against your board before uploading. Other sketches are earlier prototypes and diagnostics.

Upload is needed when firmware changes, not when only the laptop's Python code changes. Device-side changes still need a physical test for the display, controls and Bluetooth.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

The tests use temporary storage where appropriate and do not require hardware or a model server. With the Liquid server running, `python eval_liquid.py` runs a small set of model-routing examples without executing their tool calls. This is a smoke test, not a measure of production reliability.

## Project map

- `agent.py`, `tools.py`, `prompts.py` and `model_client.py`: model requests, tool schemas and validation.
- `executor.py`, `storage.py`, `worker.py`: actions, SQLite persistence and reminder processing.
- `scratchpad_bridge.py`: laptop-to-device BLE sync and scratchpad CLI.
- `sketches/field_notes_ble/`: active display, encoder and BLE prototype.
- `sketches/`: previous interface experiments and hardware diagnostics.
