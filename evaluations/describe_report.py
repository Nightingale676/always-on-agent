"""Add an auditable failure taxonomy and case table to an existing report."""
import argparse
import json
from collections import Counter
from pathlib import Path


def classify(row):
    if row["error"]:
        if row["attempts"] and any(not a["valid"] for a in row["attempts"]):
            return "invalid_output_or_exhausted_repair"
        return "execution_or_transport_error"
    if row["capability"] == "unsupported" and row["category"] == "multi_intent" and not row["end_to_end"]:
        return "unsupported_multi_intent"
    if not row["tool_correct"]:
        if row["attempts"]:
            try:
                proposed = json.loads(row["attempts"][-1]["response"])
                if proposed.get("tool") == row["expected"]["tool"]:
                    return "grounding_substituted_tool"
            except (ValueError, TypeError, AttributeError):
                pass
        return "incorrect_tool"
    if row["expected"]["tool"] == "ask_clarification" and not row["argument_correct"]:
        return "incorrect_clarification_focus"
    if row["expected"]["tool"] == "create_reminder" and not all(
            row["argument_checks"].get(key, False) for key in ("date", "time")):
        return "reminder_date_or_time"
    if not row["argument_correct"]:
        return "argument_mismatch"
    if not row["state_verified"]:
        return "unexpected_database_state"
    return "other"


def enrich(path):
    report = json.loads(path.read_text(encoding="utf-8"))
    for section in [report["metrics"], *report["categories"].values(), *report["capabilities"].values()]:
        failures = section["validation_failure_rate"]
        total = failures["denominator"]
        successes = total - failures["numerator"]
        section["validation_success_rate"] = {
            "numerator": successes, "denominator": total,
            "value": successes / total if total else None,
        }
    failures = [r for r in report["results"] if not r["end_to_end"]]
    for row in failures:
        row["failure_type"] = classify(row)
    report["failure_taxonomy"] = dict(Counter(r["failure_type"] for r in failures))
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    text = ["# Liquid evaluation details", "",
            f"Dataset {report['dataset_version']}, split {report['split']}, model {report['model']}, quantization {report['quantization']}.",
            f"Prompt hash: {report['prompt_sha256']}", f"Schema hash: {report['tool_schema_sha256']}", "",
            "## Metrics", ""]
    if report.get("benchmark_run_id"):
        text[2:2] = [f"Benchmark run ID: {report['benchmark_run_id']}", ""]
    if "rescore" in report:
        text[2:2] = [f"Scoring correction: {report['rescore']['method']} {report['rescore']['changes']}", ""]
    for name, value in report["metrics"].items():
        text.append(f"- {name}: {json.dumps(value)}")
    text += ["", "## Token usage", "", f"- Totals: {json.dumps(report['tokens'])}",
             f"- Number of responses reporting each field: {json.dumps(report['token_observations'])}",
             "", "## Failure taxonomy", ""]
    text += [f"- {key}: {value}" for key, value in sorted(report["failure_taxonomy"].items())]
    text += ["", "The grounding-substitution category identifies cases where the final raw model tool matches the expected tool but validation returns another. Other semantic mismatches and heuristic scoring errors require manual review.",
             "", "## Capability and category results", ""]
    text += [f"- {key}: {json.dumps(value['end_to_end_success'])}" for key, value in report["capabilities"].items()]
    text += [f"- {key}: {json.dumps(value['end_to_end_success'])}" for key, value in report["categories"].items()]
    text += ["", "## All cases", ""]
    for row in report["results"]:
        text.append(f"- {row['id']} [{row['capability']}, {row['category']}] {row['input']} — expected {json.dumps(row['expected'], ensure_ascii=False)}; actual {json.dumps(row['actual'], ensure_ascii=False)}; result {'pass' if row['end_to_end'] else row.get('failure_type')}; error {row['error']}; Phoenix trace {row.get('trace_id')}.")
    text += ["", "## Future work", "", "Review lexical and clarification mismatches by hand, expand out-of-distribution cases, and address supported failure categories on the development split. Do not tune against this held-out run. Capture provider and runtime configuration when comparing latency."]
    path.with_suffix(".md").write_text("\n".join(text) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reports", nargs="+", type=Path)
    for report in parser.parse_args().reports:
        enrich(report)
