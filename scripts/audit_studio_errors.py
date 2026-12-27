"""Offline audit of paired FP/FN and estimated request headroom for the four v1 traces."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from threadpoolctl import threadpool_limits

from scripts.check_studio_hypothesis import verify
from scripts.studio_diagnostics import fixed_errors
from scripts.study_studio_cutoff import EVIDENCE, NAMES, h, web, source, read, require, write_json_atomic
from scripts.grounded_runtime.budget import amount, spend


def replay(task):
    name, path = task
    web.configure_live_model()
    prepared, _ = source(name, path)
    if name == 'phoneme':
        record = read(EVIDENCE/'092-phoneme.json')
        observed, warmup = record['runs'][h.VERSION], record['warmup_sha256']
        cap = observed['cap']
    else:
        record = read(EVIDENCE/'093-three-datasets.json')
        observed, warmup = record['runs'][name][h.VERSION], record['warmup_sha256'][name]
        cap = record['protocol']['cases'][name]['cap']
    measurements = []
    estimates = []
    compare, request = h.compare, h.request

    def paired(parent, trial, points, signal, goal):
        result = compare(parent, trial, points, signal, goal)
        errors = fixed_errors(parent, trial, result)
        fixed = next(p for p in points if p['cutoff'] == parent['cutoff'])
        require(errors is not None, 'Missing error comparison')
        for key, row in [('before', parent), ('after', fixed)]:
            for kind in ('FP','FN'):
                direct = sum(rep[kind] for rep in row['repeats']) / len(row['repeats'])
                require(direct == errors[key][kind], 'Inconsistent paired counts')
        increased = [k for k in ('FP','FN') if errors['before'][k] < errors['after'][k]]
        measurements.append(dict(trial=len(measurements)+9, parent=parent['id'], fixed=parent['cutoff'],
                                 retuned=trial['cutoff'], errors=errors, primary_delta=result['primary_delta'],
                                 predicted_signal=signal, status=result['status'], increased=increased))
        return result

    def capture_request(*args):
        messages, schema = request(*args)
        policy = web.studio_engine.POLICY
        quote = web.quote(messages, schema, dict(model=policy['model'], max_output_tokens=1200),
                          policy['input_profile'])
        index = len(estimates)
        require(quote['request_sha256'] == observed['request_sha256'][index], 'Different payload')
        estimates.append(quote['reserved_usd'])
        return messages, schema

    with threadpool_limits(limits=1), patch.object(h, 'compare', paired), patch.object(h, 'request', capture_request):
        verify(prepared, h.VERSION, observed, warmup)
    require(len(measurements) == len(estimates) == 16, 'Missing comparisons')
    # Recalculate admission only. No assumption about how GPT would answer a different limit.
    costs = observed.get('usage_by_call')
    if costs is None:
        costs = next(h.read_rows(p) for p in (web.DATA/'hypothesis-review').glob('*/ledger.jsonl')
                     if [r['request_quote']['request_sha256'] for r in h.read_rows(p)] == observed['request_sha256'])
    rows = [dict(status='response', upper_cost_usd=r['upper_cost_usd']) for r in costs]
    require(len(rows) == 16 and float(spend(rows)) == observed['charged'], 'Invalid historical spend')
    headroom = [float(amount(cap)-spend(rows[:i])-amount(reserve)) for i,reserve in enumerate(estimates)]
    gains = [m for m in measurements if m['primary_delta'] > 0]
    return name, dict(paired=len(measurements), primary_gains=len(gains),
                      gains_with_more_errors=[m['trial'] for m in gains if m['increased']],
                      applicable_at_1200=sum(x >= 0 for x in headroom), min_headroom_usd=min(headroom),
                      longest_response=max(r['completion_tokens'] for r in costs), measurements=measurements)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--phoneme', type=Path)
    args = cli.parse_args()
    with ProcessPoolExecutor(3) as pool:
        report = dict(pool.map(replay, [(n, args.phoneme) for n in NAMES]))
    write_json_atomic(EVIDENCE/'096-error-audit.json', report)
    for n, audit in report.items():
        print(n, {k:v for k,v in audit.items() if k != 'measurements'})
