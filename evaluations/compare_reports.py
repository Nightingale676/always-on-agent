"""Compare two v2 report files without modifying either report."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    old = json.loads(args.previous.read_text(encoding="utf-8"))
    new = json.loads(args.current.read_text(encoding="utf-8"))
    fields = ("dataset_version", "split", "slice", "model", "quantization", "prompt_sha256", "tool_schema_sha256")
    comparison = {name: {"previous": old.get(name), "current": new.get(name), "matches": old.get(name) == new.get(name)} for name in fields}
    changes = {}
    for name in ("tool_selection_accuracy", "argument_level_accuracy", "end_to_end_success",
                 "clarification_accuracy", "no_action_accuracy", "unintended_write_rate",
                 "latency_seconds"):
        before = old["metrics"][name]
        after = new["metrics"][name]
        changes[name] = {"previous": before, "current": after}
    result = {"configuration_fields": comparison, "metrics": changes,
              "tokens": {"previous": old["tokens"], "current": new["tokens"]},
              "limitations": "The prior benchmark omitted synthetic content capture and used a different Phoenix project, so tracing overhead differs. Matching model labels and hashes do not verify server flags, hardware load, weight digest, or stochastic run equivalence. Scoring is conservative."}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.with_suffix(".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    lines = ["# V2 benchmark comparison", "", result["limitations"], "", "## Configuration", ""]
    lines += [f"- {name}: {'match' if value['matches'] else 'DIFF'} ({value['previous']} → {value['current']})" for name, value in comparison.items()]
    lines += ["", "## Metrics", ""]
    lines += [f"- {name}: {json.dumps(value['previous'])} → {json.dumps(value['current'])}" for name, value in changes.items()]
    lines += ["", "## Token totals", "", f"- Previous: {json.dumps(old['tokens'])}", f"- Current: {json.dumps(new['tokens'])}"]
    args.output.with_suffix(".md").write_text("\n".join(lines)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
