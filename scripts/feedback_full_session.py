"""Prospective paired 24-trial search with a final decision-threshold action."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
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
from scipy.special import expit
from sklearn.metrics import confusion_matrix, f1_score
from threadpoolctl import threadpool_limits

from scripts import feedback_adaptive_search as search
from scripts import feedback_allocation_study as base
from scripts import feedback_racing_replicated as plans
from scripts import feedback_threshold as threshold
from scripts.attainable_target_gate import verify_hashes
from scripts.grounded_groups import data_profile
from scripts.grounded_runtime.budget import amount, spend
from scripts.grounded_suite import read, require, sha
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.selection_v2.guard import quote
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits
from src.llm.client import LLMOutputError
from src.llm.integrity import decode_config
from src.pipeline_builder import build_pipeline
from src.proposer import ProposerBudgetExhausted, ProposerFatalError
from src.registry import get_registry
from src.storage import write_json_atomic
from src.versioning import source_sha256


ROOT = base.ROOT
BASE = ROOT / 'artifacts/feedback_full_session'
DATASETS = ('polish', 'ai4i', 'maternal')
SEEDS = (42, 137, 2026)
STAGES = ('search_after_8', 'search_after_16', 'threshold')
SCREEN = ('primary', '731')


def load_data(name):
    with ZipFile(BASE / 'sources' / f'{name}.zip') as archive:
        if name == 'polish':
            filename, = [n for n in archive.namelist() if Path(n).name == '1year.arff']
            rows, _ = arff.loadarff(StringIO(archive.read(filename).decode('utf-8-sig')))
            frame = pd.DataFrame(rows)
            labels = frame.pop('class').astype(int)
        elif name == 'ai4i':
            with archive.open('ai4i2020.csv') as source:
                raw = pd.read_csv(source)
            frame = raw[['Air temperature [K]', 'Process temperature [K]', 'Rotational speed [rpm]',
                         'Torque [Nm]', 'Tool wear [min]']].copy()
            frame['Type'] = raw['Type'].map({'L': 0, 'M': 1, 'H': 2})
            labels = raw['Machine failure']
            unique = ~frame.duplicated()
            frame, labels = frame.loc[unique], labels.loc[unique]
        elif name == 'maternal':
            with archive.open('Maternal Health Risk Data Set.csv') as source:
                frame = pd.read_csv(source)
            risk = frame.pop('RiskLevel').str.strip().str.lower()
            require(set(risk) <= {'high risk', 'mid risk', 'low risk'}, 'Unexpected maternal labels')
            labels = risk.eq('high risk').astype(int)
        else:
            raise ValueError('Unknown dataset')
    require(set(labels) == {0, 1}, 'Expected binary labels')
    frame = frame.astype(float)
    require(not np.isinf(frame.to_numpy()).any(), 'Infinite data values')
    sample = np.sort(np.random.default_rng(741).choice(len(frame), min(3000, len(frame)), replace=False))
    ids = frame.index.to_numpy()[sample]
    X, y = frame.iloc[sample].reset_index(drop=True), labels.iloc[sample].reset_index(drop=True)
    # AI4I includes a simulated random walk. Keep adjacent source blocks intact.
    groups = ids // 100 if name == 'ai4i' else X.groupby(list(X.columns), sort=False, dropna=False).ngroup().to_numpy()
    return X, y, groups, ids


def development(dataset, seed):
    with patch.object(base, 'load_data', load_data):
        return base.bundle(dataset, seed)


def prepare():
    path = BASE / 'contract.json'
    require(not path.exists(), 'Study already frozen')
    selected = read(ROOT / 'configs/selected_llm_holdout_v1.json')
    policy = read(ROOT / 'configs/grounded_cost_policy_v4.json')
    cases = []
    for dataset in DATASETS:
        for seed in SEEDS:
            X, y, folds, split, ids = development(dataset, seed)
            metadata = base.make_dataset_summary(dataset, X, y, list(X.columns), [])
            profile = data_profile({'n_features': X.shape[1], 'minority_fraction': float(y.value_counts(normalize=True).min()),
                                    'missing_fraction': float(X.isna().to_numpy().mean()), 'has_categorical': False})
            catalogue = base.catalogue(dataset, seed, metadata)
            require(len({a['family'] for a in catalogue[:8]}) == 8 and len(catalogue) >= 32,
                    'Insufficient unique configuration coverage')
            cases.append({'id': f'{dataset}_{seed}', 'dataset': dataset, 'seed': seed,
                          'metadata': metadata, 'catalogue': catalogue,
                          'cap_usd': policy['groups'][f'maximize__{profile}']['cap_usd'], 'group': f'maximize__{profile}',
                          'split_sha256': split_fingerprint(split), 'folds_sha256': split_fingerprint(folds),
                          'sample_sha256': sha256(ids.tobytes()).hexdigest()})
    files = [Path(__file__), Path(base.__file__), Path(search.__file__), Path(plans.__file__), Path(threshold.__file__),
             *[ROOT / p for p in ('configs/experiment_space.json', 'configs/selected_llm_holdout_v1.json',
                                  'configs/grounded_cost_policy_v4.json', 'uv.lock', 'scripts/selection_v2/guard.py',
                                  'scripts/selection_v2/client.py', 'scripts/action_changes_v2.py')],
             *[BASE / 'sources' / f'{d}.zip' for d in DATASETS]]
    c = {'date': '2026-12-04', 'cases': cases, 'arms': list(base.ARMS), 'model': selected['model'],
         'profile': selected['input_profile'], 'output_tokens': 1400, 'attempts_per_stage': 2,
         'trials': 24, 'thresholds': list(threshold.THRESHOLDS), 'threshold_max_gap': .002,
         'score_gate': 'mean paired test macro-F1 gain >= .002 and positive mean on >=2 datasets',
         'trace_gate': 'all 18 threshold choices supported by accepted responses and >=6 paired decisions differ',
         'decision_difference': 'different thresholds or different selected configurations',
         'secondary_comparisons': ['both configurations at threshold .50', 'both configurations with deterministic CV threshold'],
         'split_policy': 'grouped outer five-way split, first fold test, grouped inner CV, held out until all decisions locked',
         'versions': {p: base.version(p) for p in ('numpy', 'pandas', 'scipy', 'scikit-learn', 'tiktoken', 'openai')},
         'runner_sha256': source_sha256(), 'files': {str(p.relative_to(ROOT)): sha(p) for p in files}}
    write_json_atomic(path, c)
    print('Frozen', len(cases), 'pairs, API ceiling', sum(amount(x['cap_usd']) * 2 for x in cases), flush=True)


def frozen():
    c = read(BASE / 'contract.json')
    verify_hashes(ROOT, c['files'])
    require(c['runner_sha256'] == source_sha256(), 'Core source changed')
    require(all(base.version(p) == v for p, v in c['versions'].items()), 'Runtime changed')
    return c


def stage_paths(folder, stage):
    return folder / f'{stage}.json', folder / f'{stage}.jsonl'


def stage_config(c, case, folder, stage):
    prior = [stage_paths(folder, name)[1] for name in STAGES[:STAGES.index(stage)]]
    return {'model': c['model'], 'max_output_tokens': c['output_tokens'], 'api_timeout_seconds': 60,
            'stage_cap_usd': case['cap_usd'], 'shared_cap_usd': case['cap_usd'],
            'max_stage_api_attempts': c['attempts_per_stage'],
            'prior_ledgers': [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p)} for p in prior]}


def decide(c, case, folder, stage, messages, schema, check, fallback, audit=False):
    path, ledger = stage_paths(folder, stage)
    config = stage_config(c, case, folder, stage)
    reservation = quote(messages, schema, config, c['profile'])
    if not path.exists():
        require(not audit and not ledger.exists(), 'Inspect unfinished request before continuing')
        ledger.touch(exist_ok=False)
        state = {'messages': messages, 'schema': schema, 'attempts': [], 'accepted': None, 'selected': fallback}
        client = RequestBudgetClient(ROOT, config, ledger, case['id'], profile=c['profile'], case_cap=case['cap_usd'])
        for _ in range(c['attempts_per_stage']):
            attempt = {}
            try:
                reply = client.chat(messages, response_schema=schema)
                attempt.update(raw=reply.text, response_id=reply.response_id)
                chosen, verified = check(reply.text)
                state.update(accepted=verified, selected=chosen)
            except (LLMOutputError, ProposerBudgetExhausted, ProposerFatalError, ValueError) as exc:
                attempt['error'] = type(exc).__name__
            state['attempts'].append(attempt)
            rows = read_rows(ledger)
            if state['accepted'] is not None or not rows or rows[-1]['status'] != 'response' or rows[-1].get('budget_anomaly'):
                break
        state['ledger_sha256'] = sha(ledger)
        write_json_atomic(path, state)
    state = read(path)
    rows = read_rows(ledger)
    require(state['messages'] == messages and state['schema'] == schema, 'Prompt differs')
    require(sha(ledger) == state['ledger_sha256'] and len(rows) <= c['attempts_per_stage'], 'Request count differs')
    require(all(r['request_quote'] == reservation and not r.get('budget_anomaly') for r in rows), 'Request receipt differs')
    if state['accepted'] is not None:
        final = state['attempts'][-1]
        choice, verification = check(final['raw'])
        require(rows[-1]['response_id'] == final['response_id'] and choice == state['selected'] and
                verification == state['accepted'], 'Accepted decision differs')
    else:
        require(state['selected'] == fallback, 'Fallback differs')
    return state


@threadpool_limits.wrap(limits=1)
def fit(config, X, y, train, validation, *, scores=False):
    pipeline = build_pipeline(config, list(X.columns), [], random_state=config.seed)
    pipeline.fit(X.iloc[train], y.iloc[train])
    frame = X.iloc[validation]
    if not scores:
        return pipeline.predict(frame)
    if config.model_id == 'svc':
        return expit(pipeline.decision_function(frame))
    return pipeline.predict_proba(frame)[:, 1]


def cv_measure(case, action, tag, folds, X, y, audit):
    path = BASE / 'cv_search' / case['id'] / action['id'] / f'{tag}.json'
    if not path.exists():
        require(not audit, 'Missing CV receipt')
        config = decode_config(action['config'], get_registry())
        matrices = [confusion_matrix(y.iloc[va], fit(config, X, y, tr, va), labels=[0, 1]).tolist() for tr, va in folds]
        write_json_atomic(path, {'config': action['config'], 'matrices': matrices})
    receipt = read(path)
    require(receipt['config'] == action['config'] and len(receipt['matrices']) == len(folds), 'CV identity differs')
    f1_values = []
    for (_, va), cm in zip(folds, receipt['matrices']):
        require(np.asarray(cm).sum() == len(va) and [sum(row) for row in cm] == np.bincount(y.iloc[va], minlength=2).tolist(),
                'CV label counts differ')
        expected, predicted = [], []
        for i in range(2):
            for j in range(2):
                expected.extend([i] * cm[i][j])
                predicted.extend([j] * cm[i][j])
        f1_values.append(float(f1_score(expected, predicted, average='macro')))
    return mean(f1_values), sha(path)


def configuration_search(c, case, arm, folder, X, y, folds, audit):
    scores, receipts, rounds = {}, {}, []
    search_plans = 0
    previous = None
    for round_index in range(3):
        if round_index == 0:
            actions = counterfactual = case['catalogue'][:8]
            anchor = None
        else:
            messages, schema = search.request(case, scores, arm, previous)

            def verify(raw):
                plan = plans.checked_plan(raw, schema, scores, arm)
                return plan['action_id'], plan

            decision = decide(c, case, folder, STAGES[round_index - 1], messages, schema, verify, None, audit)
            previous, anchor = decision['accepted'], decision['selected']
            search_plans += previous is not None
            actions = search.rank_remaining(case, scores, arm, anchor)
            counterfactual = search.rank_remaining(case, scores, 'blind', anchor)
        rounds.append({'anchor': anchor, 'executed': [a['id'] for a in actions],
                       'without_scores': [a['id'] for a in counterfactual]})
        for a in actions:
            measures = [cv_measure(case, a, tag, folds[tag], X, y, audit) for tag in SCREEN]
            scores[a['id']] = [score for score, _ in measures]
            receipts[a['id']] = [digest for _, digest in measures]
    require(len(scores) == c['trials'], 'Configuration budget differs')
    candidates = sorted(scores, key=lambda aid: mean(scores[aid]), reverse=True)[:3]
    by_id = {a['id']: a for a in case['catalogue']}
    finals = {aid: cv_measure(case, by_id[aid], '991', folds['991'], X, y, audit) for aid in candidates}
    winner = max(candidates, key=lambda aid: mean([*scores[aid], finals[aid][0]]))
    result = {'winner': winner, 'rounds': rounds, 'scores': scores, 'receipts': receipts,
              'finalists': {aid: list(r) for aid, r in finals.items()}, 'valid_search_plans': search_plans}
    path = folder / 'search_lock.json'
    if path.exists():
        require(read(path) == result, 'Locked model selection differs')
    else:
        require(not audit, 'Missing model selection lock')
        write_json_atomic(path, result)
    return by_id[winner], result


def calibrate(c, case, arm, folder, winner, X, y, folds, audit):
    path = folder / 'oof.json'
    if not path.exists():
        require(not audit, 'Missing threshold calibration data')
        config = decode_config(winner['config'], get_registry())
        probabilities = []
        for tag in SCREEN:
            values = np.full(len(y), np.nan)
            for tr, va in folds[tag]:
                values[va] = fit(config, X, y, tr, va, scores=True)
            probabilities.append(values.tolist())
        write_json_atomic(path, {'winner': winner, 'probabilities': probabilities})
    oof = read(path)
    require(oof['winner'] == winner, 'Threshold model differs')
    values = np.asarray(oof['probabilities'])
    require(values.shape == (2, len(y)) and np.isfinite(values).all() and ((0 <= values) & (values <= 1)).all(),
            'Missing or invalid OOF predictions')
    curves = [{'scores': threshold.score_curve(y, probability)} for probability in values]
    messages, schema, expected = threshold.prompt(case, curves, arm)
    payload = json.loads(messages[1]['content'])
    payload['estimator'] = winner['family']
    payload['score_type'] = 'logistic_transform_of_margin' if winner['family'] == 'svc' else 'positive_class_probability'
    messages[1]['content'] = json.dumps(payload, separators=(',', ':'))
    messages[0]['content'] = ('Select a decision score cutoff for macro-F1. Use the eligible list. '
                              'State a short reason using observations if supplied. Copy comparison_to_default '
                              'or use unknown when observations are hidden. CV observations do not imply test outcomes.')

    def verify(raw):
        decision = threshold.check(raw, schema, expected)
        return decision['threshold'], decision

    canonical = max(c['thresholds'], key=lambda t: min(curve['scores'][t]['macro_f1'] for curve in curves))
    decision = decide(c, case, folder, 'threshold', messages, schema, verify,
                      canonical if arm == 'feedback' else '0.50', audit)
    return decision, canonical, sha(path)


def session(c, case, arm, X, y, folds, audit):
    folder = BASE / 'sessions' / case['id'] / arm
    folder.mkdir(parents=True, exist_ok=True)
    winner, state = configuration_search(c, case, arm, folder, X, y, folds, audit)
    decision, canonical, oof = calibrate(c, case, arm, folder, winner, X, y, folds, audit)
    rows = [r for stage in STAGES for r in read_rows(stage_paths(folder, stage)[1])]
    require(spend(rows) <= amount(case['cap_usd']), 'Session cost exceeds cap')
    known = [r for r in rows if r['status'] == 'response']
    result = {'case': case['id'], 'arm': arm, 'winner': winner, 'threshold': decision['selected'], 'cv_threshold': canonical,
              'threshold_valid': decision['accepted'] is not None, 'valid_search_plans': state['valid_search_plans'],
              'search_changed': any(set(r['executed']) != set(r['without_scores']) for r in state['rounds']),
              'oof_sha256': oof, 'search_lock_sha256': sha(folder / 'search_lock.json'),
              'decision_sha256': {s: sha(stage_paths(folder, s)[0]) for s in STAGES},
              'usage_usd': str(spend(known, False)), 'budget_usd': str(spend(rows)), 'requests': len(rows),
              'responses': [r['response_id'] for r in known], 'holds': len(rows) - len(known)}
    path = folder / 'complete.json'
    if path.exists():
        require(read(path) == result, 'Completed session differs on replay')
    else:
        require(not audit, 'Missing completed session')
        write_json_atomic(path, result)
    return result


def get_development(case):
    X, y, folds, split, ids = development(case['dataset'], case['seed'])
    require(split_fingerprint(split) == case['split_sha256'] and split_fingerprint(folds) == case['folds_sha256'] and
            sha256(ids.tobytes()).hexdigest() == case['sample_sha256'], 'Frozen data or split changed')
    return X, y, folds


def run_case(case):
    c = frozen()
    X, y, folds = get_development(case)
    for arm in c['arms']:
        result = session(c, case, arm, X, y, folds, False)
        print(case['id'], arm, '24/24', result['winner']['id'], result['threshold'], result['budget_usd'], flush=True)


def evaluate():
    c = frozen()
    all_records = {}
    for case in c['cases']:
        X, y, folds = get_development(case)
        all_records[case['id']] = {arm: session(c, case, arm, X, y, folds, True) for arm in c['arms']}
    flat = [r for records in all_records.values() for r in records.values()]
    ids = [rid for r in flat for rid in r['responses']]
    require(len(ids) == len(set(ids)), 'A response is reused')
    lock = BASE / 'test_lock.json'
    identity = {'contract_sha256': sha(BASE / 'contract.json'), 'selections': all_records}
    if lock.exists():
        require(read(lock) == identity, 'Selections changed after test lock')
    else:
        write_json_atomic(lock, identity)
    locked = sha(lock)
    pairs = []
    for case in c['cases']:
        X, y, groups, _ = load_data(case['dataset'])
        split = create_splits(X, y, groups, case['seed'])
        require(split_fingerprint(split) == case['split_sha256'], 'Test split differs')
        dev, test = split['dev_indices'], split['test_indices']
        records = all_records[case['id']]
        by_arm = {}
        for arm, record in records.items():
            path = BASE / 'test' / case['id'] / f'{arm}.json'
            if not path.exists():
                same_winner = arm == 'blind' and record['winner'] == records['feedback']['winner']
                if same_winner:
                    values = read(path.with_name('feedback.json'))['scores']
                else:
                    config = decode_config(record['winner']['config'], get_registry())
                    values = fit(config, X, y, dev, test, scores=True).tolist()
                write_json_atomic(path, {'test_lock_sha256': locked, 'target': y.iloc[test].tolist(), 'scores': values})
            test_record = read(path)
            require(test_record['test_lock_sha256'] == locked and test_record['target'] == y.iloc[test].tolist(), 'Test receipt differs')
            values = np.asarray(test_record['scores'])
            require(values.shape == (len(test),) and np.isfinite(values).all(), 'Test predictions differ')
            curve = threshold.score_curve(y.iloc[test], values)
            by_arm[arm] = {'model': record['winner']['id'], 'threshold': record['threshold'],
                           'test_macro_f1': curve[record['threshold']]['macro_f1'],
                           'at_default': curve['0.50']['macro_f1'], 'at_cv_threshold': curve[record['cv_threshold']]['macro_f1'],
                           'cv_threshold': record['cv_threshold'], 'test_samples': len(test), 'test_sha256': sha(path)}
        f, b = by_arm['feedback'], by_arm['blind']
        pairs.append({'case': case['id'], 'dataset': case['dataset'], 'seed': case['seed'], **by_arm,
                      'delta': f['test_macro_f1'] - b['test_macro_f1'], 'default_delta': f['at_default'] - b['at_default'],
                      'cv_threshold_delta': f['at_cv_threshold'] - b['at_cv_threshold']})
    by_dataset = {d: mean(r['delta'] for r in pairs if r['dataset'] == d) for d in DATASETS}
    delta = mean(by_dataset.values())
    different = sum(any(r['feedback'][field] != r['blind'][field] for field in ('model', 'threshold')) for r in pairs)
    valid = sum(r['threshold_valid'] for r in flat)
    result = {'pairs': pairs, 'by_dataset': by_dataset, 'mean_delta': delta,
              'score_gate': delta >= .002 and sum(v > 1e-12 for v in by_dataset.values()) >= 2,
              'trace_gate': valid == len(flat) and different >= 6, 'different_pairs': different,
              'valid_threshold_plans': valid, 'valid_search_plans': sum(r['valid_search_plans'] for r in flat),
              'feedback_search_changes': sum(r['search_changed'] for r in flat if r['arm'] == 'feedback'),
              'requests': sum(r['requests'] for r in flat), 'holds': sum(r['holds'] for r in flat),
              'usage_usd': str(sum(amount(r['usage_usd']) for r in flat)),
              'budget_usd': str(sum(amount(r['budget_usd']) for r in flat)), 'test_lock_sha256': locked}
    write_json_atomic(BASE / 'results.json', result)
    print(json.dumps({k: v for k, v in result.items() if k != 'pairs'}, indent=2), flush=True)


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
                list(pool.map(run_case, frozen()['cases']))
