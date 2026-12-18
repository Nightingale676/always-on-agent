"""Re-evaluate saved synthetic development responses with the revised policy.

This is deterministic replay, not a new model-quality or latency measurement.
"""
import json
import tempfile
from pathlib import Path

from phoenix.client import Client
from pocket import storage
from evaluations.phoenix_native import canonical_cases
from evaluations.run import execute_case, metrics
from trajectories import evaluation_context


def main():
    experiment_id = 'RXhwZXJpbWVudDo3'
    experiment = Client().experiments.get_experiment(experiment_id=experiment_id)
    saved = {run['output']['id']: run['output'] for run in experiment['task_runs']}
    cases = canonical_cases('development')
    if set(saved) != {case['id'] for case in cases}:
        raise ValueError('Saved experiment does not contain exactly the development cases')
    original = storage.DATABASE_PATH
    rows = []
    try:
        with tempfile.TemporaryDirectory() as directory, evaluation_context('development'):
            for index, case in enumerate(cases):
                responses = iter(a['response'] for a in saved[case['id']]['attempts'])
                storage.DATABASE_PATH = Path(directory) / f'{index}.db'
                rows.append(execute_case(case, lambda _: next(responses)))
    finally:
        storage.DATABASE_PATH = original
    result = {'kind': 'deterministic_saved_response_replay', 'source_experiment_id': experiment_id,
              'model_inference_performed': False, 'metrics': metrics(rows), 'results': rows}
    path = Path('evaluations/reports/phase1f-policy-review-replay.json')
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(result['metrics'], indent=2))


if __name__ == '__main__':
    main()
