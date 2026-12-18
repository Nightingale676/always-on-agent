"""Generate local comparison artifacts from completed Phoenix experiments."""
import argparse
import json
import math
import statistics
from pathlib import Path
from phoenix.client import Client
from collections import Counter
from evaluations.run import metrics
from evaluations.describe_report import classify


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--experiment', action='append', required=True, help='label=Phoenix experiment ID')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    client = Client()
    out = {}
    for item in args.experiment:
        label, experiment_id = item.split('=', 1)
        exp = client.experiments.get_experiment(experiment_id=experiment_id)
        rows = [run['output'] for run in exp['task_runs']]
        if len(rows) != 50:
            raise ValueError(f'{label}: expected 50 completed cases, got {len(rows)}')
        inference = sorted(duration for row in rows for duration in row.get('inference_latency_seconds', []))
        out[label] = {'experiment_id': experiment_id, 'metadata': exp['experiment_metadata'],
                      'metrics': metrics(rows),
                      'failure_taxonomy': dict(Counter(classify(row) for row in rows if not row['end_to_end'])),
                      'inference_latency_seconds': {'count': len(inference),
                          'p50': statistics.median(inference) if inference else None,
                          'p95': inference[math.ceil(len(inference) * .95) - 1] if inference else None},
                      'token_usage': {key: (sum(record[key] for row in rows for record in row.get('token_usage', []))
                                            if sum(len(row.get('token_usage', [])) for row in rows) == sum(len(row.get('attempts', [])) for row in rows)
                                            and all(key in record for row in rows for record in row.get('token_usage', []))
                                            and any(row.get('token_usage') for row in rows) else None)
                                      for key in ('prompt_tokens', 'completion_tokens', 'total_tokens')},
                      'categories': {category: metrics([r for r in rows if r['category'] == category])
                                     for category in sorted({r['category'] for r in rows})},
                      'capabilities': {cap: metrics([r for r in rows if r['capability'] == cap])
                                       for cap in ('supported', 'unsupported')},
                      'results': rows,
                      'needs_human_argument_review': [r['id'] for r in rows if r['tool_correct'] and not r['argument_correct']
                                                     and r['expected']['tool'] in ('add_scratchpad', 'save_memory', 'create_reminder')]}
    path = Path(args.output)
    path.with_suffix('.json').write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding='utf-8')
    lines = ['# Phase 1F experiment comparison', '', '| Experiment | Tool | End-to-end | Unintended writes | Clarification | Abstention |',
             '| --- | --- | --- | --- | --- | --- |']
    def fmt(item):
        return f"{item['numerator']}/{item['denominator']}" if item['denominator'] else 'N/A'
    for label, data in out.items():
        m = data['metrics']
        lines.append(f"| {label} | {fmt(m['tool_selection_accuracy'])} | {fmt(m['end_to_end_success'])} | {fmt(m['unintended_write_rate'])} | {fmt(m['clarification_accuracy'])} | {fmt(m['no_action_accuracy'])} |")
    lines.extend(['', 'The no-write denominator includes only cases that do not expect a write.',
                  'Strict lexical scoring can reject semantically equivalent arguments; review these cases individually.',
                  'Full per-case results and category metrics are in the JSON report.'])
    for label, data in out.items():
        flagged = data['needs_human_argument_review']
        lines.append(f"- {label}: {len(flagged)} scratchpad, memory or reminder argument mismatches require human review: " + (', '.join(flagged) if flagged else 'none'))
        lines.append(f"  Failure categories: {data['failure_taxonomy']}")
        latency = data['metrics']['latency_seconds']
        lines.append(f"  Supported success: {fmt(data['capabilities']['supported']['end_to_end_success'])}; unsupported handling: {fmt(data['capabilities']['unsupported']['end_to_end_success'])}; latency P50/P95: {latency['p50']:.2f}s / {latency['p95']:.2f}s; reported token totals: {data['token_usage']}.")
    path.with_suffix('.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'Wrote {path.with_suffix(".json")} and {path.with_suffix(".md")}')


if __name__ == '__main__':
    main()
