"""Paired check of the final threshold decision. Freeze all choices before test."""
import argparse
import fcntl
import json
from hashlib import sha256
from pathlib import Path
from statistics import mean
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.datasets import load_digits
from sklearn.metrics import f1_score

from scripts import feedback_allocation_study as base
from scripts import feedback_full_session as full
from scripts import feedback_threshold as old
from scripts.attainable_target_gate import verify_hashes
from scripts.grounded_groups import data_profile
from scripts.grounded_suite import read, require, sha
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits
from src.llm.integrity import decode_config
from src.registry import get_registry
from src.storage import write_json_atomic

ROOT = base.ROOT
OUT = ROOT / 'artifacts/feedback_threshold_guard'
TASKS = {'steel': 'Pastry', 'seeds': 'class 1', 'digits': 'digit 9'}
DEFAULT = '0.50'
ORIGINAL_PROMPT = old.prompt


def lock(path, content):
    if path.exists():
        require(read(path) == content, f'Changed frozen record {path}')
    else:
        write_json_atomic(path, content)


def data(name):
    if name == 'digits':
        X, labels = load_digits(as_frame=True, return_X_y=True)
        y = labels.eq(9)
    elif name == 'steel':
        with ZipFile(OUT / 'sources/steel.zip') as archive:
            names = archive.read('Faults27x7_var').decode().split()
            frame = pd.read_csv(archive.open('Faults.NNA'), sep=r'\s+', header=None, names=names)
        labels = frame.iloc[:, 27:]
        require(labels.shape[1] == 7 and labels.sum(axis=1).eq(1).all(), 'Invalid fault encoding')
        X, y = frame.iloc[:, :27], labels['Pastry']
    elif name == 'seeds':
        with ZipFile(OUT / 'sources/seeds.zip') as archive:
            frame = pd.read_csv(archive.open('seeds_dataset.txt'), sep=r'\s+', header=None)
        X, y = frame.iloc[:, :7].copy(), frame[7].eq(1)
        X.columns = ['area', 'perimeter', 'compactness', 'length', 'width', 'asymmetry', 'groove']
    else:
        raise ValueError(name)
    require(set(y) == {0, 1} and np.isfinite(X.to_numpy()).all(), 'Bad input')
    groups = X.groupby(list(X.columns), sort=False).ngroup().to_numpy()
    return X, y.astype(int), groups, np.arange(len(y))


def development(name, seed):
    with patch.object(base, 'load_data', data):
        return base.bundle(name, seed)


def both_f1(cells):
    tn, fp, fn, tp = cells.T
    total_error = fp + fn
    neg = np.divide(tn, 2 * tn + total_error, out=np.zeros(len(tn)), where=2 * tn + total_error > 0)
    pos = np.divide(tp, 2 * tp + total_error, out=np.zeros(len(tp)), where=2 * tp + total_error > 0)
    return neg + pos


def evidence(y, probability, groups, proposal):
    """Resample whole development groups, sharing every draw between thresholds."""
    y = np.asarray(y, dtype=int)
    group_count = int(groups.max()) + 1
    matrices = []
    for cutoff in (DEFAULT, proposal):
        cell = 2 * y + (probability >= float(cutoff))
        matrices.append(np.bincount(4 * groups + cell, minlength=4 * group_count).reshape(-1, 4))
    values = [row.sum(axis=0) for row in matrices]
    diff = values[1] - values[0]
    lower = 0.0
    if proposal != DEFAULT:
        rng = np.random.default_rng(223)
        packed = np.column_stack(matrices)
        deltas = []
        for _ in range(40):
            draws = rng.integers(0, group_count, size=(100, group_count))
            total = packed[draws].sum(axis=1)
            deltas.extend(both_f1(total[:, 4:]) - both_f1(total[:, :4]))
        lower = float(np.quantile(deltas, .05))
    labels = ('TN', 'FP', 'FN', 'TP')
    return {'default_counts': dict(zip(labels, values[0].tolist())),
            'proposed_counts': dict(zip(labels, values[1].tolist())),
            'changes': dict(zip(labels, diff.tolist())),
            'macro_f1_delta': float(np.diff(both_f1(np.stack(values)))[0]), 'bootstrap_q05': lower}


