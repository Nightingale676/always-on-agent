# Pocket

Pocket is a local-first personal companion for capturing tasks, reminders and memories. The current prototype pairs an ESP32-S3, TFT display and rotary encoder with a Python agent running the Liquid LFM2.5 model through llama.cpp.

## Current status

- Add and complete scratchpad items on the device; changes sync over Bluetooth to SQLite.
- Route text requests to scratchpad, reminder and memory tools using a local model.
- Check due reminders with a console worker.
- Inspect traces and compare evaluation experiments in local Arize Phoenix.

Pocket is experimental. Bluetooth sync is unauthenticated, reminders require the worker to be running, and the permission checks can both miss unintended actions and block valid requests. Voice capture, phone integration and proactive discovery are planned.

## Getting started

From the repository root, install Python 3.12+ dependencies with [uv](https://docs.astral.sh/uv/):

```powershell
uv sync
```

Start a local llama.cpp server with the Liquid model:

```powershell
llama serve -hf LiquidAI/LFM2.5-1.2B-Instruct-GGUF:Q4_K_M --host 127.0.0.1 --port 8080
```

Depending on your installation, the executable may be named `llama-server`. With the server running, use another terminal in the repository root:

```powershell
.\.venv\Scripts\python.exe live_main.py "Add buy milk to my scratchpad"
```

To sync with a device running the [Field Notes firmware](sketches/field_notes_ble/field_notes_ble.ino), start the BLE bridge:

```powershell
.\.venv\Scripts\python.exe scratchpad_bridge.py connect
```

To check reminders, run `.\.venv\Scripts\python.exe worker.py --interval 30` in a separate terminal. Reminders currently appear in the console only.

## Tests and evaluation

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

The automated tests do not require a model server or device. For Phoenix setup, datasets and experiment commands, see the [evaluation guide](evaluations/README.md). The [Phase 1F analysis](evaluations/PHASE_1F_ANALYSIS.md) describes measured results and known limitations. Tracing and content-bearing trajectory capture are disabled by default.
