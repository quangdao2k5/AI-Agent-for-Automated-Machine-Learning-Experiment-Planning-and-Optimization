"""Matched 24-configuration search with two feedback checkpoints."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from random import Random
from statistics import mean
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd

from scripts import feedback_allocation_study as base
from scripts import feedback_racing as racing
from scripts import feedback_racing_replicated as replicated
from scripts.feedback_confirm_split import fit_receipt
from scripts.grounded_runtime.budget import amount, spend
from scripts.grounded_suite import read, require, sha
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.selection_v2.guard import quote
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits
from src.llm.client import LLMOutputError
from src.proposer import ProposerFatalError
from src.storage import write_json_atomic


ROOT = base.ROOT
BASE = ROOT / 'artifacts/feedback_adaptive_search'
DATASETS = ('ctg', 'shuttle', 'bank')
PROMPT = ('Choose a measured anchor for trying new variants of its ML family. '
          'The observations supplied are macro-F1 on two repeated development CV partitions. '
          'Copy the supplied observed_vs_lr for the selected anchor. Describe a reason and a '
          'testable expectation for the new variants. Unknown scores are not evidence of performance.')


def load_data(name):
    source = BASE / 'sources'
    if name == 'ctg':
        raw = pd.read_csv(source / 'ctg.csv')
        frame = raw.drop(columns=['CLASS', 'NSP'])
        labels = (raw['NSP'] != 1).astype(int)
    elif name == 'shuttle':
        with ZipFile(source / 'shuttle.zip') as archive, archive.open('shuttle.tst') as file:
            raw = pd.read_csv(file, sep=r'\s+', header=None)
        frame = raw.drop(columns=[9]).rename(columns=lambda i: f'feature_{i + 1}')
        labels = (raw[9] != 1).astype(int)
    else:
        with ZipFile(source / 'bank.zip') as archive:
            with ZipFile(BytesIO(archive.read('bank.zip'))) as inner, inner.open('bank.csv') as file:
                raw = pd.read_csv(file, sep=';')
        frame = raw[['age', 'balance', 'day', 'campaign', 'pdays', 'previous']]
        labels = raw['y'].map({'no': 0, 'yes': 1})
    X = frame.astype(float)
    require(set(labels) == {0, 1} and np.isfinite(X.to_numpy()).all(), 'Unexpected source data')
    ids = np.sort(np.random.default_rng(741).choice(len(X), min(len(X), 2500), replace=False))
    X, y = X.iloc[ids].reset_index(drop=True), labels.iloc[ids].astype(int).reset_index(drop=True)
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    return X, y, groups, ids


def prepare():
    require(not (BASE / 'contract.json').exists(), 'Already frozen')
    with patch.multiple(base, BASE=BASE, DATASETS=DATASETS, load_data=load_data):
        # base.prepare fingerprints ZIP sources. CTG is also archived as a source ZIP.
        base.prepare()
        c = base.contract()
    for case in c['cases']:
        require(len(case['catalogue']) >= 39 and len({a['family'] for a in case['catalogue'][:8]}) == 8,
                'Need eight unique initial families and enough variations')
    c.update(trials=24, scheduled_rounds=[8, 8, 8], output_tokens=750, finalists=3,
             score_gate='mean paired test macro-F1 delta >= .002 and >= 2 positive dataset means',
             trace_gate='valid plan and score-only counterfactual differs in >=4 feedback trajectories')
    for path in (Path(__file__), Path(racing.__file__), Path(replicated.__file__), BASE/'sources/ctg.csv'):
        c['files'][str(path.relative_to(ROOT))] = sha(path)
    write_json_atomic(BASE / 'contract.json', c)
    print('Frozen 12 sessions at 24 distinct ML configurations per arm', flush=True)


def contract():
    c = read(BASE / 'contract.json')
    replicated.verify_hashes(ROOT, c['files'])
    require(all(base.version(p) == v for p, v in c['versions'].items()), 'Runtime changed')
    return c


def bundle(case):
    with patch.object(base, 'load_data', load_data):
        X, y, folds, split, ids = base.bundle(case['dataset'], case['seed'])
    require(split_fingerprint(split) == case['split_sha256'] and split_fingerprint(folds) == case['folds_sha256']
            and sha256(ids.tobytes()).hexdigest() == case['sample_sha256'], 'Frozen split changed')
    return X, y, folds


def rank_remaining(case, scores, arm, anchor=None):
    remaining = [a for a in case['catalogue'] if a['id'] not in scores]
    families = sorted({a['family'] for a in remaining})
    Random(case['seed'] + 199).shuffle(families)
    if arm == 'feedback':
        strengths = {f: max(min(scores[a['id']]) for a in case['catalogue']
                            if a['family'] == f and a['id'] in scores) for f in families}
        families.sort(key=strengths.__getitem__, reverse=True)
    if anchor is not None:
        family = next(a['family'] for a in case['catalogue'] if a['id'] == anchor)
        families.remove(family)
        families.insert(0, family)
    eligible = {f: [a for a in remaining if a['family'] == f] for f in families}
    # Spread eight slots over at least four distinct families when available.
    result = []
    for level in (0, 1, 2, 3):
        for family in [*families[:4], *families[4:]] if level >= 2 else families[:4]:
            if len(eligible[family]) > level:
                result.append(eligible[family][level])
    for action in remaining:
        if action not in result:
            result.append(action)
    return result[:8]


def request(case, scores, arm, previous):
    choices = [a for a in case['catalogue'] if a['id'] in scores and any(b['family'] == a['family'] and
                b['id'] not in scores for b in case['catalogue'])]
    _, schema = replicated.request(case, scores, [], choices, arm)
    schema['properties']['basis_ids']['items']['enum'] = list(scores)
    facts = []
    lr = mean(round(v, 6) for v in scores['initial_lr'])
    for a in choices:
        measured = [round(v, 6) for v in scores[a['id']]]
        delta = mean(measured) - lr
        relation = 'higher' if delta > 1e-12 else 'lower' if delta < -1e-12 else 'tied'
        facts.append({'id': a['id'], 'family': a['family'], 'config': a['config'],
                      'screen_macro_f1': measured if arm == 'feedback' else None,
                      'observed_vs_lr': relation if arm == 'feedback' else 'unknown'})
    payload = {'dataset': case['metadata'], 'metric': 'macro_f1', 'measured_anchor_options': facts,
               'previous_plan': previous, 'initial_lr_macro_f1_mean': lr if arm == 'feedback' else None}
    return [{'role': 'system', 'content': PROMPT}, {'role': 'user', 'content': json.dumps(payload, separators=(',', ':'))}], schema


def next_plan(c, case, folder, round_index, scores, arm, previous):
    path = folder / f'plan_{round_index}.json'
    ledger = folder / 'ledger.jsonl'
    messages, schema = request(case, scores, arm, previous)
    if path.exists():
        row = read(path)
        require(row['messages'] == messages and row['schema'] == schema, 'Saved context differs')
        return row
    require(len(read_rows(ledger)) == round_index - 1, 'Uncommitted request, inspect before retry')
    config = {'model': c['model'], 'max_output_tokens': c['output_tokens'], 'stage_cap_usd': case['cap_usd'],
              'shared_cap_usd': case['cap_usd'], 'max_stage_api_attempts': 2, 'prior_ledgers': [], 'api_timeout_seconds': 60}
    client = RequestBudgetClient(ROOT, config, ledger, case['id'], profile=c['profile'], case_cap=case['cap_usd'])
    row = {'messages': messages, 'schema': schema}
    try:
        reply = client.chat(messages, response_schema=schema)
        row.update(raw=reply.text, response_id=reply.response_id)
        row['plan'] = replicated.checked_plan(reply.text, schema, scores, arm)
    except (LLMOutputError, ProposerFatalError, ValueError) as error:
        row['fallback'] = type(error).__name__
    write_json_atomic(path, row)
    return row


def run_case(case):
    c = contract()
    X, y, folds = bundle(case)
    with patch.object(base, 'BASE', BASE):
        for arm in c['arms']:
            run_arm(c, case, arm, X, y, folds)


def run_arm(c, case, arm, X, y, folds):
    folder = BASE / 'sessions' / case['id'] / arm
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / 'complete.json').exists():
        return
    (folder / 'ledger.jsonl').touch(exist_ok=True)
    initial = case['catalogue'][:8]
    evidence, scores, rounds = {}, {}, []
    previous = None
    for round_index in range(3):
        if round_index == 0:
            actions, alternative = initial, initial
        else:
            current = next_plan(c, case, folder, round_index, scores, arm, previous)
            previous = current.get('plan')
            anchor = previous['action_id'] if previous else None
            actions = rank_remaining(case, scores, arm, anchor)
            alternative = rank_remaining(case, scores, 'blind', anchor)
        rounds.append({'executed': [a['id'] for a in actions], 'without_scores': [a['id'] for a in alternative]})
        for a in actions:
            measurements = [racing.measure(case, a, tag, folds[tag], X, y) for tag in ('primary', '731')]
            require(all(r['score'] is not None for r in measurements), 'Experiment failed')
            scores[a['id']] = [r['score'] for r in measurements]
            evidence[a['id']] = measurements
    require(len(scores) == 24, 'Budget or configuration coverage differs')
    incumbents = sorted(scores, key=lambda aid: mean(scores[aid]), reverse=True)[:3]
    by_id = {a['id']: a for a in case['catalogue']}
    finals = {aid: racing.measure(case, by_id[aid], '991', folds['991'], X, y) for aid in incumbents}
    winner = max(incumbents, key=lambda aid: mean([*scores[aid], finals[aid]['score']]))
    write_json_atomic(folder / 'complete.json', {'rounds': rounds, 'screen': evidence, 'finalists': finals, 'winner': winner,
        'ledger_sha256': sha(folder / 'ledger.jsonl'), 'plan_hashes': [sha(folder / f'plan_{i}.json') for i in (1, 2)]})
    print(case['id'], arm, winner, flush=True)


def audit_arm(c, case, arm):
    folder = BASE / 'sessions' / case['id'] / arm
    r = read(folder / 'complete.json')
    ledger = folder / 'ledger.jsonl'
    rows = read_rows(ledger)
    require(sha(ledger) == r['ledger_sha256'] and len(rows) == 2 and spend(rows) <= amount(case['cap_usd']), 'Ledger differs')
    scores, previous = {}, None
    valid = 0
    for i, stage in enumerate(r['rounds']):
        if i == 0:
            actions = alternative = case['catalogue'][:8]
        else:
            path = folder / f'plan_{i}.json'
            require(sha(path) == r['plan_hashes'][i-1], 'Plan receipt differs')
            row = read(path)
            messages, schema = request(case, scores, arm, previous)
            require(messages == row['messages'] and schema == row['schema'], 'Prompt differs')
            q = quote(messages, schema, {'model': c['model'], 'max_output_tokens': c['output_tokens']}, c['profile'])
            require(rows[i-1]['request_quote'] == q and not rows[i-1].get('budget_anomaly'), 'Budget receipt differs')
            previous = row.get('plan')
            if previous:
                require(previous == replicated.checked_plan(row['raw'], schema, scores, arm) and
                        rows[i-1]['response_id'] == row['response_id'], 'Plan validation differs')
                valid += 1
            anchor = previous['action_id'] if previous else None
            actions = rank_remaining(case, scores, arm, anchor)
            alternative = rank_remaining(case, scores, 'blind', anchor)
        require(stage['executed'] == [a['id'] for a in actions] and stage['without_scores'] == [a['id'] for a in alternative],
                'Allocation replay differs')
        for aid in stage['executed']:
            receipts = r['screen'][aid]
            for item in receipts:
                replicated.verify_measurement(item)
            scores[aid] = [item['score'] for item in receipts]
    top = sorted(scores, key=lambda aid: mean(scores[aid]), reverse=True)[:3]
    require(len(scores) == 24 and set(top) == set(r['finalists']), 'Finalist set differs')
    for item in r['finalists'].values():
        replicated.verify_measurement(item)
    winner = max(top, key=lambda aid: mean([*scores[aid], r['finalists'][aid]['score']]))
    require(winner == r['winner'], 'Selection replay differs')
    return {'case': case['id'], 'arm': arm, 'winner': winner, 'valid': valid,
            'changed': sum(s['executed'] != s['without_scores'] for s in r['rounds']),
            'responses': [row['response_id'] for row in rows if row['status'] == 'response'],
            'usage_usd': float(spend([row for row in rows if row['status'] == 'response'], False)),
            'budget_usd': float(spend(rows)), 'complete_sha256': sha(folder / 'complete.json')}


def evaluate():
    c = contract()
    records = [audit_arm(c, case, arm) for case in c['cases'] for arm in c['arms']]
    responses = [rid for row in records for rid in row['responses']]
    require(len(responses) == len(set(responses)), 'Duplicate response ID')
    lock = BASE / 'test_lock.json'
    identity = {'contract_sha256': sha(BASE / 'contract.json'), 'records': records}
    if lock.exists():
        require(read(lock) == identity, 'Selection changed after locking')
    else:
        write_json_atomic(lock, identity)
    pairs = []
    for case in c['cases']:
        X, y, groups, _ = load_data(case['dataset'])
        split = create_splits(X, y, groups, case['seed'])
        require(split_fingerprint(split) == case['split_sha256'], 'Test split differs')
        pair = {'case': case['id'], 'dataset': case['dataset'], 'seed': case['seed']}
        actions = {a['id']: a for a in case['catalogue']}
        for row in [r for r in records if r['case'] == case['id']]:
            pair[row['arm']] = fit_receipt(actions[row['winner']], X, y, split, BASE / 'test' / case['id'] / row['arm'])
        pairs.append({**pair, 'delta': pair['feedback'] - pair['blind']})
    by_dataset = {d: mean(p['delta'] for p in pairs if p['dataset'] == d) for d in DATASETS}
    delta = mean(by_dataset.values())
    valid = sum(r['valid'] for r in records)
    changed = sum(r['changed'] > 0 for r in records if r['arm'] == 'feedback')
    result = {'pairs': pairs, 'by_dataset': by_dataset, 'mean_delta': delta,
              'score_gate': delta >= .002 and sum(v > 1e-12 for v in by_dataset.values()) >= 2,
              'trace_gate': changed >= 4 and valid == 24, 'changed_feedback_sessions': changed,
              'valid_plans': valid, 'known_responses': len(responses), 'usage_usd': sum(r['usage_usd'] for r in records),
              'budget_usd': sum(r['budget_usd'] for r in records), 'test_lock_sha256': sha(lock)}
    write_json_atomic(BASE / 'results.json', result)
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['prepare', 'run', 'evaluate'])
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    if args.stage == 'prepare':
        prepare()
    elif args.stage == 'evaluate':
        evaluate()
    else:
        require(args.live, 'Explicit live flag required')
        with (BASE / '.batch.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with ProcessPoolExecutor(max_workers=4) as pool:
                list(pool.map(run_case, contract()['cases']))
