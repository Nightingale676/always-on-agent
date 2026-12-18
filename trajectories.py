"""Explicitly enabled local trajectory capture and reviewed SFT export."""
import argparse
import hashlib
import json
import os
import re
import time
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path

_current = ContextVar("trajectory", default=None)
_evaluation_split = ContextVar("pocket_evaluation_split", default=None)


@contextmanager
def evaluation_context(split):
    token = _evaluation_split.set(split)
    try:
        yield
    finally:
        _evaluation_split.reset(token)
SECRET = re.compile(r"(?i)(api[_ -]?key|authorization|password|token|secret)(\s*[:=]\s*)([^\s,}\"']+)")
BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*")
KEY = re.compile(r"\b(?:sk|hf|exa)[-_][A-Za-z0-9_-]{12,}\b")


def sanitize(value):
    if isinstance(value, str):
        return KEY.sub("[REDACTED]", BEARER.sub("Bearer [REDACTED]", SECRET.sub(r"\1\2[REDACTED]", value)))
    if isinstance(value, dict):
        return {k: ("[REDACTED]" if str(k).lower() in {"api_key", "authorization", "password", "secret", "token", "audio"} else sanitize(v))
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize(v) for v in value]
    return value


def now():
    return datetime.now(timezone.utc).isoformat()


def event(kind, **data):
    record = _current.get()
    if record is not None:
        entry = sanitize({"type": kind, "timestamp": now(), **data})
        record["events"].append(entry)
        if kind in {"tool_error", "tool_rejected"}:
            record["outcome"] = "failed"
        if os.getenv("POCKET_SYNTHETIC_PHOENIX_CONTENT") == "1":
            from pocket.telemetry import attributes
            attributes(**{"pocket.synthetic." + kind: json.dumps(entry, ensure_ascii=False)})


@contextmanager
def capture(run_id, model, quantization, schema):
    if os.getenv("POCKET_CAPTURE_TRAJECTORIES") != "1" or _evaluation_split.get() is not None:
        yield
        return
    from opentelemetry import trace
    context = trace.get_current_span().get_span_context()
    schema_json = json.dumps(schema, sort_keys=True, separators=(",", ":"))
    record = {"format": "pocket.trajectory.v1", "run_id": run_id,
              "trace_id": f"{context.trace_id:032x}" if context.is_valid else None,
              "model": model, "quantization": quantization,
              "tool_schema": schema, "tool_schema_sha256": hashlib.sha256(schema_json.encode()).hexdigest(),
              "started_at": now(), "events": [], "review": None}
    token = _current.set(record)
    started = time.monotonic()
    try:
        yield
    except Exception as error:
        event("run_error", error_type=type(error).__name__, message=str(error))
        record["outcome"] = "failed"
        raise
    else:
        record.setdefault("outcome", "completed")
    finally:
        record["ended_at"] = now()
        record["duration_ms"] = round((time.monotonic() - started) * 1000, 2)
        _current.reset(token)
        directory = Path(os.getenv("POCKET_TRAJECTORY_DIR", ".pocket-trajectories"))
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / "trajectories.jsonl").open("a", encoding="utf-8") as output:
            output.write(json.dumps(sanitize(record), ensure_ascii=False) + "\n")


def export_reviewed(source, reviews, destination):
    # Existing captures may predate evaluation labels. Block exact frozen
    # held-out prompts as well as explicitly labeled held-out records.
    from evaluations.dataset_v2_source import HELDOUT
    heldout_inputs = {row[4].strip().casefold() for row in HELDOUT}
    review_by_id = {r["run_id"]: r for r in reviews}
    rows = []
    for trajectory in source:
        if trajectory.get("evaluation_split") == "heldout":
            continue
        review = review_by_id.get(trajectory["run_id"])
        if not review or review.get("correct") is not True:
            continue
        if trajectory.get("outcome") != "completed" and not review.get("corrected_response"):
            continue
        attempts = [e for e in trajectory["events"] if e["type"] == "model_attempt" and "response" in e]
        if not attempts:
            continue
        if any(message.get("role") == "user" and isinstance(message.get("content"), str)
               and message["content"].strip().casefold() in heldout_inputs
               for attempt in attempts for message in attempt.get("messages", [])):
            continue
        attempt = attempts[-1]
        target = review.get("corrected_response", attempt["response"])
        if not isinstance(target, str):
            target = json.dumps(target, ensure_ascii=False)
        from pocket.tools import validate_tool_call
        try:
            validate_tool_call(json.loads(target))
        except (ValueError, TypeError):
            continue
        # A reviewer must explicitly approve the target; execution success is not a label.
        rows.append({"prompt": attempt["messages"], "completion": [{"role": "assistant", "content": target}],
                     "pocket_tool_schema": trajectory["tool_schema"], "run_id": trajectory["run_id"]})
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as output:
        for row in rows:
            output.write(json.dumps(sanitize(row), ensure_ascii=False) + "\n")
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("reviews", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.destination.resolve() in {args.source.resolve(), args.reviews.resolve()}:
        parser.error("Destination must differ from raw trajectories and reviews")
    def read(path):
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    print(f"Exported {export_reviewed(read(args.source), read(args.reviews), args.destination)} reviewed examples")


if __name__ == "__main__":
    main()
