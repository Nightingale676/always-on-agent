"""Rescore previously recorded model responses without another inference run."""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pocket import storage
from evaluations.run import execute_case, metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = json.loads(args.source.read_text(encoding="utf-8"))
    if report["split"] != "heldout":
        raise SystemExit("Replay currently supports the frozen held-out set only")
    dataset = Path(__file__).with_name("heldout_v2.jsonl").read_bytes()
    if hashlib.sha256(dataset).hexdigest() != "d67c7aae74138acbf62b7b06d547d80811a358fc4a9b2f9211ad66b86e488794":
        raise SystemExit("Held-out snapshot checksum mismatch")
    cases = {case["id"]: case for case in map(json.loads, dataset.splitlines())}
    original_database = storage.DATABASE_PATH
    rows = []
    try:
        with tempfile.TemporaryDirectory() as directory:
            for index, old in enumerate(report["results"]):
                if old["error"] or not old["attempts"]:
                    raise ValueError(f"Cannot replay transport/execution error for {old['id']}")
                storage.DATABASE_PATH = Path(directory) / f"{index}.db"
                responses = iter(attempt["response"] for attempt in old["attempts"])
                row = execute_case(cases[old["id"]], lambda messages: next(responses))
                if row["actual"] != old["actual"]:
                    raise ValueError(f"Replayed action differs for {old['id']}")
                row["latency_seconds"] = old["latency_seconds"]
                row["run_id"] = old["run_id"]
                rows.append(row)
    finally:
        storage.DATABASE_PATH = original_database
    report["results"] = rows
    report["metrics"] = metrics(rows)
    report["categories"] = {name: metrics([r for r in rows if r["category"] == name])
                            for name in sorted({r["category"] for r in rows})}
    report["capabilities"] = {name: metrics([r for r in rows if r["capability"] == name])
                              for name in ("supported", "unsupported")}
    report["rescore"] = {"source": str(args.source),
                         "method": "Replayed original model responses into fresh isolated databases; retained original latency and token counts.",
                         "changes": "Scratchpad database text comparison now accepts case and trailing punctuation as specified by v2."}
    report.pop("failure_taxonomy", None)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    from evaluations.describe_report import enrich
    enrich(args.output)
    print(json.dumps(report["metrics"], indent=2))


if __name__ == "__main__":
    main()
