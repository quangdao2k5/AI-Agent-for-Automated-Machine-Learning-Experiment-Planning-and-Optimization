"""Confirm the 24-configuration feedback search on two unseen customer datasets."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
import fcntl
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd

from scripts import feedback_adaptive_search as search
from scripts import feedback_allocation_study as base
from scripts.grounded_suite import require, sha
from src.storage import write_json_atomic


ROOT = base.ROOT
BASE = ROOT / 'artifacts/feedback_adaptive_confirmation'
DATASETS = ('churn', 'shoppers')
PROMPT = (search.PROMPT + ' Keep reason and expectation each to one short sentence. '
          'When a previous decision is shown, address the new observations before repeating the same family.')


def load_data(name):
    with ZipFile(BASE / 'sources' / f'{name}.zip') as archive:
        if name == 'churn':
            with archive.open('Customer Churn.csv') as source:
                raw = pd.read_csv(source)
            labels = raw.pop('Churn')
            # Match a pre-outcome usage task. Exclude current account status and its derived value.
            frame = raw.drop(columns=['Status', 'Customer Value'])
        else:
            with archive.open('online_shoppers_intention.csv') as source:
                raw = pd.read_csv(source)
            labels = raw['Revenue'].map({False: 0, True: 1})
            # Exclude conversion-linked PageValues and use numeric activity measures.
            frame = raw[['Administrative', 'Administrative_Duration', 'Informational', 'Informational_Duration',
                         'ProductRelated', 'ProductRelated_Duration', 'BounceRates', 'ExitRates', 'SpecialDay']]
    X = frame.astype(float)
    require(set(labels) == {0, 1} and np.isfinite(X.to_numpy()).all(), 'Unexpected source data')
    ids = np.sort(np.random.default_rng(741).choice(len(X), min(len(X), 2500), replace=False))
    X, y = X.iloc[ids].reset_index(drop=True), labels.iloc[ids].astype(int).reset_index(drop=True)
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    return X, y, groups, ids


@contextmanager
def runtime():
    with patch.multiple(search, BASE=BASE, DATASETS=DATASETS, load_data=load_data, PROMPT=PROMPT):
        yield


def prepare():
    path = BASE / 'contract.json'
    require(not path.exists(), 'Already frozen')
    with patch.multiple(base, BASE=BASE, DATASETS=DATASETS, SEEDS=(42, 137, 2026), load_data=load_data):
        base.prepare()
        frozen = base.contract()
    for case in frozen['cases']:
        require(len(case['catalogue']) >= 39 and len({a['family'] for a in case['catalogue'][:8]}) == 8,
                'Need eight unique initial families and enough variations')
    frozen.update(trials=24, scheduled_rounds=[8, 8, 8], output_tokens=1400, finalists=3,
                  test_gate='mean paired test macro-F1 delta >= .002 and both dataset means positive',
                  trace_gate='all 24 plans valid and same-anchor score ablation alters >=4 feedback sessions',
                  scope='prospective confirmation on unseen customer behavior datasets after Bank Marketing development')
    files = [Path(__file__), Path(search.__file__), Path(search.racing.__file__), Path(search.replicated.__file__),
             ROOT / 'scripts/feedback_confirm_split.py', BASE / 'study_contract.json']
    for file in files:
        frozen['files'][str(file.relative_to(ROOT))] = sha(file)
    write_json_atomic(path, frozen)
    print('Frozen customer data, two datasets × three matched seeds', flush=True)


def run_case(case):
    with runtime():
        search.run_case(case)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['prepare', 'run', 'evaluate'])
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    if args.stage == 'prepare':
        prepare()
    elif args.stage == 'evaluate':
        with runtime():
            search.evaluate()
    else:
        require(args.live, 'Explicit live flag required')
        with runtime(), (BASE / '.batch.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with ProcessPoolExecutor(max_workers=4) as pool:
                list(pool.map(run_case, search.contract()['cases']))
