"""Verify saved Phoenix baseline records against the original benchmark reports."""
import json
from pathlib import Path

from phoenix.client import Client
from evaluations.phoenix_native import canonical_cases, evaluation_scores, sync_dataset
from evaluations.run import metrics


def verify(client, split):
    dataset = sync_dataset(client, split)
    candidates = [x for x in client.experiments.list(dataset_id=dataset.id)
                  if x.get('name') == 'Pocket baseline 5ab4ae48']
    if len(candidates) != 1:
        raise ValueError(f'{split}: expected exactly one baseline experiment')
    experiment = client.experiments.get_experiment(experiment_id=candidates[0]['id'])
    report = json.loads((Path(__file__).parent / 'reports' /
                         f'benchmark-5ab4ae48-{split}.json').read_text(encoding='utf-8'))
    expected = {r['id']: r for r in report['results']}
    runs = experiment['task_runs']
    if len(runs) != 50 or len(canonical_cases(split)) != 50:
        raise ValueError(f'{split}: incorrect case count')
    by_case = {r['output']['id']: r for r in runs}
    if set(by_case) != set(expected):
        raise ValueError(f'{split}: case IDs do not match report')
    if any(by_case[k]['output'] != row or by_case[k]['trace_id'] != row['trace_id']
           for k, row in expected.items()):
        raise ValueError(f'{split}: baseline outputs or trace IDs differ')
    actual_metrics = metrics([r['output'] for r in runs])
    for name, value in actual_metrics.items():
        if report['metrics'][name] != value:
            raise ValueError(f'{split}: metric differs: {name}')
    evaluations = {(e.experiment_run_id, e.name): e.result for e in experiment['evaluation_runs']}
    cases = {case['id']: case for case in canonical_cases(split)}
    for case_id, run in by_case.items():
        expected_scores = evaluation_scores(cases[case_id], run['output'])
        for name, value in expected_scores.items():
            score = evaluations.get((run['id'], 'strict_v2_' + name))
            if score is None or score['score'] != float(value):
                raise ValueError(f'{split}: missing or incorrect {name} for {case_id}')
        if 'unintended_write' not in expected_scores and (run['id'], 'strict_v2_unintended_write') in evaluations:
            raise ValueError(f'{split}: ineligible case included in write denominator')
    ids = [r['trace_id'] for r in runs]
    spans = client.spans.get_spans(project_identifier='Pocket-Evaluations', trace_ids=ids,
                                   name='evaluation.case', limit=100)
    found = {s['context']['trace_id'] for s in spans}
    if set(ids) != found:
        raise ValueError(f'{split}: missing {len(set(ids)-found)} root traces')
    print(f'{split}: 50 matching cases, outputs, trace IDs and root spans; metrics match')


if __name__ == '__main__':
    client = Client()
    for split in ('development', 'heldout'):
        verify(client, split)