def guard(y, scores, groups, proposal):
    _, compact = np.unique(groups, return_inverse=True)
    require(proposal in old.THRESHOLDS and np.asarray(scores).shape == (2, len(y)), 'Invalid proposal or repeats')
    rows = [evidence(y, np.asarray(p), compact, proposal) for p in scores]
    use = all(r['bootstrap_q05'] > 0 for r in rows)
    chosen = proposal if use else DEFAULT
    explanation = [f"CV {i}, ngưỡng {proposal} so với 0.50: TP {r['changes']['TP']:+d}, "
                   f"FP {r['changes']['FP']:+d}, FN {r['changes']['FN']:+d}, "
                   f"TN {r['changes']['TN']:+d}, macro-F1 {r['macro_f1_delta']:+.6f}."
                   for i, r in enumerate(rows, 1)]
    return {'proposal': proposal, 'applied': chosen, 'evidence': rows, 'explanation': explanation}


def prepare():
    selected = read(ROOT / 'configs/selected_llm_holdout_v1.json')
    caps = read(ROOT / 'configs/grounded_cost_policy_v4.json')['groups']
    cases = []
    for name in TASKS:
        for seed in full.SEEDS:
            X, y, folds, split, _ = development(name, seed)
            meta = base.make_dataset_summary(name, X, y, list(X.columns), [])
            winner = next(a for a in base.catalogue(name, seed, meta) if a['id'] == 'random_forest_3')
            profile = data_profile({'n_features': X.shape[1], 'minority_fraction': float(y.value_counts(normalize=True).min()),
                                    'missing_fraction': 0., 'has_categorical': False})
            cases.append({'id': f'{name}_{seed}', 'dataset': name, 'seed': seed, 'metadata': meta,
                          'cap_usd': caps[f'maximize__{profile}']['cap_usd'], 'config': winner['config'],
                          'split_sha256': split_fingerprint(split), 'folds_sha256': split_fingerprint(folds)})
    files = [Path(__file__), Path(old.__file__), Path(base.__file__), Path(full.__file__), OUT/'sources/steel.zip',
             OUT/'sources/seeds.zip', ROOT/'configs/experiment_space.json', ROOT/'uv.lock',
             ROOT/'configs/selected_llm_holdout_v1.json', ROOT/'configs/grounded_cost_policy_v4.json']
    X, y, _, _ = data('digits')
    lock(OUT/'contract.json', {'date': '2026-12-04', 'tasks': TASKS, 'cases': cases, 'model': selected['model'],
         'profile': selected['input_profile'], 'output_tokens': 1200, 'max_attempts': 2,
         'files': {str(p.relative_to(ROOT)): sha(p) for p in files}, 'runner_sha256': full.source_sha256(),
         'digits_sha256': sha256(X.to_numpy().tobytes() + y.to_numpy().tobytes()).hexdigest(),
         'rule': 'retain proposed cutoff if group-bootstrap 5th percentile of paired macro-F1 gain vs 0.50 >0 on both OOF repeats, 4000 draws, RNG 223',
         'adopt_if': 'mean guarded minus original test macro-F1 >=0.002 and positive on >=2 of 3 dataset means, all nine original proposals valid',
         'scope': 'isolated threshold intervention on shared RF and one actual feedback decision per pair'})


def rf_prompt(case, repeats, arm):
    messages, schema, expected = ORIGINAL_PROMPT(case, repeats, arm)
    payload = json.loads(messages[1]['content'])
    payload['estimator'] = 'random_forest'
    messages[1]['content'] = json.dumps(payload, separators=(',', ':'))
    return messages, schema, expected


def calibrate(c, case, live):
    X, y, folds, split, _ = development(case['dataset'], case['seed'])
    require(split_fingerprint(split) == case['split_sha256'] and split_fingerprint(folds) == case['folds_sha256'], 'Split changed')
    groups = data(case['dataset'])[2][split['dev_indices']]
    config = decode_config(case['config'], get_registry())
    directory = OUT/'sessions'/case['id']
    oof = directory/'oof.json'
    if not oof.exists():
        probabilities = []
        for tag in full.SCREEN:
            p = np.full(len(y), np.nan)
            for tr, va in folds[tag]:
                p[va] = full.fit(config, X, y, tr, va, scores=True)
            require(np.isfinite(p).all(), 'Incomplete CV')
            probabilities.append(p.tolist())
        lock(oof, {'scores': probabilities, 'target': y.tolist(), 'groups': groups.tolist()})
    values = read(oof)
    require(values['target'] == y.tolist() and values['groups'] == groups.tolist(), 'Incorrect OOF order')
    curves = [{'scores': old.score_curve(y, np.asarray(p))} for p in values['scores']]
    with patch.multiple(old, BASE=OUT, prompt=rf_prompt):
        if live:
            old.choose(c, case, curves, 'feedback')
        receipt = old.audit(c, case, curves, 'feedback')
    result = guard(y, values['scores'], groups, receipt['threshold'])
    lock(directory/'decision.json', {**result, 'oof_sha256': sha(oof), 'api': receipt})
    return sha(directory/'decision.json')


