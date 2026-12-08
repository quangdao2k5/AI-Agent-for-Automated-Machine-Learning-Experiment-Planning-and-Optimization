"""Verified data loading, versioned group splits and development-only summaries."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[1]
DATA_PREPARED = ROOT / "data/prepared"
SPLITS_DIR = ROOT / "data/splits"
AUDIT_PATH = ROOT / "artifacts/week1/data_audit.json"
SPLIT_PROTOCOL = "identical-features-stratified-group-5-3-v1"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _metadata(name, X, y, profile):
    categorical = list(profile["categorical_columns"])
    if not set(categorical) <= set(X.columns):
        raise ValueError("Categorical schema does not match prepared data")
    return {
        "name": name, "rows": len(X), "features": X.shape[1],
        "numeric_columns": [c for c in X if c not in categorical],
        "categorical_columns": categorical,
        "class_counts": {int(k): int(v) for k, v in y.value_counts().sort_index().items()},
        "missing_cells": int(X.isna().sum().sum()),
        "prepared_sha256": profile["prepared_sha256"],
    }


def load_dataset(name: str) -> tuple[pd.DataFrame, pd.Series, np.ndarray, dict]:
    """Verify the snapshot and derive groups from X, never from an unchecked sidecar."""
    audit = json.loads(AUDIT_PATH.read_text())
    if name not in audit["datasets"]:
        raise KeyError(f"Dataset {name!r} not in data_audit.json")
    profile = audit["datasets"][name]
    csv_path = DATA_PREPARED / f"{name}.csv"
    actual_sha = _sha256_file(csv_path)
    if actual_sha != profile["prepared_sha256"]:
        raise ValueError(f"SHA-256 mismatch for {name}")
    frame = pd.read_csv(csv_path)
    y = frame.pop("target")
    X = frame
    if y.isna().any() or set(y.unique()) != {0, 1}:
        raise ValueError("Expected non-missing binary target")
    if X.shape != (profile["rows"], profile["features"]):
        raise ValueError("Prepared data shape does not match audit")
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    return X, y, groups, _metadata(name, X, y, profile)


def _indices(values, size, name):
    a = np.asarray(values)
    if a.ndim != 1 or a.dtype.kind not in "iu" or len(a) == 0:
        raise ValueError(f"{name}: expected nonempty integer indices")
    if np.any(a < 0) or np.any(a >= size) or len(np.unique(a)) != len(a):
        raise ValueError(f"{name}: out-of-range or duplicate indices")
    return a


def validate_cv_folds(cv_folds, n_rows, y=None, groups=None):
    """Validate partitions, OOF coverage, labels and optional group isolation."""
    if len(cv_folds) != 3:
        raise ValueError("Expected exactly three CV folds")
    validation_indices = []
    for tr, va in cv_folds:
        tr, va = _indices(tr, n_rows, "train"), _indices(va, n_rows, "validation")
        if np.intersect1d(tr, va).size or len(tr) + len(va) != n_rows:
            raise ValueError("Train/validation must form a disjoint full partition")
        if groups is not None and not set(groups[tr]).isdisjoint(groups[va]):
            raise ValueError("Group leakage between train and validation")
        if y is not None and (set(np.asarray(y)[tr]) != {0, 1} or set(np.asarray(y)[va]) != {0, 1}):
            raise ValueError("Every fold must contain both classes")
        validation_indices.extend(va)
    if sorted(validation_indices) != list(range(n_rows)):
        raise ValueError("Every development row must appear in validation exactly once")


def _validate_splits(splits, y, groups):
    n = len(y)
    dev = _indices(splits["dev_indices"], n, "development")
    test = _indices(splits["test_indices"], n, "test")
    if np.intersect1d(dev, test).size or len(dev) + len(test) != n:
        raise ValueError("Development/test must form a disjoint full partition")
    if not set(groups[dev]).isdisjoint(groups[test]):
        raise ValueError("Group leakage between development and test")
    if set(np.asarray(y)[test]) != {0, 1}:
        raise ValueError("Test set must contain both classes")
    validate_cv_folds(splits["cv_folds"], len(dev), np.asarray(y)[dev], groups[dev])


def create_splits(X, y, groups, seed: int) -> dict:
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be an integer in [0, 2**32)")
    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    dev, test = next(outer.split(X, y, groups))
    inner = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed)
    folds = list(inner.split(X.iloc[dev], y.iloc[dev], groups[dev]))
    splits = {"seed": seed, "dev_indices": dev, "test_indices": test, "cv_folds": folds}
    _validate_splits(splits, y, groups)
    return splits


def get_or_create_splits(name: str, seed: int, *, loaded_data=None) -> dict:
    """Cache is valid only for the same data, protocol, sklearn version and seed.

    Legacy caches lacking provenance are rebuilt. Matching caches are checked for
    leakage/corruption before use; malformed indices raise rather than being used.
    """
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be an integer in [0, 2**32)")
    X, y, groups, meta = loaded_data if loaded_data is not None else load_dataset(name)
    SPLITS_DIR.mkdir(parents=True, exist_ok=True)
    path = SPLITS_DIR / f"{name}_seed{seed}.json"
    provenance = {"dataset": name, "seed": seed, "prepared_sha256": meta["prepared_sha256"],
                  "protocol": SPLIT_PROTOCOL, "sklearn_version": sklearn.__version__}
    if path.exists():
        saved = json.loads(path.read_text())
        if all(saved.get(k) == v for k, v in provenance.items()):
            splits = {"seed": seed, "dev_indices": np.asarray(saved["dev_indices"]),
                      "test_indices": np.asarray(saved["test_indices"]),
                      "cv_folds": [(np.asarray(f["train"]), np.asarray(f["val"])) for f in saved["cv_folds"]]}
            _validate_splits(splits, y, groups)
            return splits
    splits = create_splits(X, y, groups, seed)
    saved = {**provenance, "dev_indices": splits["dev_indices"].tolist(),
             "test_indices": splits["test_indices"].tolist(),
             "cv_folds": [{"train": tr.tolist(), "val": va.tolist()} for tr, va in splits["cv_folds"]]}
    from src.storage import write_json_atomic
    write_json_atomic(path, saved)
    return splits


def get_dataset_summary(name: str, seed: int = 42) -> dict:
    """Agent-visible statistics from the development partition only."""
    data = load_dataset(name)
    X, y, _, meta = data
    splits = get_or_create_splits(name, seed, loaded_data=data)
    dev = splits["dev_indices"]
    return {**_metadata(name, X.iloc[dev], y.iloc[dev], meta),
            "scope": "development_only", "seed": seed}
