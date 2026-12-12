"""Compare the shipped 079 feedback planner with the archived 082 feedback planner."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
from pathlib import Path
from statistics import mean

import numpy as np
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

from scripts import studio_comparison_protocol as old_protocol
from scripts import studio_five_methods as old
from scripts import study_nominated_finalist as candidate
from scripts.grounded_suite import read, require, sha
from scripts.attainable_target_gate import verify_hashes
from scripts.feedback_threshold_guard import lock
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import validate_cv_folds

ROOT = old_protocol.ROOT
OUT = ROOT / 'artifacts/studio_version_comparison'
TOLERANCE = 1e-12


def legacy_inputs(case):
    X, y, parts, _ = candidate.bundle(case)
    dev = np.sort(np.r_[parts['search'], parts['judge']])
    train = X.iloc[dev].reset_index(drop=True)
    labels = y.iloc[dev].reset_index(drop=True)
    groups = train.groupby(list(train.columns), sort=False, dropna=False).ngroup().to_numpy()
    folds = []
    for seed in (case['seed'], 731, 991):
        cv = list(StratifiedGroupKFold(3, shuffle=True, random_state=seed).split(train, labels, groups))
        validate_cv_folds(cv, len(dev), labels.to_numpy(), groups)
        folds.append(cv)
    meta = old.studio.base.make_dataset_summary(case['name'], train, labels, list(train.columns), [])
    min_train = min(len(tr) for repeat in folds for tr, _ in repeat)
    actions = [item for item in old.studio.base.catalogue(case['name'], case['seed'], meta)
               if item['config']['hyperparameters'].get('n_neighbors', 1) <= min_train]
    require(len(actions) == 40 and actions == case['actions'][:40], 'Legacy catalogue mismatch')
    identity = dict(id=case['id'], dev=split_fingerprint(dev), test=split_fingerprint(parts['test']),
                    folds=split_fingerprint(folds), actions=split_fingerprint(actions), cap=case['cap_usd'])
    return train, labels, folds, actions, identity


def freeze(cases):
    archived_lock = read(candidate.OUT / 'selection_lock.json')
    require(archived_lock['protocol'] == sha(candidate.OUT / 'protocol.json'), '082 lock mismatch')
    verify_hashes(candidate.OUT, archived_lock['files'])
    paths = [Path(__file__), old_protocol.OUT / 'protocol.json',
             *(candidate.OUT / f for f in ('protocol.json', 'selection_lock.json', 'results.json', 'audit.json')),
             *(candidate.OUT / c['id'] / 'test_predictions.json' for c in cases)]
    lock(OUT / 'protocol.json', dict(
        cases=[legacy_inputs(c)[-1] for c in cases],
        versions=['079_product_feedback', '082_nomination_feedback'], model=old.studio.POLICY['model'],
        trials=24, min_mean_gain=.002, min_positive_datasets=2,
        gate='Require nine complete within-cap sessions per version, more paired wins than losses, '
             'mean 082 minus 079 >= min_mean_gain and at least min_positive_datasets improving.',
        endpoint='Held-out macro-F1 at the actual product cutoff; mean fold within dataset then equal dataset weight. '
                 '079 CV cutoff on the same winner is a sensitivity check. Ties within 1e-12.',
        split='Same 082 outer test and full development rows for both. 079 uses full development for repeated '
              'grouped CV. 082 reserves judging rows from development. Same final refit rows.',
        disclosure='082 scores were public before this comparison. Reuse them unchanged. No test scores '
                   'for 079 before sealing its nine decisions. No replacement, reroll or retuning on these folds.',
        files={str(p.relative_to(ROOT)): sha(p) for p in paths}))


def run_case(case, frozen_case, phase):
    train, labels, folds, action_list, identity = legacy_inputs(case)
    require(identity == frozen_case, '079 inputs differ')
    actions = {a['id']: a for a in action_list}
    folder = OUT / case['id']
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / '.worker.lock').open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        def load_curve(aid):
            path = folder / 'cv' / f'{aid}.json'
            if not path.exists():
                require(phase != 'seal', 'Missing CV curve during replay')
                lock(path, old.studio.curve(actions[aid], train, labels, folds))
            return read(path)

        if phase == 'warmup':
            for aid in list(actions)[:8]:
                load_curve(aid)
        else:
            record = old.evaluate_arm(dict(id=case['id'], cap=case['cap_usd'], seed=case['seed'], actions=action_list),
                                      'feedback', folder, load_curve, phase == 'seal')
            receipts = [r for stage in old.archived.STAGES for r in old.read_rows(folder / f'{stage}.jsonl')]
            require(all(r['status'] == 'response' for r in receipts), 'Unresolved provider receipt; inspect before continuing')
            lock(folder / 'selection.json', record)
        print(case['id'], phase, flush=True)


def score(cases, protocol):
    seal = read(OUT / 'selection_lock.json')
    require(seal['protocol'] == sha(OUT / 'protocol.json'), 'Comparison protocol changed')
    verify_hashes(OUT, seal['files'])
    verify_hashes(candidate.OUT, read(candidate.OUT / 'selection_lock.json')['files'])
    archived = {r['case']: r['arms']['feedback'] for r in read(candidate.OUT / 'results.json')['rows']}
    rows = []
    for c in cases:
        X, y, parts, _ = candidate.bundle(c)
        dev = np.sort(np.r_[parts['search'], parts['judge']])
        test = parts['test']
        labels = y.iloc[test]
        def macro(probs, cutoff):
            return float(f1_score(labels, np.asarray(probs) >= cutoff, average='macro'))
        old_record = read(OUT / c['id'] / 'selection.json')
        action = next(a for a in c['actions'][:40] if a['id'] == old_record['winner'])
        config = candidate.base.decode_config(action['config'], candidate.base.get_registry())
        probs = old.studio.fit(config, X, y, dev, test, scores=True)
        lock(OUT / c['id'] / 'test_predictions.json', dict(indices=test.tolist(), labels=labels.tolist(),
                                                            winner=action['id'], probabilities=probs.tolist()))
        before = macro(probs, old_record['product_cutoff'])
        new_record = read(candidate.OUT / c['id'] / 'feedback' / 'selection.json')
        saved = read(candidate.OUT / c['id'] / 'test_predictions.json')
        require(saved['indices'] == test.tolist() and saved['labels'] == labels.tolist(), 'Test observations differ')
        winner = new_record['winner']
        after = macro(saved['probabilities'][winner['id']], winner['cutoff'])
        require(abs(after - archived[c['id']]['test']) <= TOLERANCE, '082 score differs from archive')
        complete = (old_record['stop'] == 'complete' and old_record['requests'] == 3 and
                    len(set(old_record['trial_ids'])) == len(set(new_record['trials'])) == 24 and
                    len(new_record['trace']) == 4 and all(t['valid'] for t in new_record['trace']) and
                    max(new_record['charged'], old_record['budget_usd']) <= c['cap_usd'])
        rows.append(dict(case=c['id'], dataset=c['name'], seed=c['seed'], old=before, new=after, delta=after-before,
                         old_cv_cutoff_score=macro(probs, old_record['cutoff']), complete=complete,
                         old_usage=old_record['usage_usd'], new_usage=new_record['usage'],
                         old_budget=old_record['budget_usd'], new_budget=new_record['charged'], cap=c['cap_usd']))
    means = {name: {key: mean(r[key] for r in rows if r['dataset'] == name) for key in ('old', 'new', 'delta')}
             for name in candidate.data.SOURCES}
    delta = mean(m['delta'] for m in means.values())
    wins = sum(r['delta'] > TOLERANCE for r in rows)
    losses = sum(r['delta'] < -TOLERANCE for r in rows)
    positive = sum(m['delta'] > TOLERANCE for m in means.values())
    complete = sum(r['complete'] for r in rows)
    gate = (complete == len(rows) == 9 and delta >= protocol['min_mean_gain'] and
            positive >= protocol['min_positive_datasets'] and wins > losses)
    summary = dict(means=means, mean_gain=delta, wins=wins, ties=len(rows)-wins-losses, losses=losses,
                   positive_datasets=positive, complete=complete, gate=gate)
    lock(OUT / 'results.json', dict(rows=rows, summary=summary, selection_sha=sha(OUT / 'selection_lock.json')))
    print(summary, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['freeze', 'warmup', 'search', 'seal', 'score'])
    parser.add_argument('--case')
    args = parser.parse_args()
    old_protocol.frozen()
    cases = candidate.frozen()['cases']
    if args.phase == 'freeze':
        return freeze(cases)
    protocol = read(OUT / 'protocol.json')
    verify_hashes(ROOT, protocol['files'])
    if args.phase == 'score':
        return score(cases, protocol)
    if args.case:
        require(args.phase in ('search', 'warmup'), 'Cannot seal a subset')
        cases = [c for c in cases if c['id'] == args.case]
        require(len(cases) == 1, 'Unknown case')
    if args.phase != 'seal':
        require(not (OUT / 'selection_lock.json').exists(), 'Selections sealed')
    identities = {c['id']: c for c in protocol['cases']}
    with ProcessPoolExecutor(max_workers=min(3, len(cases))) as pool:
        jobs = [pool.submit(run_case, c, identities[c['id']], args.phase) for c in cases]
        for job in jobs:
            job.result()
    if args.phase == 'seal':
        paths = [f for c in cases for f in (OUT / c['id']).rglob('*')
                 if f.suffix in ('.json', '.jsonl') and f.name != 'test_predictions.json']
        lock(OUT / 'selection_lock.json', dict(protocol=sha(OUT / 'protocol.json'),
                                               files={str(p.relative_to(OUT)): sha(p) for p in paths}))


if __name__ == '__main__':
    main()
