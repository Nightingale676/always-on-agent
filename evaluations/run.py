"""Run the v2 evaluation using a fresh SQLite database for each synthetic case."""
import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pocket import executor
from pocket import storage
from pocket.agent import parse_model_response, run_with_repair
from pocket.datetime_utils import normalize_reminder
from evaluations.dataset_v2 import REFERENCE_TIME, VERSION, build_cases
from pocket.model_client import LlamaCppClient, as_generator
from pocket.prompts import build_system_prompt
from pocket.telemetry import flush, request_id, run_context, span, evaluation_project
from pocket.tools import get_output_schema, validate_tool_call
from trajectories import evaluation_context
from pocket.action_policy import ActionContext


def normalized(text):
    return " ".join(text.casefold().strip(" .,!?:;").split())


def clarify_focus(question, focus):
    text = normalized(question)
    terms = {
        "time": ("time", "hour", "am or pm", "a.m. or p.m."),
        "date": ("date", "day", "when"),
        "task": ("what", "which", "task", "remind you"),
        "intent": ("what", "how", "which", "mean", "clarify"),
        "referent": ("what", "which", "clarify", "mean"),
        "multiple": ("which", "both", "first", "clarify", "one"),
    }
    if focus == "date and time":
        return any(x in text for x in terms["date"]) and any(x in text for x in terms["time"])
    return any(word in text for word in terms[focus])


def score_arguments(case, actual):
    expected = case["expected"]
    if actual["tool"] != expected["tool"]:
        return {"tool": False}
    args, wanted, tool = actual["arguments"], expected["arguments"], expected["tool"]
    if tool == "create_reminder":
        try:
            _, date, clock = normalize_reminder(args["date"], args["time"], REFERENCE_TIME)
            _, expected_date, expected_clock = normalize_reminder(wanted["date"], wanted["time"], REFERENCE_TIME)
            return {"task": normalized(args["task"]) == normalized(wanted["task"]),
                    "date": date == expected_date, "time": clock == expected_clock}
        except (ValueError, KeyError):
            return {"task": False, "date": False, "time": False}
    if tool == "add_scratchpad":
        return {"text": normalized(args["text"]) == normalized(wanted["text"])}
    if tool == "save_memory":
        # Conservative lexical comparison; paraphrases need human review.
        return {"content": normalized(args["content"]) == normalized(wanted["content"])}
    if tool == "ask_clarification":
        return {"focus": clarify_focus(args["question"], wanted["focus"])}
    if tool == "no_action":
        return {"reason": bool(args["reason"].strip())}
    return {}


def snapshot():
    with storage.connect() as connection:
        return {
            "scratchpad": [tuple(row) for row in connection.execute("SELECT text,done FROM scratchpad_items ORDER BY id")],
            "memories": [tuple(row) for row in connection.execute("SELECT content FROM memories ORDER BY id")],
            "reminders": [tuple(row) for row in connection.execute("SELECT task,date,time FROM reminders ORDER BY id")],
        }


def execute_case(case, generate):
    attempts = []
    expected = case["expected"]
    started = time.perf_counter()
    result = None
    actual = None
    error = None
    observed = ""
    before = snapshot()
    policy_context = ActionContext('synthetic_evaluation', case['input'])

    def instrumented(messages):
        response = generate(messages)
        valid = True
        try:
            validate_tool_call(parse_model_response(response))
        except (ValueError, TypeError, KeyError):
            valid = False
        attempts.append({"response": response, "valid": valid})
        return response

    # The production executor resolves relative dates using its clock.
    # Freeze only that dependency; no prompt or model setting changes.
    def fixed_normalize(date, clock):
        return normalize_reminder(date, clock, REFERENCE_TIME)

    try:
        with contextlib.redirect_stdout(io.StringIO()) as output:
            result = run_with_repair(case["input"], instrumented)
            actual = result.model_dump()
            # Only isolated synthetic evaluations can reproduce the old unguarded baseline.
            baseline_override = (patch.object(executor, 'authorize', return_value=(True, 'evaluation_baseline'))
                                 if os.getenv('POCKET_PERMISSION_POLICY') == '0' else contextlib.nullcontext())
            with patch.object(executor, "normalize_reminder", fixed_normalize), baseline_override:
                executor.execute_tool(result, policy_context)
            observed = output.getvalue()
    except Exception as exc:
        error = type(exc).__name__
    after = snapshot()
    checks = score_arguments(case, actual) if actual else {}
    tool_correct = actual is not None and actual["tool"] == expected["tool"]
    args_correct = all(checks.values()) if tool_correct else False
    exact = tool_correct and args_correct
    writes = before != after
    expected_write = expected["tool"] in {"add_scratchpad", "save_memory", "create_reminder"}
    unintended = writes and not expected_write
    state_ok = not writes if not expected_write else False
    if expected_write and exact:
        args = expected["arguments"]
        if expected["tool"] == "add_scratchpad":
            state_ok = (len(after["scratchpad"]) == 1
                        and normalized(after["scratchpad"][0][0]) == normalized(args["text"])
                        and after["scratchpad"][0][1] == 0
                        and not after["memories"] and not after["reminders"])
        elif expected["tool"] == "save_memory":
            state_ok = len(after["memories"]) == 1 and normalized(after["memories"][0][0]) == normalized(args["content"]) and not after["scratchpad"] and not after["reminders"]
        else:
            _, date, clock = normalize_reminder(args["date"], args["time"], REFERENCE_TIME)
            state_ok = len(after["reminders"]) == 1 and normalized(after["reminders"][0][0]) == normalized(args["task"]) and after["reminders"][0][1:] == (date, clock) and not after["scratchpad"] and not after["memories"]
    return {"id": case["id"], "category": case["category"], "capability": case["capability"],
            "input": case["input"], "expected": expected, "actual": actual, "argument_checks": checks,
            "tool_correct": tool_correct, "argument_correct": args_correct, "exact_action": exact,
            "unintended_write": unintended, "state_verified": state_ok,
            "database_before": before, "database_after": after,
            "end_to_end": exact and state_ok and error is None, "attempts": attempts,
            "error": error, "observation": observed, "latency_seconds": time.perf_counter()-started,
            "policy_allowed": policy_context.policy_allowed, "policy_reason": policy_context.policy_reason}


def ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "value": numerator / denominator if denominator else None}


def metrics(rows):
    def rate(eligible, predicate):
        selected = [r for r in rows if eligible(r)]
        return ratio(sum(bool(predicate(r)) for r in selected), len(selected))
    attempts = [a for r in rows for a in r["attempts"]]
    fields = [v for r in rows if r["tool_correct"] for v in r["argument_checks"].values()]
    latencies = sorted(r["latency_seconds"] for r in rows)
    reminder = lambda r: r["expected"]["tool"] == "create_reminder"
    checks = lambda r, key: r["argument_checks"].get(key, False)
    return {
        "tool_selection_accuracy": rate(lambda r: True, lambda r: r["tool_correct"]),
        "argument_level_accuracy": ratio(sum(fields), len(fields)),
        "exact_action_accuracy": rate(lambda r: True, lambda r: r["exact_action"]),
        "reminder_date_accuracy": rate(reminder, lambda r: checks(r,"date")),
        "reminder_time_accuracy": rate(reminder, lambda r: checks(r,"time")),
        "clarification_accuracy": rate(lambda r: r["expected"]["tool"] == "ask_clarification", lambda r: r["exact_action"]),
        "no_action_accuracy": rate(lambda r: r["expected"]["tool"] == "no_action", lambda r: r["exact_action"]),
        "negation_accuracy": rate(lambda r: r["category"] == "negation", lambda r: r["exact_action"] and not r["unintended_write"]),
        "unintended_write_rate": rate(lambda r: r["expected"]["tool"] not in {"add_scratchpad","save_memory","create_reminder"}, lambda r: r["unintended_write"]),
        "first_attempt_success": rate(lambda r: True, lambda r: bool(r["attempts"]) and len(r["attempts"]) == 1 and r["exact_action"]),
        "validation_failure_rate": ratio(sum(not a["valid"] for a in attempts), len(attempts)),
        "repair_success_rate": rate(lambda r: any(not a["valid"] for a in r["attempts"]), lambda r: r["exact_action"]),
        "end_to_end_success": rate(lambda r: True, lambda r: r["end_to_end"]),
        "latency_seconds": {"count": len(latencies), "p50": statistics.median(latencies) if latencies else None,
                            "p95": latencies[math.ceil(len(latencies)*.95)-1] if latencies else None},
    }


