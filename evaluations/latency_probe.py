"""Run a small synthetic latency probe in a fresh process per tracing setting."""
import argparse
import json
import os
import statistics
import tempfile
import time
from pathlib import Path

from pocket import storage
from evaluations.phoenix_native import canonical_cases
from evaluations.run import traced_evaluation
from pocket.model_client import LlamaCppClient
from pocket.telemetry import flush, request_id
from pocket.tools import get_output_schema
from trajectories import evaluation_context


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    model = LlamaCppClient()
    schema = get_output_schema()
    inference = []
    def generator(messages):
        start = time.perf_counter()
        try:
            return model.generate(messages, schema)
        finally:
            inference.append(time.perf_counter() - start)
    cases = canonical_cases('development')[:4]
    rows = []
    original = storage.DATABASE_PATH
    try:
        with tempfile.TemporaryDirectory() as directory, evaluation_context('development'):
            for i, case in enumerate(cases):
                storage.DATABASE_PATH = Path(directory) / f'{i}.db'
                rows.append(traced_evaluation(case, generator, 'development', request_id()))
    finally:
        storage.DATABASE_PATH = original
        flush()
    result = {'tracing': os.getenv('POCKET_TRACING', '0'), 'case_ids': [c['id'] for c in cases],
              'latency_seconds': [r['latency_seconds'] for r in rows],
              'median_seconds': statistics.median(r['latency_seconds'] for r in rows),
              'inference_latency_seconds': inference,
              'inference_median_seconds': statistics.median(inference) if inference else None,
              'tokens': model.usage_records}
    Path(args.output).write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