def score(y, p, decision):
    return float(f1_score(y, np.asarray(p) >= float(decision), labels=[0, 1], average='macro'))


def evaluate(c):
    locked = read(OUT/'test_lock.json')
    require(locked['contract'] == sha(OUT/'contract.json'), 'Contract changed')
    for case in c['cases']:
        require(locked['decisions'][case['id']] == calibrate(c, case, False), 'Decision changed')
    rows = []
    for case in c['cases']:
        name, seed = case['dataset'], case['seed']
        X, y, groups, _ = data(name)
        split = create_splits(X, y, groups, seed)
        tr, te = split['dev_indices'], split['test_indices']
        path = OUT/'test'/f"{case['id']}.json"
        if not path.exists():
            p = full.fit(decode_config(case['config'], get_registry()), X, y, tr, te, scores=True)
            lock(path, {'lock': sha(OUT/'test_lock.json'), 'scores': p.tolist(), 'y': y.iloc[te].tolist()})
        sample = read(path)
        require(sample['lock'] == sha(OUT/'test_lock.json') and sample['y'] == y.iloc[te].tolist(), 'Test mismatch')
        choice = read(OUT/'sessions'/case['id']/'decision.json')
        scores = {k: score(sample['y'], sample['scores'], t) for k, t in
                  [('old', choice['proposal']), ('guard', choice['applied']), ('default', DEFAULT)]}
        rows.append({'case': case['id'], 'dataset': name, 'test_n': len(te), 'positive': sum(sample['y']),
                     'proposal': choice['proposal'], 'applied': choice['applied'], **scores,
                     'delta': scores['guard'] - scores['old'], 'api': choice['api'], 'test_sha256': sha(path)})
    by_dataset = {name: mean(r['delta'] for r in rows if r['dataset'] == name) for name in TASKS}
    gain = mean(by_dataset.values())
    summary = {'pairs': rows, 'dataset_delta': by_dataset, 'mean_delta': gain,
               'adopt': gain >= .002 and sum(d > 1e-12 for d in by_dataset.values()) >= 2 and all(r['api']['valid'] for r in rows)}
    lock(OUT/'results.json', summary)
    print(by_dataset, gain, 'adopt', summary['adopt'], flush=True)


def replay_ai4i():
    case = 'ai4i_42'
    folder = full.BASE/'sessions'/case/'feedback'
    X, y, groups, _ = full.load_data('ai4i')
    split = create_splits(X, y, groups, 42)
    dev = split['dev_indices']
    complete = read(folder/'complete.json')
    require(complete['oof_sha256'] == sha(folder/'oof.json') and
            complete['decision_sha256']['threshold'] == sha(folder/'threshold.json'), 'Historical decision changed')
    old_threshold = read(folder/'threshold.json')['selected']
    decision = guard(y.iloc[dev], read(folder/'oof.json')['probabilities'], groups[dev], old_threshold)
    sample = read(full.BASE/'test'/case/'feedback.json')
    require(sample['test_lock_sha256'] == sha(full.BASE/'test_lock.json') and sample['target'] == y.iloc[split['test_indices']].tolist(), 'Historical test changed')
    lock(OUT/'ai4i_replay.json', {**decision, 'original_f1': score(sample['target'], sample['scores'], old_threshold),
                                  'guarded_f1': score(sample['target'], sample['scores'], decision['applied'])})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['prepare', 'run', 'evaluate', 'ai4i'])
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT/'.lock').open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == 'prepare':
            prepare()
        elif args.stage == 'ai4i':
            replay_ai4i()
        else:
            c = read(OUT/'contract.json')
            verify_hashes(ROOT, c['files'])
            X, y, _, _ = data('digits')
            require(full.source_sha256() == c['runner_sha256'] and
                    sha256(X.to_numpy().tobytes() + y.to_numpy().tobytes()).hexdigest() == c['digits_sha256'], 'Runtime or data changed')
            if args.stage == 'evaluate':
                evaluate(c)
            else:
                require(args.live, 'Use --live for threshold proposals')
                decisions = {case['id']: calibrate(c, case, True) for case in c['cases']}
                lock(OUT/'test_lock.json', {'contract': sha(OUT/'contract.json'), 'decisions': decisions})
