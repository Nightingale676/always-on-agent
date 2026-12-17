"""Evaluate routing without executing actions or touching the user's database."""
import argparse
import contextlib
import io
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import storage
from agent import run_with_repair
from model_client import LlamaCppClient, as_generator
from tools import get_output_schema


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=("development", "heldout"), default="heldout")
    parser.add_argument("--mode", choices=("fake", "live"), default="fake")
    parser.add_argument("--output", default="evaluation-report")
    parser.add_argument("--min-accuracy", type=float)
    args = parser.parse_args()
    dataset = json.loads((Path(__file__).parent / "dataset_v1.json").read_text(encoding="utf-8"))
    generator = as_generator(LlamaCppClient(), get_output_schema()) if args.mode == "live" else None
    results = []
    with tempfile.TemporaryDirectory() as temporary:
        storage.DATABASE_PATH = Path(temporary) / "eval.db"
        for group in dataset["groups"]:
            for index, item in enumerate(group["items"]):
                if (index < 7) != (args.split == "development"):
                    continue
                for template in group["templates"]:
                    prompt = template.format(item=item)
                    expected = group["tool"]
                    if generator is None:
                        argument = {"add_scratchpad": {"text": item}, "save_memory": {"content": item},
                                    "ask_clarification": {"question": "Please clarify"},
                                    "no_action": {"reason": "No action"}}[expected]
                        response = json.dumps({"tool": expected, "arguments": argument})
                        generate = lambda messages: response
                    else:
                        generate = generator
                    start = time.perf_counter()
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):
                            result = run_with_repair(prompt, generate)
                        selected = result.tool
                        arguments_correct = None
                        if selected == expected and expected == "add_scratchpad":
                            arguments_correct = result.arguments.text.strip().lower() == item.lower()
                        elif selected == expected and expected == "save_memory":
                            arguments_correct = item.lower() in result.arguments.content.lower()
                        success = selected == expected and arguments_correct is not False
                        error = None
                    except Exception as exc:
                        selected, arguments_correct, success = None, None, False
                        error = type(exc).__name__
                    results.append({"category": group["category"], "expected": expected, "actual": selected,
                                    "argument_correct": arguments_correct, "success": success,
                                    "latency_seconds": time.perf_counter() - start, "error": error})
    count = len(results)
    scores = {category: sum(r["success"] for r in results if r["category"] == category) /
              sum(r["category"] == category for r in results) for category in {r["category"] for r in results}}
    latencies = sorted(r["latency_seconds"] for r in results)
    report = {"dataset_version": dataset["version"], "split": args.split, "mode": args.mode,
              "count": count, "task_accuracy": sum(r["success"] for r in results) / count,
              "tool_accuracy": sum(r["actual"] == r["expected"] for r in results) / count,
              "category_accuracy": scores, "latency_median_seconds": statistics.median(latencies),
              "latency_p95_seconds": latencies[max(0, int(0.95 * count + 0.9999) - 1)], "results": results}
    output = Path(args.output)
    output.with_suffix(".json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    output.with_suffix(".md").write_text(
        f"# Evaluation report\n\nMode: {args.mode}, split: {args.split}, cases: {count}\n\n"
        f"Tool accuracy: {report['tool_accuracy']:.1%}\n\nTask accuracy: {report['task_accuracy']:.1%}\n\n"
        + "\n".join(f"- {category}: {score:.1%}" for category, score in sorted(scores.items())) + "\n",
        encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "results"}, indent=2))
    return int(args.min_accuracy is not None and report["task_accuracy"] < args.min_accuracy)


if __name__ == "__main__":
    sys.exit(main())
