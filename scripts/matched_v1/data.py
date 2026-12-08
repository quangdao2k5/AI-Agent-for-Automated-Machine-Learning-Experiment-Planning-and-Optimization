"""Verified OpenML snapshots and development-only bundles for the new study."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from scipy.io import arff
from sklearn.model_selection import StratifiedGroupKFold
from src.data_manager import create_splits, validate_cv_folds
from src.proposers.llm_agent import make_dataset_summary

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'artifacts/matched_feedback_v1'
DATASETS = (43, 1068, 1467)
SEEDS = (42, 137, 2026)
CONFIRMATION_SEEDS = (731, 991)


def load_data(did, sources=None):
    if did not in DATASETS:
        raise ValueError('Dataset outside registered matrix')
    folder = sources or BASE / 'sources'
    desc = json.loads((folder / f'data_{did}.json').read_text())['data_set_description']
    path = folder / f'data_{did}.arff'
    if hashlib.md5(path.read_bytes()).hexdigest() != desc['md5_checksum']:
        raise ValueError('OpenML checksum mismatch')
    array, schema = arff.loadarff(path)
    frame = pd.DataFrame(array)
    labels = frame.pop(desc['default_target_attribute']).map(
        lambda v: v.decode() if isinstance(v, bytes) else v)
    if labels.isna().any() or '?' in labels.values or labels.nunique() != 2:
        raise ValueError('Expected complete binary labels')
    mapping = {v: i for i, v in enumerate(sorted(labels.unique()))}
    y = labels.map(mapping).astype(int)
    drop = []
    for key in ('ignore_attribute', 'row_id_attribute'):
        names = desc.get(key, [])
        drop.extend(names.split(',') if isinstance(names, str) and names else names)
    # OpenML description explicitly identifies columns 1-2 as study/run IDs,
    # and columns 3-20 as the predictive parameters. Never infer this from scores.
    if did == 1467:
        drop.extend(['V1', 'V2'])
    frame = frame.drop(columns=sorted(set(drop)))
    # Source describes this as numerical year-1900 although ARFF declares nominal.
    numeric_coercions = ['Patients_year_of_operation'] if did == 43 else []
    for column in numeric_coercions:
        frame[column] = pd.to_numeric(frame[column].map(lambda v: v.decode() if isinstance(v, bytes) else v), errors='raise')
    if not all(schema[c][0] in ('numeric', 'real', 'integer') or c in numeric_coercions for c in frame):
        raise ValueError('Unexpected categorical feature')
    X = frame.astype(float)
    if np.isinf(X.to_numpy()).any():
        raise ValueError('Infinite feature')
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    meta = {'openml_id': did, 'name': desc['name'], 'rows': len(X), 'features': X.shape[1],
            'dropped_columns': sorted(set(drop)), 'numeric_coercions': numeric_coercions, 'label_mapping': mapping,
            'duplicate_feature_rows': int(len(X) - len(np.unique(groups))),
            'data_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'metadata_sha256': hashlib.sha256((folder / f'data_{did}.json').read_bytes()).hexdigest()}
    return X, y, groups, meta


def bundle(did, seed):
    X, y, groups, meta = load_data(did)
    split = create_splits(X, y, groups, seed)
    idx = split['dev_indices']
    dev_X, dev_y = X.iloc[idx].reset_index(drop=True), y.iloc[idx].reset_index(drop=True)
    confirmation = {}
    for repeat in CONFIRMATION_SEEDS:
        folds = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=repeat)
                     .split(dev_X, dev_y, groups[idx]))
        validate_cv_folds(folds, len(dev_X), dev_y.to_numpy(), groups[idx])
        confirmation[str(repeat)] = [[tr.tolist(), va.tolist()] for tr, va in folds]
    metadata = make_dataset_summary(f'openml_{did}', dev_X, dev_y, list(dev_X.columns), [])
    partition_metadata = {'n_samples': len(dev_X), 'n_features': dev_X.shape[1],
                          'minority_fraction': float(dev_y.value_counts(normalize=True).min()),
                          'missing_fraction': float(dev_X.isna().to_numpy().mean()),
                          'has_categorical': False}
    # Full X/y never leave this loader. Evaluator may explicitly reload after lock.
    return {'X': dev_X, 'y': dev_y, 'folds': split['cv_folds'], 'metadata': metadata,
            'partition_metadata': partition_metadata, 'data': meta,
            'split': {'seed': seed, 'dev_indices': idx.tolist(),
                      'test_indices': split['test_indices'].tolist(),
                      'cv_folds': [[tr.tolist(), va.tolist()] for tr, va in split['cv_folds']]},
            'confirmation_folds': confirmation}
