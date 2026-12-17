# Pocket — a local-first personal companion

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
