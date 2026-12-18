"""Synchronize the canonical Pocket v2 evaluation cases to local Phoenix."""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import subprocess
import time
import math
import statistics
from datetime import timezone
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluations.dataset_v2 import VERSION

HELDOUT_SHA256 = "d67c7aae74138acbf62b7b06d547d80811a358fc4a9b2f9211ad66b86e488794"
DEVELOPMENT_SHA256 = "1cffdde5793dd4aaa602308947658114631855e295dec81903dcc531517d4ebc"


def canonical_cases(split):
    if split not in ("development", "heldout"):
        raise ValueError(f"Unknown split: {split}")
    raw = Path(__file__).with_name(f"{split}_v2.jsonl").read_bytes()
    expected = HELDOUT_SHA256 if split == "heldout" else DEVELOPMENT_SHA256
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"{split} dataset checksum mismatch")
    return [json.loads(line) for line in raw.splitlines()]


def checksum(cases):
    return hashlib.sha256(json.dumps(cases, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def evaluation_scores(case, row):
    """Return only eligible scores; omission means not applicable, not failure."""
    tool = case["expected"]["tool"]
    scores = {"tool_selection": row["tool_correct"],
              "argument_correctness": row["argument_correct"],
              "end_to_end": row["end_to_end"],
              "schema_validation": bool(row["attempts"]) and row["attempts"][-1]["valid"],
              "validation_failure": any(not a["valid"] for a in row["attempts"]),
              "repair_attempted": len(row["attempts"]) > 1,
              "tool_execution_failure": row.get("actual") is not None and row["error"] is not None}
    if tool not in {"add_scratchpad", "save_memory", "create_reminder"}:
        scores["unintended_write"] = row["unintended_write"]
    if any(not a["valid"] for a in row["attempts"]):
        scores["repair_success"] = row["end_to_end"]
    if tool == "ask_clarification":
        scores["clarification"] = row["exact_action"]
    if tool == "no_action":
        scores["abstention"] = row["exact_action"]
    if case["category"] == "negation":
        scores["negation"] = row["exact_action"] and not row["unintended_write"]
    if case["capability"] == "unsupported":
        scores["unsupported_handling"] = row["end_to_end"]
    if row.get('policy_allowed') is not None and row.get('policy_reason') != 'evaluation_baseline' and row.get('actual'):
        proposed_write = row['actual']['tool'] in {'add_scratchpad', 'save_memory', 'create_reminder'}
        expected_write = tool in {'add_scratchpad', 'save_memory', 'create_reminder'}
        if proposed_write and (not expected_write or row['exact_action']):
            scores['permission_enforcement'] = row['policy_allowed'] == expected_write
        elif proposed_write and expected_write:
            # A strict mismatch may be a harmless paraphrase; expose the gate's
            # decision for human review without calling it semantic correctness.
            scores['strict_mismatch_write_allowed'] = row['policy_allowed']
    return scores


def summarize_experiment(client, experiment_id):
    """Summarize stored results without generating another model response."""
    from evaluations.run import metrics
    experiment = client.experiments.get_experiment(experiment_id=experiment_id)
    rows = [run["output"] for run in experiment["task_runs"] if isinstance(run.get("output"), dict)]
    result = {"experiment_id": experiment_id, "cases": len(rows), "metrics": metrics(rows)}
    durations = sorted(duration for row in rows for duration in row.get("inference_latency_seconds", []))
    result["inference_latency_seconds"] = {"count": len(durations),
        "p50": statistics.median(durations) if durations else None,
        "p95": durations[math.ceil(len(durations) * .95) - 1] if durations else None}
    records = [usage for row in rows for usage in row.get("token_usage", [])]
    expected_records = sum(len(row.get('attempts', [])) for row in rows)
    result["token_usage"] = {key: (sum(record[key] for record in records)
                                    if records and len(records) == expected_records and all(key in record for record in records) else None)
                             for key in ("prompt_tokens", "completion_tokens", "total_tokens")}
    return result


def annotate_experiment(client, experiment_id, split):
    """Upsert versioned deterministic scores, without changing historical outputs."""
    cases = {case["id"]: case for case in canonical_cases(split)}
    experiment = client.experiments.get_experiment(experiment_id=experiment_id)
    if experiment["dataset_id"] != sync_dataset(client, split).id:
        raise ValueError("Experiment belongs to a different dataset")
    if len(experiment["task_runs"]) != len(cases) or {
        run.get("output", {}).get("id") for run in experiment["task_runs"]
    } != set(cases):
        raise ValueError("Experiment does not contain exactly the canonical cases")
    count = 0
    for run in experiment["task_runs"]:
        row = run["output"]
        if not isinstance(row, dict) or row.get("id") not in cases:
            raise ValueError("Experiment contains a run outside the canonical split")
        for name, value in evaluation_scores(cases[row["id"]], row).items():
            client.experiments.log_evaluation(experiment_run_id=run["id"],
                name="strict_v2_" + name, score=float(value), label=str(value).lower())
            count += 1
    return count


def sync_dataset(client, split):
    name = f"Pocket-v2-{split}"
    cases = canonical_cases(split)
    digest = checksum(cases)
    matches = [item for item in client.datasets.list() if item["name"] == name]
    if matches:
        dataset = client.datasets.get_dataset(dataset=matches[0]["id"])
        actual = {item["metadata"]["case_id"]: item for item in dataset.examples}
        if len(actual) != len(cases) or any(
            item["id"] not in actual or actual[item["id"]]["metadata"].get("dataset_sha256") != digest
            or actual[item["id"]]["input"].get("case") != item
            or actual[item["id"]]["output"] != item["expected"]
            or actual[item["id"]]["metadata"].get("category") != item["category"]
            or actual[item["id"]]["metadata"].get("capability") != item["capability"]
            or actual[item["id"]]["metadata"].get("reference_time") != item["reference_time"]
            for item in cases
        ):
            raise ValueError(f"Phoenix dataset {name} differs from canonical cases; refusing overwrite")
        return dataset
    examples = [{"input": {"case": case}, "output": case["expected"],
                 "metadata": {"case_id": case["id"], "dataset_version": VERSION,
                              "dataset_sha256": digest, "category": case["category"],
                              "capability": case["capability"], "reference_time": case["reference_time"]}}
                for case in cases]
    return client.datasets.create_dataset(name=name, examples=examples,
                                          dataset_description=f"Pocket v{VERSION}; canonical SHA256 {digest}")


def import_baseline(client, split):
    """Import recorded results with original trace timestamps, without inference."""
    dataset = sync_dataset(client, split)
    report_path = Path(__file__).parent / "reports" / f"benchmark-5ab4ae48-{split}.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    name = "Pocket baseline 5ab4ae48"
    matches = [item for item in client.experiments.list(dataset_id=dataset.id) if item.get("name") == name]
    if matches:
        raise ValueError("Baseline experiment already exists; inspect it before attempting another import")
    rows = report["results"]
    examples = {item["metadata"]["case_id"]: item["id"] for item in dataset.examples}
    spans = client.spans.get_spans(project_identifier="Pocket-Evaluations",
                                   trace_ids=[r["trace_id"] for r in rows],
                                   name="evaluation.case", limit=100)
    spans_by_trace = {item["context"]["trace_id"]: item for item in spans}
    if len(rows) != 50 or any(r["trace_id"] not in spans_by_trace or r["id"] not in examples for r in rows):
        raise ValueError("Baseline trace or example missing; no experiment was created")
    experiment = client.experiments.create(
        dataset_id=dataset.id, dataset_version_id=dataset.version_id, experiment_name=name,
        experiment_description="Historical imported benchmark, original Liquid outputs and trace timestamps",
        experiment_metadata={"benchmark_run_id": report["benchmark_run_id"], "model": report["model"],
                             "quantization": report["quantization"], "prompt_sha256": report["prompt_sha256"],
                             "tool_schema_sha256": report["tool_schema_sha256"], "dataset_version": VERSION,
                             "source_report": str(report_path.name), "source": "historical_import"})
    for row in rows:
        trace = spans_by_trace[row["trace_id"]]
        run = client.experiments.log_run(
            experiment_id=experiment["id"], dataset_example_id=examples[row["id"]], output=row,
            start_time=datetime.fromisoformat(trace["start_time"]),
            end_time=datetime.fromisoformat(trace["end_time"]), trace_id=row["trace_id"], error=row["error"])
        case = next(case for case in canonical_cases(split) if case['id'] == row['id'])
        for score_name, value in evaluation_scores(case, row).items():
            client.experiments.log_evaluation(experiment_run_id=run["id"], name="strict_v2_" + score_name,
                                              score=float(value), label=str(value).lower())
    return experiment


def run_experiment(client, split, name, case_id=None):
    """Run the actual agent harness over each canonical dataset example."""
    from evaluations.run import traced_evaluation
    from pocket.model_client import LlamaCppClient
    from pocket.prompts import build_system_prompt
    from pocket.tools import get_output_schema
    from pocket.telemetry import flush, request_id
    from trajectories import evaluation_context
    from pocket import storage
    os.environ["POCKET_TRACING"] = "1"
    os.environ["POCKET_SYNTHETIC_PHOENIX_CONTENT"] = "1"
    dataset = sync_dataset(client, split)
    examples = [item for item in dataset.examples if case_id is None or item['metadata']['case_id'] == case_id]
    if not examples:
        raise ValueError(f'Unknown case: {case_id}')
    model = LlamaCppClient()
    schema = get_output_schema()
    schema_bytes = json.dumps(schema, sort_keys=True, separators=(",", ":")).encode()
    git_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    experiment = client.experiments.create(
        dataset_id=dataset.id, dataset_version_id=dataset.version_id, experiment_name=name,
        experiment_metadata={"model": model.model, "quantization": os.getenv("POCKET_MODEL_QUANTIZATION", "unknown"),
                             "prompt_sha256": hashlib.sha256(build_system_prompt().encode()).hexdigest(),
                             "tool_schema_sha256": hashlib.sha256(schema_bytes).hexdigest(),
                             "git_commit": git_commit, "dataset_version": VERSION,
                             "dataset_sha256": checksum(canonical_cases(split)),
                             "evaluator_version": "pocket-v2-strict-1",
                             "permission_policy": os.getenv('POCKET_PERMISSION_POLICY', '1'),
                             "policy_sha256": hashlib.sha256((Path(__file__).resolve().parents[1] / 'pocket' / 'action_policy.py').read_bytes()).hexdigest() if (Path(__file__).resolve().parents[1] / 'pocket' / 'action_policy.py').exists() else 'not-installed',
                             "reliability_prompt": os.getenv('POCKET_RELIABILITY_PROMPT', '1'),
                             "prompt_version": "sha256:" + hashlib.sha256(build_system_prompt().encode()).hexdigest(),
                             "git_worktree_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip()),
                             "temperature": 0.1, "max_tokens": 256,
                             "case_count": len(examples), "partial": case_id is not None})
    original = storage.DATABASE_PATH
    try:
        with tempfile.TemporaryDirectory() as directory, evaluation_context(split):
            for index, item in enumerate(examples):
                case = item["input"]["case"]
                storage.DATABASE_PATH = Path(directory) / f"{index}.db"
                usage_start = len(model.usage_records)
                inference_durations = []
                def generate(messages):
                    started = time.perf_counter()
                    try:
                        return model.generate(messages, schema)
                    finally:
                        inference_durations.append(time.perf_counter() - started)
                start = datetime.now(timezone.utc)
                row = traced_evaluation(case, generate, split, request_id())
                end = datetime.now(timezone.utc)
                row["inference_latency_seconds"] = inference_durations
                row["token_usage"] = model.usage_records[usage_start:]
                run = client.experiments.log_run(
                    experiment_id=experiment["id"], dataset_example_id=item["id"], output=row,
                    start_time=start, end_time=end, trace_id=row["trace_id"], error=row["error"])
                scores = evaluation_scores(case, row)
                for score_name, value in scores.items():
                    client.experiments.log_evaluation(experiment_run_id=run["id"], name=score_name,
                                                      score=float(value), label=str(value).lower())
                print(f"{index + 1}/{len(examples)} {case['id']} {'PASS' if row['end_to_end'] else 'FAIL'}", flush=True)
    finally:
        storage.DATABASE_PATH = original
        flush()
    return experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["sync", "import-baseline", "run", "summarize", "annotate"])
    parser.add_argument("--split", choices=["development", "heldout"], default="development")
    parser.add_argument("--name", default="Pocket experiment")
    parser.add_argument("--experiment-id", help="Phoenix experiment ID for summarize")
    parser.add_argument("--case-id", help="Run one explicitly marked integration case")
    args = parser.parse_args()
    from phoenix.client import Client
    client = Client()
    if args.command in ("summarize", "annotate"):
        if not args.experiment_id:
            parser.error(f"{args.command} requires --experiment-id")
        if args.command == "summarize":
            print(json.dumps(summarize_experiment(client, args.experiment_id), indent=2))
        else:
            print(f"Upserted {annotate_experiment(client, args.experiment_id, args.split)} annotations")
        return
    for split in ((args.split,) if args.command == "run" else ("development", "heldout")):
        if args.command == "sync":
            dataset = sync_dataset(client, split)
            print(f"{split}: {dataset.id} {len(dataset.examples)} examples")
        elif args.command == "import-baseline":
            experiment = import_baseline(client, split)
            print(f"{split}: imported experiment {experiment['id']}")
        else:
            experiment = run_experiment(client, split, args.name, args.case_id)
            print(f"{split}: experiment {experiment['id']}")


if __name__ == "__main__":
    main()