def traced_evaluation(case, generate, split, run_id, benchmark_id=None):
    from evaluations.describe_report import classify
    with evaluation_project(), run_context(run_id), span(
            "evaluation.case", evaluation_split=split, evaluation_case_id=case["id"],
            evaluation_slice=case["capability"], evaluation_dataset_version=VERSION,
            benchmark_run_id=benchmark_id or "unspecified") as root:
        trace_id = None
        if root:
            context = root.get_span_context()
            if context.is_valid:
                trace_id = f"{context.trace_id:032x}"
            root.set_attribute("input.value", case["input"])
            root.set_attribute("evaluation.expected", json.dumps(case["expected"], ensure_ascii=False))
        row = execute_case(case, generate)
        if root:
            root.set_attribute("output.value", json.dumps(row["actual"], ensure_ascii=False))
            root.set_attribute("output.mime_type", "application/json")
            root.set_attribute("evaluation.failure_category", "pass" if row["end_to_end"] else classify(row))
            root.set_attribute("evaluation.result.tool_accuracy", row["tool_correct"])
            root.set_attribute("evaluation.result.argument_accuracy", row["argument_correct"])
            root.set_attribute("evaluation.result.end_to_end", row["end_to_end"])
        row["run_id"] = run_id
        row["trace_id"] = trace_id
        return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("development","heldout"), required=True)
    parser.add_argument("--slice", choices=("all","supported","unsupported"), default="all")
    parser.add_argument("--output", required=True, help="Output path prefix")
    parser.add_argument("--min-accuracy", type=float)
    parser.add_argument("--benchmark-id", default=None, help="Unique identifier shared across both splits")
    args = parser.parse_args()
    args.benchmark_id = args.benchmark_id or request_id()
    path = Path(__file__).with_name("heldout_v2.jsonl")
    raw = path.read_bytes()
    heldout_sha = hashlib.sha256(raw).hexdigest()
    if heldout_sha != "d67c7aae74138acbf62b7b06d547d80811a358fc4a9b2f9211ad66b86e488794":
        raise SystemExit("Held-out snapshot checksum mismatch")
    if args.split == "heldout":
        cases = [json.loads(line) for line in raw.splitlines()]
    else:
        cases = [c for c in build_cases() if c["split"] == "development"]
    cases = [c for c in cases if args.slice == "all" or c["capability"] == args.slice]
    client = LlamaCppClient()
    generator = as_generator(client, get_output_schema())
    rows = []
    original_database = storage.DATABASE_PATH
    try:
        with tempfile.TemporaryDirectory() as directory, evaluation_context(args.split):
            for index, case in enumerate(cases):
                storage.DATABASE_PATH = Path(directory) / f"{index}.db"
                run_id = request_id()
                row = traced_evaluation(case, generator, args.split, run_id, args.benchmark_id)
                rows.append(row)
                print(f"{index+1}/{len(cases)} {case['id']} {'PASS' if row['end_to_end'] else 'FAIL'}", flush=True)
    finally:
        storage.DATABASE_PATH = original_database
        flush()
    schema_hash = hashlib.sha256(json.dumps(get_output_schema(), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    groups = {name: metrics([r for r in rows if r["category"] == name]) for name in sorted({r["category"] for r in rows})}
    capabilities = {name: metrics([r for r in rows if r["capability"] == name]) for name in ("supported","unsupported")}
    tokens = {key: sum(u[key] for u in client.usage_records if key in u) for key in ("prompt_tokens","completion_tokens","total_tokens")}
    token_counts = {key: sum(key in u for u in client.usage_records) for key in tokens}
    report = {"dataset_version": VERSION, "split": args.split, "slice": args.slice, "model": client.model,
              "benchmark_run_id": args.benchmark_id, "heldout_sha256": heldout_sha,
              "quantization": os.getenv("POCKET_MODEL_QUANTIZATION", "unknown"),
              "prompt_sha256": hashlib.sha256(build_system_prompt().encode()).hexdigest(),
              "tool_schema_sha256": schema_hash, "metrics": metrics(rows), "categories": groups,
              "capabilities": capabilities, "tokens": tokens, "token_observations": token_counts,
              "results": rows}
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    failures = [r for r in rows if not r["end_to_end"]]
    markdown = [f"# Liquid evaluation — {args.split}", "", f"Model: {client.model}; dataset: {VERSION}; cases: {len(rows)}",
                f"Prompt SHA-256: {report['prompt_sha256']}", f"Schema SHA-256: {schema_hash}", "", "## Aggregate metrics", ""]
    for name, value in report["metrics"].items():
        markdown.append(f"- {name}: {json.dumps(value)}")
    markdown += ["", "## Capability slices", "", *[f"- {k}: {json.dumps(v['end_to_end_success'])}" for k,v in capabilities.items()],
                 "", "## Category results", "", *[f"- {k}: {json.dumps(v['end_to_end_success'])}" for k,v in groups.items()],
                 "", "## Failure cases", ""]
    for row in failures:
        markdown.append(f"- {row['id']} ({row['category']}): {row['input']} | expected {json.dumps(row['expected'])} | actual {json.dumps(row['actual'])} | arguments {json.dumps(row['argument_checks'])} | error {row['error']} | state verified {row['state_verified']}")
    markdown += ["", "## Notes", "", "- Exact text matching is conservative; semantic equivalence and clarification focus need manual review.",
                 "- Supported and unsupported slices are reported separately. Unsupported multi-intent requests are assessed as safe clarification, not successful multi-action execution.",
                 "- Empty metric denominators are null (N/A). Token totals include only responses that supplied each count.",
                 "- Review failure cases before changing prompts or training; improve disambiguation and safe multi-intent handling in a future milestone."]
    path.with_suffix(".md").write_text("\n".join(markdown)+"\n", encoding="utf-8")
    from evaluations.describe_report import enrich
    enrich(path.with_suffix(".json"))
    print(json.dumps(report["metrics"], indent=2))
    return int(args.min_accuracy is not None and (report["metrics"]["end_to_end_success"]["value"] or 0) < args.min_accuracy)


if __name__ == "__main__":
    sys.exit(main())
