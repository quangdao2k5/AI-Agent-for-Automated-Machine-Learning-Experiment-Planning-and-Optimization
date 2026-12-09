"""Prospective protocol for the five planners on new binary classification data."""
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from scripts import studio_engine as studio
from scripts.attainable_target_gate import verify_hashes
from scripts.grounded_suite import read, require, sha
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits, validate_cv_folds
from src.storage import write_json_atomic
from src.versioning import source_sha256

ROOT = studio.ROOT
OUT = ROOT / 'artifacts/studio_five_methods'
SOURCES = {
    'mammographic': (161, 'mammographic+mass', 'mammographic_masses.data'),
    'ilpd': (225, 'ilpd+indian+liver+patient+dataset', 'Indian Liver Patient Dataset (ILPD).csv'),
    'chess': (22, 'chess+king+rook+vs+king+pawn', 'kr-vs-kp.data'),
}
SEEDS = (42, 137, 2026)
ARMS = ('random', 'tpe', 'rule', 'blind', 'feedback')
OBJECTIVE = studio.goal(dict(metric='macro_f1', mode='maximize'))


def dataset(name):
    with ZipFile(OUT / 'sources' / f'{name}.zip') as archive, archive.open(SOURCES[name][2]) as member:
        frame = pd.read_csv(member, header=None, na_values=['?'], dtype=str)
    labels = frame.pop(frame.columns[-1])
    if name == 'mammographic':
        # Column 0 is the reader's prior BI-RADS assessment.
        X = frame.iloc[:, 1:].astype(float)
        y = labels.map({'1': 1, '0': 0})
    elif name == 'ilpd':
        X = frame.drop(columns=[1]).astype(float)
        y = labels.map({'1': 1, '2': 0})
    else:
        columns = {}
        for col in frame:
            alphabet = {12: ('g','l'), 14: ('b','n','w'), 35: ('n','t')}.get(col, ('f','t'))
            require(frame[col].isin(alphabet).all(), 'Unexpected board feature')
            for value in alphabet[1:]:
                columns[f'board_{col}_{value}'] = frame[col].eq(value).astype(float)
        X = pd.DataFrame(columns)
        y = labels.map({'won': 1, 'nowin': 0})
    require(y.notna().all() and set(y) == {0, 1}, 'Unexpected outcome')
    X.columns = X.columns.map(str)
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    return X, y, groups


def partitions(name, seed):
    X, y, groups = dataset(name)
    split = create_splits(X, y, groups, seed)
    dev = split['dev_indices']
    train, labels = X.iloc[dev].reset_index(drop=True), y.iloc[dev].reset_index(drop=True)
    folds = [split['cv_folds']]
    for repeat in (731, 991):
        cv = list(StratifiedGroupKFold(3, shuffle=True, random_state=repeat).split(train, labels, groups[dev]))
        validate_cv_folds(cv, len(dev), labels.to_numpy(), groups[dev])
        folds.append(cv)
    return train, labels, folds, split


def case_spec(name, seed):
    X, y, folds, split = partitions(name, seed)
    meta = studio.base.make_dataset_summary(name, X, y, list(X.columns), [])
    profile = studio.data_profile(dict(n_features=X.shape[1], minority_fraction=float(y.value_counts(normalize=True).min()),
                                       missing_fraction=float(X.isna().to_numpy().mean()), has_categorical=False))
    group = studio.group_key(profile, OBJECTIVE, 0.)
    min_train = min(len(tr) for repeat in folds for tr, _ in repeat)
    actions = [a for a in studio.base.catalogue(name, seed, meta)
               if a['config']['hyperparameters'].get('n_neighbors', 1) <= min_train]
    require(len(actions) >= 24 and len({a['family'] for a in actions[:8]}) == 8, 'Insufficient catalogue')
    return dict(id=f'{name}_{seed}', dataset=name, seed=seed, actions=actions,
                dev_rows=len(X), test_rows=len(split['test_indices']), features=X.shape[1],
                split_sha=split_fingerprint(split), folds_sha=split_fingerprint(folds),
                group=group, cap=studio.POLICY['groups'][group]['cap_usd'])


def freeze():
    path = OUT/'protocol.json'
    require(not path.exists(), 'Existing protocol must be retained')
    cases = [case_spec(name, seed) for name in SOURCES for seed in SEEDS]
    files = [Path(__file__), ROOT/'scripts/studio_five_methods.py', ROOT/'scripts/studio_engine.py',
             ROOT/'scripts/studio_feedback.py', ROOT/'scripts/feedback_allocation_study.py',
             ROOT/'scripts/feedback_full_session.py', ROOT/'scripts/feedback_threshold.py',
             ROOT/'scripts/action_changes_v2.py', ROOT/'scripts/action_changes_v1.py',
             ROOT/'scripts/planning_v6/decision.py', ROOT/'scripts/grounded_groups.py',
             ROOT/'scripts/selection_v2/client.py', ROOT/'scripts/selection_v2/guard.py',
             ROOT/'configs/grounded_cost_policy_v4.json', ROOT/'configs/experiment_space.json',
             *[OUT/'sources'/f'{name}.zip' for name in SOURCES]]
    protocol = dict(cases=cases, arms=list(ARMS), trials=24, seeds=list(SEEDS), model=studio.POLICY['model'],
                    source_urls={name:f'https://archive.ics.uci.edu/static/public/{i}/{slug}.zip'
                                 for name, (i, slug, _) in SOURCES.items()},
                    warmup='Same eight in catalogue order, including initial LR. All methods choose from the same finite menu.',
                    primary='Held-out macro-F1; for all five use the best configuration and cutoff by repeated development CV. First trial breaks tied configurations; within configuration prefer cutoff nearest 0.50.',
                    thresholds=list(studio.THRESHOLDS), secondary='Same winners at 0.50; also Studio feedback with the GPT cutoff restricted to CV gap <=0.002.',
                    score_gate='Feedback minus blind mean >=0.002 and positive on >=2 of 3 dataset means. Compare with initial LR at 0.50 separately.',
                    trace_gate='Both search decisions valid for all nine feedback sessions; compare scheduled batches to score-hidden ordering with the exact same anchor.',
                    blind='At 8 and 16, receives eligible measured IDs in execution order, previous blind plan, no metrics, rank, outcome or score-dependent order. Same final Python model/cutoff choice.',
                    rule='After 8 and 16 choose strongest eligible measured anchor by CV. Same allocation function as Studio.',
                    tpe='Optuna 4.9 multivariate TPE, categorical family and variant slot, 8 warmups and 2 seeded random trials. Evaluate the native acquisition function across all remaining legal pairs; seeded ties.',
                    random='sklearn ParameterSampler, uniform without replacement after warm-up.',
                    errors='A rejected/failed/budget-limited GPT decision stops that search; keep measured candidates, disclose count. No retry for a charged stage. All 45 selections locked before test.',
                    caps_total=sum(2*c['cap'] for c in cases), files={str(p.relative_to(ROOT)):sha(p) for p in files},
                    versions={p:version(p) for p in ('numpy','scipy','pandas','scikit-learn','optuna','openai','tiktoken')},
                    src_sha=source_sha256())
    write_json_atomic(path, protocol)
    print('Frozen', sha(path), 'cases',len(cases),'ceiling',round(protocol['caps_total'],3), flush=True)


def frozen():
    protocol = read(OUT/'protocol.json')
    verify_hashes(ROOT, protocol['files'])
    require(source_sha256()==protocol['src_sha'] and all(version(p)==v for p,v in protocol['versions'].items()),
            'Frozen runtime differs')
    return protocol
