import unittest
from types import SimpleNamespace

from evaluations.phoenix_native import canonical_cases, evaluation_scores, sync_dataset, summarize_experiment


class DatasetAPI:
    def __init__(self):
        self.items = {}

    def list(self):
        return [{"name": name, "id": name} for name in self.items]

    def get_dataset(self, dataset):
        return self.items[dataset]

    def create_dataset(self, name, examples, dataset_description):
        self.items[name] = SimpleNamespace(id=name, examples=examples)
        return self.items[name]


class NativeDatasetTests(unittest.TestCase):
    def test_canonical_splits_are_distinct_and_complete(self):
        from evaluations.dataset_v2 import build_cases
        dev, heldout = canonical_cases("development"), canonical_cases("heldout")
        self.assertEqual((len(dev), len(heldout)), (50, 50))
        self.assertEqual(dev, [case for case in build_cases() if case['split'] == 'development'])
        self.assertTrue({x['id'] for x in dev}.isdisjoint(x['id'] for x in heldout))
        self.assertTrue(all(x['split'] == 'heldout' for x in heldout))

    def test_sync_is_idempotent_and_detects_changed_example(self):
        api = DatasetAPI()
        client = SimpleNamespace(datasets=api)
        first = sync_dataset(client, 'development')
        self.assertIs(first, sync_dataset(client, 'development'))
        self.assertEqual(len(api.items), 1)
        first.examples[0]['input']['case'] = {'id': 'changed'}
        with self.assertRaises(ValueError):
            sync_dataset(client, 'development')

    def test_invalid_split_is_rejected(self):
        with self.assertRaises(ValueError):
            canonical_cases('other')

    def test_write_rate_uses_only_cases_where_no_write_is_expected(self):
        case = canonical_cases('development')[0]
        case['expected']['tool'] = 'add_scratchpad'
        row = dict(tool_correct=True, argument_correct=True, end_to_end=True,
                   attempts=[{'valid': True}], error=None, unintended_write=False,
                   exact_action=True)
        self.assertNotIn('unintended_write', evaluation_scores(case, row))
        case['expected']['tool'] = 'no_action'
        row['unintended_write'] = True
        self.assertTrue(evaluation_scores(case, row)['unintended_write'])

    def test_permission_score_only_when_a_write_was_proposed(self):
        case = canonical_cases('development')[0]
        case['expected']['tool'] = 'no_action'
        row = dict(tool_correct=False, argument_correct=False, end_to_end=False,
                   attempts=[{'valid': True}], error=None, unintended_write=False,
                   exact_action=False, actual={'tool': 'add_scratchpad'},
                   policy_allowed=False, policy_reason='negated_or_cancelled')
        self.assertTrue(evaluation_scores(case, row)['permission_enforcement'])
        row['actual']['tool'] = 'no_action'
        self.assertNotIn('permission_enforcement', evaluation_scores(case, row))

    def test_summary_does_not_invent_missing_token_usage(self):
        experiment = SimpleNamespace(experiments=SimpleNamespace(
            get_experiment=lambda **_: {'task_runs': []}))
        summary = summarize_experiment(experiment, 'synthetic')
        self.assertIsNone(summary['token_usage']['total_tokens'])
        self.assertIsNone(summary['inference_latency_seconds']['p95'])
        self.assertIsNone(summary['metrics']['end_to_end_success']['value'])
