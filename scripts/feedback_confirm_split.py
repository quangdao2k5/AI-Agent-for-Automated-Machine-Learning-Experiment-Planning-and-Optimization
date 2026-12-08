"""Paired feedback experiment with disjoint screening, confirmation and test data."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import mean
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy.io import arff
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

from scripts import feedback_allocation_study as base
from scripts import feedback_racing as racing
from scripts import feedback_racing_replicated as replicated
from scripts.grounded_runtime.budget import amount, spend
from scripts.grounded_suite import read, require, sha
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.selection_v2.guard import quote
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits, validate_cv_folds
from src.final_evaluation import _fit_test
from src.llm.client import LLMOutputError
from src.llm.integrity import decode_config
from src.proposer import ProposerFatalError
from src.registry import get_registry
from src.storage import write_json_atomic


ROOT = base.ROOT
BASE = ROOT / 'artifacts/feedback_confirm_split'
DATASETS = ('skin', 'credit', 'debrecen')
PROMPT = ('Choose one eligible configuration for a new confirmation split. '
          'Use macro-F1, observed_vs_lr is supplied for each eligible ID. '
          'If it is unknown, avoid claiming observed performance. '
          'Describe one short reason and one future expectation on the unseen confirmation split.')


def load_data(name):
    with ZipFile(BASE / 'sources' / f'{name}.zip') as archive:
        if name == 'skin':
            with archive.open('Skin_NonSkin.txt') as file:
                frame = pd.read_csv(file, sep=r'\s+', header=None, names=['blue', 'green', 'red', 'class'])
            labels = frame.pop('class').map({1: 1, 2: 0})
        elif name == 'credit':
            with archive.open('australian.dat') as file:
                data = pd.read_csv(file, sep=r'\s+', header=None)
            labels = data.pop(14)
            # Use continuous attributes listed in the source documentation.
            frame = data[[1, 2, 6, 9, 12, 13]].rename(columns=lambda x: f'A{x + 1}')
        else:
            rows, _ = arff.loadarff(StringIO(archive.read('messidor_features.arff').decode('utf-8-sig')))
            data = pd.DataFrame(rows)
            labels = data.iloc[:, -1].astype(int)
            # Exclude the output of the separate AM/FM classifier.
            frame = data.iloc[:, :18]
    X = frame.astype(float)
    require(set(labels) == {0, 1} and np.isfinite(X.to_numpy()).all(), 'Unexpected source data')
    ids = np.sort(np.random.default_rng(741).choice(len(X), min(len(X), 2500), replace=False))
    X, y = X.iloc[ids].reset_index(drop=True), labels.iloc[ids].astype(int).reset_index(drop=True)
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    return X, y, groups, ids


def partitions(X, y, groups, seed):
    outer = create_splits(X, y, groups, seed)
    dev = outer['dev_indices']
    inner = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=seed + 131)
    train, valid = next(inner.split(X.iloc[dev], y.iloc[dev], groups[dev]))
    train, valid = dev[train], dev[valid]
    require(set(groups[train]).isdisjoint(groups[valid]), 'Screen and confirmation overlap')
    require(set(y.iloc[valid]) == {0, 1}, 'Confirmation needs both classes')
    folds = {}
    for repeat in (731, 991):
        cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=repeat)
        folds[str(repeat)] = list(cv.split(X.iloc[train], y.iloc[train], groups[train]))
        validate_cv_folds(folds[str(repeat)], len(train), y.iloc[train], groups[train])
    confirm = {'dev_indices': train, 'test_indices': valid}
    return outer, confirm, folds


def frozen():
    contract = read(BASE / 'contract.json')
    replicated.verify_hashes(ROOT, contract['files'])
    require(all(base.version(p) == v for p, v in contract['versions'].items()), 'Runtime changed')
    return contract


def prepare():
    path = BASE / 'contract.json'
    require(not path.exists(), 'Study already frozen')
    with patch.multiple(base, BASE=BASE, DATASETS=DATASETS, load_data=load_data):
        base.prepare()
        contract = base.contract()
    for case in contract['cases']:
        X, y, groups, ids = load_data(case['dataset'])
        outer, confirm, folds = partitions(X, y, groups, case['seed'])
        require(split_fingerprint(outer) == case['split_sha256'], 'Outer split differs')
        case['confirm_sha256'] = split_fingerprint(confirm)
        case['screen_folds_sha256'] = split_fingerprint(folds)
        case['row_counts'] = [len(confirm['dev_indices']), len(confirm['test_indices']), len(outer['test_indices'])]
        case['catalogue'] = case['catalogue'][:24]
        require(len(case['catalogue']) == 24, 'Incomplete catalogue')
    contract.update(output_tokens=850, fits_per_arm=149, max_attempts_per_arm=2,
                    score_gate='mean paired macro-F1 delta >= .002 and positive means on >=2 datasets',
                    trace_gate='>=4 paired shortlist changes and twelve valid factual plans after allowed recovery',
                    policy='keep shared best by confirmation unless challenger beats it on confirmation by .002 and on both screen repeats')
    for source in (Path(__file__), Path(replicated.__file__), Path(racing.__file__), BASE / 'study_contract.json'):
        contract['files'][str(source.relative_to(ROOT))] = sha(source)
    write_json_atomic(path, contract)
    print('Frozen six pairs, 149 fits per arm and up to two API attempts per arm', flush=True)


def inputs(case, scores, automatic, eligible, arm):
    _, schema = replicated.request(case, scores, automatic, eligible, arm)
    lr = mean(scores['initial_lr'])
    rows = []
    for action in eligible:
        evidence = [round(value, 6) for value in scores[action['id']]]
        delta = mean(evidence) - mean(round(value, 6) for value in scores['initial_lr'])
        relation = 'higher' if delta > 1e-12 else 'lower' if delta < -1e-12 else 'tied'
        rows.append({'id': action['id'], 'config': action['config'],
                     'screen_macro_f1': evidence if arm == 'feedback' else None,
                     'observed_vs_lr': relation if arm == 'feedback' else 'unknown'})
    payload = {'dataset': case['metadata'], 'metric': 'macro_f1',
               'shared_and_automatic_finalists': [a['id'] for a in automatic],
               'initial_lr_mean': round(lr, 6) if arm == 'feedback' else None, 'eligible': rows}
    return [{'role': 'system', 'content': PROMPT},
            {'role': 'user', 'content': json.dumps(payload, separators=(',', ':'))}], schema


def choose_winner(automatic, nominee, scores, confirmed):
    fixed = max(automatic[:2], key=confirmed.__getitem__)
    challengers = [aid for aid in [*automatic[2:], nominee]
                   if confirmed[aid] >= confirmed[fixed] + .002
                   and all(a > b for a, b in zip(scores[aid], scores[fixed]))]
    return max([fixed, *challengers], key=confirmed.__getitem__)


def fit_receipt(action, X, y, indices, folder):
    path, model = folder / 'result.json', folder / 'model.joblib'
    folder.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        config = decode_config(action['config'], get_registry())
        result = _fit_test(config, X, y, indices, {'numeric_columns': list(X.columns), 'categorical_columns': []}, model)
        write_json_atomic(path, {**result, 'model_sha256': sha(model), 'config': action['config'],
                                'split_sha256': split_fingerprint(indices)})
    row = read(path)
    require(row['config'] == action['config'] and row['model_sha256'] == sha(model) and
            row['split_sha256'] == split_fingerprint(indices), 'Fitted model identity changed')
    cm = np.asarray(row['test_confusion_matrix'])
    require(cm.sum() == len(indices['test_indices']), 'Prediction count mismatch')
    labels = [i for i in range(2) for j in range(2) for _ in range(cm[i, j])]
    predictions = [j for i in range(2) for j in range(2) for _ in range(cm[i, j])]
    require(abs(f1_score(labels, predictions, average='macro') - row['test_macro_f1']) < 1e-12, 'F1 differs')
    return row['test_macro_f1']


def measure_screen(case, X, y, folds):
    with patch.object(base, 'BASE', BASE):
        rows = {a['id']: [racing.measure(case, a, tag, splits, X, y) for tag, splits in folds.items()]
                for a in case['catalogue']}
    require(all(r['score'] is not None for values in rows.values() for r in values), 'Screening fit failed')
    write_json_atomic(BASE / 'screen' / f"{case['id']}.json", rows)
    return {aid: [r['score'] for r in values] for aid, values in rows.items()}


def run_case(case):
    contract = frozen()
    X, y, groups, ids = load_data(case['dataset'])
    outer, confirm, folds = partitions(X, y, groups, case['seed'])
    require(sha256(ids.tobytes()).hexdigest() == case['sample_sha256'] and
            split_fingerprint(outer) == case['split_sha256'] and
            split_fingerprint(confirm) == case['confirm_sha256'] and
            split_fingerprint(folds) == case['screen_folds_sha256'], 'Frozen split differs')
    train = confirm['dev_indices']
    scores = measure_screen(case, X.iloc[train].reset_index(drop=True), y.iloc[train].reset_index(drop=True), folds)
    for arm in contract['arms']:
        folder = BASE / 'sessions' / case['id'] / arm
        folder.mkdir(parents=True, exist_ok=True)
        path, ledger = folder / 'decision.json', folder / 'ledger.jsonl'
        automatic, eligible = replicated.shortlist(case, scores, arm)
        messages, schema = inputs(case, scores, automatic, eligible, arm)
        if path.exists():
            decision = read(path)
            require((decision['messages'], decision['schema']) == (messages, schema), 'Request changed')
        else:
            require(not ledger.exists(), 'Resolve interrupted request before sending another')
            cap = case['cap_usd']
            config = {'model': contract['model'], 'max_output_tokens': contract['output_tokens'], 'stage_cap_usd': cap,
                      'shared_cap_usd': cap, 'max_stage_api_attempts': contract['max_attempts_per_arm'],
                      'prior_ledgers': [], 'api_timeout_seconds': 60}
            guard = quote(messages, schema, config, contract['profile'])
            require(guard['reserved_usd'] * contract['max_attempts_per_arm'] <= cap, 'Not enough budget for recovery')
            ledger.touch(exist_ok=False)
            client = RequestBudgetClient(ROOT, config, ledger, case['id'], profile=contract['profile'], case_cap=cap)
            decision = {'messages': messages, 'schema': schema, 'failed_attempts': [], 'valid': False}
            for _ in range(contract['max_attempts_per_arm']):
                try:
                    reply = client.chat(messages, response_schema=schema)
                    plan = replicated.checked_plan(reply.text, schema, scores, arm)
                    decision.update(plan=plan, response_id=reply.response_id, raw=reply.text, valid=True)
                    break
                except (LLMOutputError, ProposerFatalError, ValueError) as error:
                    decision['failed_attempts'].append(type(error).__name__)
            decision['nominee'] = decision['plan']['action_id'] if decision['valid'] else eligible[0]['id']
            write_json_atomic(path, decision)
        actions = [*automatic, next(a for a in eligible if a['id'] == decision['nominee'])]
        confirmation = {a['id']: fit_receipt(a, X, y, confirm, BASE / 'confirmation' / case['id'] / a['id'])
                        for a in actions}
        auto_ids = [a['id'] for a in automatic]
        winner = choose_winner(auto_ids, decision['nominee'], scores, confirmation)
        write_json_atomic(folder / 'complete.json', {'auto_ids': auto_ids, 'nominee': decision['nominee'],
                         'winner': winner, 'confirmation': confirmation, 'decision_sha256': sha(path),
                         'ledger_sha256': sha(ledger)})
        print(case['id'], arm, winner, confirmation[winner], flush=True)


def evaluate():
    contract = frozen()
    records = []
    seen = set()
    for case in contract['cases']:
        X, y, groups, _ = load_data(case['dataset'])
        outer, confirm, _ = partitions(X, y, groups, case['seed'])
        actions = {a['id']: a for a in case['catalogue']}
        receipts = read(BASE / 'screen' / f"{case['id']}.json")
        require(set(receipts) == set(actions), 'Incomplete screening receipt')
        for values in receipts.values():
            for receipt in values:
                replicated.verify_measurement(receipt)
        scores = {aid: [r['score'] for r in values] for aid, values in receipts.items()}
        for arm in contract['arms']:
            folder = BASE / 'sessions' / case['id'] / arm
            complete, decision = read(folder / 'complete.json'), read(folder / 'decision.json')
            rows = read_rows(folder / 'ledger.jsonl')
            require(complete['decision_sha256'] == sha(folder / 'decision.json') and
                    complete['ledger_sha256'] == sha(folder / 'ledger.jsonl'), 'Session receipt changed')
            automatic, eligible = replicated.shortlist(case, scores, arm)
            messages, schema = inputs(case, scores, automatic, eligible, arm)
            guard = quote(messages, schema, {'model': contract['model'], 'max_output_tokens': contract['output_tokens']}, contract['profile'])
            require(messages == decision['messages'] and schema == decision['schema'] and
                    1 <= len(rows) <= contract['max_attempts_per_arm'] and spend(rows) <= amount(case['cap_usd']),
                    'Decision or budget differs')
            for row in rows:
                require(row['request_quote'] == guard and not row.get('budget_anomaly'), 'Invalid request cost receipt')
                if row['status'] == 'response':
                    require(row['response_id'] not in seen, 'Reused response')
                    seen.add(row['response_id'])
            if decision['valid']:
                verified = replicated.checked_plan(decision['raw'], schema, scores, arm)
                require(decision['plan'] == verified and verified['action_id'] == decision['nominee'] and
                        rows[-1]['response_id'] == decision['response_id'], 'LLM decision differs')
            else:
                require(decision['nominee'] == eligible[0]['id'], 'Fallback differs')
            auto_ids = [a['id'] for a in automatic]
            finalists = [*auto_ids, decision['nominee']]
            for aid in finalists:
                require((BASE / 'confirmation' / case['id'] / aid / 'result.json').exists(), 'Missing confirmation')
            checked = {aid: fit_receipt(actions[aid], X, y, confirm, BASE / 'confirmation' / case['id'] / aid)
                       for aid in finalists}
            winner = choose_winner(auto_ids, decision['nominee'], scores, checked)
            require(complete['auto_ids'] == auto_ids and complete['nominee'] == decision['nominee'] and
                    complete['confirmation'] == checked and complete['winner'] == winner, 'Policy replay differs')
            records.append({'case': case['id'], 'arm': arm, 'split_sha256': split_fingerprint(outer),
                            'selected': actions[winner], 'automatic': auto_ids, 'nominee': decision['nominee'],
                            'valid': decision['valid'], 'budget_usd': float(spend(rows)),
                            'usage_usd': float(spend([r for r in rows if r['status'] == 'response'], False)),
                            'requests': len(rows), 'holds': sum(r['status'] != 'response' for r in rows),
                            'complete_sha256': sha(folder / 'complete.json')})
    lock = BASE / 'test_lock.json'
    locked = {'contract_sha256': sha(BASE / 'contract.json'), 'selections': records}
    if lock.exists():
        require(read(lock) == locked, 'Test selection changed')
    else:
        write_json_atomic(lock, locked)
    pairs = []
    for case in contract['cases']:
        X, y, groups, _ = load_data(case['dataset'])
        outer = create_splits(X, y, groups, case['seed'])
        rows = [r for r in records if r['case'] == case['id']]
        pair = {'case': case['id'], 'dataset': case['dataset'], 'seed': case['seed']}
        for row in rows:
            require(row['split_sha256'] == split_fingerprint(outer), 'Test split differs')
            pair[row['arm']] = fit_receipt(row['selected'], X, y, outer, BASE / 'test' / case['id'] / row['arm'])
        pairs.append({**pair, 'delta': pair['feedback'] - pair['blind'], 'changed': rows[0]['automatic'] != rows[1]['automatic']})
    by_dataset = {name: mean(r['delta'] for r in pairs if r['dataset'] == name) for name in DATASETS}
    delta = mean(by_dataset.values())
    valid = sum(r['valid'] for r in records)
    result = {'pairs': pairs, 'by_dataset': by_dataset, 'mean_delta': delta,
              'score_gate': delta >= .002 and sum(value > 1e-12 for value in by_dataset.values()) >= 2,
              'trace_gate': sum(p['changed'] for p in pairs) >= 4 and valid == len(records), 'valid_plans': valid,
              'known_responses': len(seen), 'usage_usd': sum(r['usage_usd'] for r in records),
              'budget_usd': sum(r['budget_usd'] for r in records), 'requests': sum(r['requests'] for r in records),
              'holds': sum(r['holds'] for r in records), 'test_lock_sha256': sha(lock)}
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
        import fcntl
        with (BASE / '.batch.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with ProcessPoolExecutor(max_workers=3) as pool:
                list(pool.map(run_case, frozen()['cases']))
