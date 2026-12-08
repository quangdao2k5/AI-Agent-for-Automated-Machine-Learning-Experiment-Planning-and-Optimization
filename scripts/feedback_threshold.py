"""Paired confirmation of evidence-guided selection of a decision threshold."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score
from threadpoolctl import threadpool_limits

from scripts import feedback_allocation_study as base
from scripts.attainable_target_gate import verify_hashes
from scripts.grounded_runtime.budget import amount, spend
from scripts.grounded_suite import read, require, sha
from scripts.matched_v1.decision import validate_shape
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.selection_v2.guard import quote
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits
from src.llm.client import LLMOutputError
from src.llm.integrity import decode_config
from src.pipeline_builder import build_pipeline
from src.proposer import ProposerFatalError
from src.registry import get_registry
from src.storage import write_json_atomic


ROOT = base.ROOT
BASE = ROOT / 'artifacts/feedback_threshold'
DATASETS = ('bankruptcy', 'dropout', 'news')
THRESHOLDS = ('0.03', '0.05', '0.08', '0.10', '0.13', '0.16', '0.20', '0.24', '0.28',
              '0.32', '0.36', '0.40', '0.45', '0.50', '0.55', '0.60', '0.65', '0.70')
PROMPT = ('Select a probability threshold for maximizing macro-F1 of the fitted binary classifier. '
          'Predict class 1 when its probability is at least the threshold. Return a threshold from '
          'the eligible list and one sentence explaining the choice. Copy comparison_to_default '
          'from the corresponding observation, or use unknown if no observations were supplied. '
          'The observations are cross-validation and do not imply a test result.')


def load_data(name):
    with ZipFile(BASE / 'sources' / f'{name}.zip') as archive:
        if name == 'bankruptcy':
            with archive.open('data.csv') as source:
                data = pd.read_csv(source)
            frame = data.rename(columns=str.strip)
            y = frame.pop('Bankrupt?')
        elif name == 'dropout':
            with archive.open('data.csv') as source:
                data = pd.read_csv(source, sep=';')
            y = data['Target'].eq('Dropout').astype(int)
            frame = data[['Previous qualification (grade)', 'Admission grade', 'Age at enrollment',
                          'Unemployment rate', 'Inflation rate', 'GDP']]
        else:
            filename, = [n for n in archive.namelist() if n.endswith('OnlineNewsPopularity.csv')]
            with archive.open(filename) as source:
                data = pd.read_csv(source)
            data = data.rename(columns=str.strip)
            y = data.pop('shares').ge(10000).astype(int)
            frame = data.drop(columns=['url', 'timedelta'])
    X = frame.astype(float)
    require(set(y) == {0, 1} and np.isfinite(X.to_numpy()).all(), 'Unexpected source data')
    ids = np.sort(np.random.default_rng(741).choice(len(X), min(len(X), 4000), replace=False))
    X, y = X.iloc[ids].reset_index(drop=True), y.iloc[ids].astype(int).reset_index(drop=True)
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    return X, y, groups, ids


def prepare():
    path = BASE / 'contract.json'
    require(not path.exists(), 'Study already frozen')
    with patch.multiple(base, BASE=BASE, DATASETS=DATASETS, load_data=load_data):
        base.prepare()
        c = base.contract()
    c.update(output_tokens=1200, shared_estimator='hist_gradient_boosting_0', thresholds=list(THRESHOLDS),
             score_gate='mean paired test macro-F1 delta >= .002 and >=2 positive dataset means',
             trace_gate='all plans valid with different threshold in >=4 pairs',
             policy='allow measured thresholds within .002 of best worst-repeat OOF macro-F1 in feedback arm',
             max_attempts=2, scope='paired intervention at threshold selection, fixed registry estimator')
    c['files'][str(Path(__file__).relative_to(ROOT))] = sha(Path(__file__))
    c['files'][str((BASE / 'study_contract.json').relative_to(ROOT))] = sha(BASE / 'study_contract.json')
    write_json_atomic(path, c)
    print('Frozen threshold experiment on six paired splits', flush=True)


def frozen():
    c = read(BASE / 'contract.json')
    verify_hashes(ROOT, c['files'])
    require(all(base.version(p) == v for p, v in c['versions'].items()), 'Runtime changed')
    return c


@threadpool_limits.wrap(limits=1)
def probabilities(config, X, y, train, validation):
    pipeline = build_pipeline(config, list(X.columns), [], random_state=config.seed)
    pipeline.fit(X.iloc[train], y.iloc[train])
    return pipeline.predict_proba(X.iloc[validation])[:, 1]


def score_curve(y, probability):
    values = {}
    for threshold in THRESHOLDS:
        labels = probability >= float(threshold)
        values[threshold] = {'macro_f1': float(f1_score(y, labels, average='macro')),
                             'confusion': confusion_matrix(y, labels, labels=[0, 1]).tolist()}
    return values


def make_curve(case, config):
    with patch.object(base, 'load_data', load_data):
        X, y, folds, split, ids = base.bundle(case['dataset'], case['seed'])
    require(split_fingerprint(split) == case['split_sha256'] and split_fingerprint(folds) == case['folds_sha256'] and
            sha256(ids.tobytes()).hexdigest() == case['sample_sha256'], 'Frozen data or split changed')
    result = []
    for tag in ('primary', '731'):
        p = np.zeros(len(y))
        for train, validation in folds[tag]:
            p[validation] = probabilities(config, X, y, train, validation)
        result.append({'repeat': tag, 'target': y.tolist(), 'probability': p.tolist(), 'scores': score_curve(y, p)})
    return result


def prompt(case, repeats, arm):
    robust = {t: min(r['scores'][t]['macro_f1'] for r in repeats) for t in THRESHOLDS}
    eligible = [t for t in THRESHOLDS if robust[t] >= max(robust.values()) - .002] if arm == 'feedback' else list(THRESHOLDS)
    control = mean(r['scores']['0.50']['macro_f1'] for r in repeats)
    observations = []
    relations = {}
    for t in THRESHOLDS:
        scores = [r['scores'][t]['macro_f1'] for r in repeats]
        gap = mean(scores) - control
        relations[t] = 'higher' if gap > 1e-12 else 'lower' if gap < -1e-12 else 'same'
        observations.append({'threshold': t, 'macro_f1_per_repeat': [round(v, 6) for v in scores],
                             'confusion_per_repeat': [r['scores'][t]['confusion'] for r in repeats],
                             'comparison_to_default': relations[t]})
    fields = {'threshold': {'type': 'string', 'enum': eligible}, 'reason': {'type': 'string'},
              'comparison_to_default': {'type': 'string', 'enum': ['higher', 'lower', 'same', 'unknown']}}
    schema = {'type': 'object', 'properties': fields, 'required': list(fields), 'additionalProperties': False}
    payload = {'dataset_summary': case['metadata'], 'estimator': 'hist_gradient_boosting', 'default_threshold': '0.50',
               'eligible_thresholds': eligible, 'validation_observations': observations if arm == 'feedback' else None}
    message = [{'role': 'system', 'content': PROMPT}, {'role': 'user', 'content': json.dumps(payload, separators=(',', ':'))}]
    expected = relations if arm == 'feedback' else dict.fromkeys(THRESHOLDS, 'unknown')
    return message, schema, expected


def check(raw, schema, expected):
    plan = json.loads(raw)
    validate_shape(plan, schema)
    require(plan['reason'].strip() and plan['comparison_to_default'] == expected[plan['threshold']], 'Unsupported comparison')
    return plan


def choose(c, case, repeats, arm):
    folder = BASE / 'sessions' / case['id'] / arm
    folder.mkdir(parents=True, exist_ok=True)
    path, ledger = folder / 'decision.json', folder / 'ledger.jsonl'
    if path.exists():
        return
    require(not ledger.exists(), 'Inspect unfinished request before retrying')
    messages, schema, expected = prompt(case, repeats, arm)
    cap = case['cap_usd']
    config = {'model': c['model'], 'max_output_tokens': c['output_tokens'], 'stage_cap_usd': cap,
              'shared_cap_usd': cap, 'max_stage_api_attempts': c['max_attempts'], 'prior_ledgers': [], 'api_timeout_seconds': 60}
    q = quote(messages, schema, config, c['profile'])
    require(q['reserved_usd'] * c['max_attempts'] <= cap, 'Recovery would exceed case cap')
    ledger.touch(exist_ok=False)
    client = RequestBudgetClient(ROOT, config, ledger, case['id'], profile=c['profile'], case_cap=cap)
    state = {'messages': messages, 'schema': schema, 'failed_attempts': [], 'valid': False}
    for _ in range(c['max_attempts']):
        try:
            response = client.chat(messages, response_schema=schema)
            plan = check(response.text, schema, expected)
            state.update(raw=response.text, plan=plan, response_id=response.response_id, valid=True)
            break
        except (LLMOutputError, ProposerFatalError, ValueError) as error:
            state['failed_attempts'].append(type(error).__name__)
    default = schema['properties']['threshold']['enum'][0] if arm == 'feedback' else '0.50'
    state.update(threshold=state['plan']['threshold'] if state['valid'] else default, ledger_sha256=sha(ledger))
    write_json_atomic(path, state)
    print(case['id'], arm, state['threshold'], state['valid'], flush=True)


def run_case(case):
    c = frozen()
    action = next(a for a in case['catalogue'] if a['id'] == c['shared_estimator'])
    config = decode_config(action['config'], get_registry())
    p = BASE / 'cv' / f"{case['id']}.json"
    if not p.exists():
        write_json_atomic(p, make_curve(case, config))
    repeats = read(p)
    for arm in c['arms']:
        choose(c, case, repeats, arm)


def audit(c, case, repeats, arm):
    folder = BASE / 'sessions' / case['id'] / arm
    p, ledger = folder / 'decision.json', folder / 'ledger.jsonl'
    state = read(p)
    rows = read_rows(ledger)
    messages, schema, expected = prompt(case, repeats, arm)
    q = quote(messages, schema, {'model': c['model'], 'max_output_tokens': c['output_tokens']}, c['profile'])
    require(sha(ledger) == state['ledger_sha256'] and messages == state['messages'] and schema == state['schema'] and
            spend(rows) <= amount(case['cap_usd']) and 1 <= len(rows) <= c['max_attempts'], 'Decision receipt differs')
    require(all(row['request_quote'] == q and not row.get('budget_anomaly') for row in rows), 'Budget receipt differs')
    if state['valid']:
        require(check(state['raw'], schema, expected) == state['plan'] and state['threshold'] == state['plan']['threshold']
                and state['response_id'] == rows[-1]['response_id'], 'Threshold decision changed')
    else:
        default = schema['properties']['threshold']['enum'][0] if arm == 'feedback' else '0.50'
        require(state['threshold'] == default, 'Fallback threshold differs')
    known = [row for row in rows if row['status'] == 'response']
    return {'arm': arm, 'threshold': state['threshold'], 'valid': state['valid'], 'decision_sha256': sha(p),
            'responses': [r['response_id'] for r in known], 'usage_usd': float(spend(known, False)),
            'budget_usd': float(spend(rows)), 'holds': len(rows)-len(known)}


def evaluate():
    c = frozen()
    records = {}
    for case in c['cases']:
        p = BASE / 'cv' / f"{case['id']}.json"
        repeats = read(p)
        require(len(repeats) == 2 and all(r['scores'] == score_curve(np.asarray(r['target']), np.asarray(r['probability']))
                                        for r in repeats), 'CV evidence changed')
        records[case['id']] = {'cv_sha256': sha(p), 'arms': [audit(c, case, repeats, arm) for arm in c['arms']]}
    flat = [r for pair in records.values() for r in pair['arms']]
    responses = [rid for row in flat for rid in row['responses']]
    require(len(set(responses)) == len(responses), 'Duplicate API response')
    lock = BASE / 'test_lock.json'
    identity = {'contract_sha256': sha(BASE / 'contract.json'), 'selections': records}
    if lock.exists():
        require(read(lock) == identity, 'Locked thresholds changed')
    else:
        write_json_atomic(lock, identity)
    pairs = []
    for case in c['cases']:
        X, y, groups, _ = load_data(case['dataset'])
        split = create_splits(X, y, groups, case['seed'])
        require(split_fingerprint(split) == case['split_sha256'], 'Heldout split changed')
        config = decode_config(next(a['config'] for a in case['catalogue'] if a['id'] == c['shared_estimator']), get_registry())
        p = BASE / 'test' / f"{case['id']}.json"
        dev, test = split['dev_indices'], split['test_indices']
        if not p.exists():
            prediction = probabilities(config, X, y, dev, test)
            write_json_atomic(p, {'lock_sha256': sha(lock), 'target': y.iloc[test].tolist(), 'probability': prediction.tolist()})
        receipt = read(p)
        require(receipt['lock_sha256'] == sha(lock) and receipt['target'] == y.iloc[test].tolist(), 'Test receipt changed')
        curve = score_curve(np.asarray(receipt['target']), np.asarray(receipt['probability']))
        thresholds = {r['arm']: r['threshold'] for r in records[case['id']]['arms']}
        pair = {'case': case['id'], 'dataset': case['dataset'], 'seed': case['seed'], 'thresholds': thresholds,
                'default_f1': curve['0.50']['macro_f1'], **{a: curve[t]['macro_f1'] for a, t in thresholds.items()}}
        pairs.append({**pair, 'delta': pair['feedback'] - pair['blind']})
    by_dataset = {d: mean(x['delta'] for x in pairs if x['dataset'] == d) for d in DATASETS}
    delta = mean(by_dataset.values())
    changed = sum(p['thresholds']['feedback'] != p['thresholds']['blind'] for p in pairs)
    valid = sum(r['valid'] for r in flat)
    summary = {'pairs': pairs, 'by_dataset': by_dataset, 'mean_delta': delta,
               'score_gate': delta >= .002 and sum(value > 1e-12 for value in by_dataset.values()) >= 2,
               'trace_gate': changed >= 4 and valid == len(flat), 'changed_thresholds': changed, 'valid': valid,
               'responses': len(responses), 'holds': sum(r['holds'] for r in flat), 'usage_usd': sum(r['usage_usd'] for r in flat),
               'budget_usd': sum(r['budget_usd'] for r in flat), 'test_lock_sha256': sha(lock)}
    write_json_atomic(BASE / 'results.json', summary)
    print(json.dumps(summary, indent=2), flush=True)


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
            with ProcessPoolExecutor(max_workers=3) as pool:
                list(pool.map(run_case, frozen()['cases']))
