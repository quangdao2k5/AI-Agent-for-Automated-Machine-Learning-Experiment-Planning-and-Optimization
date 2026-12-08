"""One development experiment and split-feasibility checks; no LLM calls."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from dotenv import load_dotenv
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/week1"
SEEDS = (42, 137, 2026)


def main():
    load_dotenv(ROOT / ".env", override=False)
    audit = json.loads((OUT / "data_audit.json").read_text())
    output = {"run_at_utc": datetime.now(timezone.utc).isoformat(),
              "versions": {"python": platform.python_version(), "sklearn": sklearn.__version__,
                           "pandas": pd.__version__, "numpy": np.__version__},
              "api": {"key_present": bool(os.environ.get("OPENAI_API_KEY", "").strip()),
                      "model_configured": bool(os.environ.get("OPENAI_MODEL", "").strip()),
                      "live_request_made": False}, "split_checks": {}}
    dev_data = None
    for name, profile in audit["datasets"].items():
        path = ROOT / profile["prepared_path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != profile["prepared_sha256"]:
            raise ValueError(f"Prepared data changed: {name}")
        frame = pd.read_csv(path)
        X, y = frame.drop(columns="target"), frame["target"]
        # Recompute exact-feature grouping from the actual file to avoid trusting
        # a stale sidecar, then check isolation for every evaluation seed.
        groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
        checks = []
        for seed in SEEDS:
            outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
            train_idx, test_idx = next(outer.split(X, y, groups))
            assert len(set(train_idx) & set(test_idx)) == 0
            assert len(train_idx) + len(test_idx) == len(frame)
            assert set(groups[train_idx]).isdisjoint(groups[test_idx])
            inner = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed)
            folds = list(inner.split(X.iloc[train_idx], y.iloc[train_idx], groups[train_idx]))
            for tr, val in folds:
                assert set(groups[train_idx][tr]).isdisjoint(groups[train_idx][val])
                assert set(y.iloc[train_idx].iloc[tr]) == {0, 1}
                assert set(y.iloc[train_idx].iloc[val]) == {0, 1}
            assert set(y.iloc[test_idx]) == {0, 1}
            checks.append({"seed": seed, "development_rows": len(train_idx),
                           "heldout_rows": len(test_idx), "heldout_fraction": len(test_idx) / len(frame),
                           "development_class_counts": {str(k): int(v) for k,v in y.iloc[train_idx].value_counts().items()},
                           "heldout_class_counts": {str(k): int(v) for k,v in y.iloc[test_idx].value_counts().items()},
                           "inner_fold_sizes": [[len(tr), len(val)] for tr,val in folds],
                           "group_overlap": False, "both_classes_in_all_folds": True})
            if name == "breast_cancer" and seed == 42:
                dev_data = (X.iloc[train_idx], y.iloc[train_idx], folds)
                (OUT / "breast_cancer_split_seed42.json").write_text(json.dumps({
                    "prepared_sha256": profile["prepared_sha256"], "seed": seed,
                    "development_indices": train_idx.tolist(), "heldout_indices": test_idx.tolist(),
                    "cv_indices_relative_to_development": [{"train": tr.tolist(), "validation": va.tolist()} for tr,va in folds],
                }, indent=2) + "\n")
        output["split_checks"][name] = checks
    assert dev_data is not None
    X, y, folds = dev_data
    model = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                          LogisticRegression(C=1.0, max_iter=2000, random_state=42))
    scoring = {"macro_f1": "f1_macro", "balanced_accuracy": "balanced_accuracy"}
    start = time.perf_counter()
    result = cross_validate(model, X, y, cv=folds, scoring=scoring,
                            return_train_score=True, return_estimator=True, error_score="raise")
    elapsed = time.perf_counter() - start
    repeat = cross_validate(model, X, y, cv=folds, scoring=scoring, error_score="raise")
    reproducible = np.allclose(result["test_macro_f1"], repeat["test_macro_f1"], atol=1e-12, rtol=0)
    predictions = np.empty(len(y), dtype=int)
    for estimator, (tr, val) in zip(result["estimator"], folds):
        imputer = estimator.named_steps["simpleimputer"]
        assert np.allclose(imputer.statistics_, X.iloc[tr].median().to_numpy())
        scaler = estimator.named_steps["standardscaler"]
        assert np.allclose(scaler.mean_, imputer.transform(X.iloc[tr]).mean(axis=0))
        predictions[val] = estimator.predict(X.iloc[val])
    assert reproducible
    output["development_experiment"] = {
        "dataset": "breast_cancer", "seed": 42, "model": "LogisticRegression",
        "parameters": {"C": 1.0, "max_iter": 2000, "random_state": 42},
        "preprocessing": ["median_imputation", "standard_scaling"],
        "cv_macro_f1": result["test_macro_f1"].tolist(),
        "mean_cv_macro_f1": float(result["test_macro_f1"].mean()),
        "std_cv_macro_f1": float(result["test_macro_f1"].std()),
        "mean_train_macro_f1": float(result["train_macro_f1"].mean()),
        "mean_cv_balanced_accuracy": float(result["test_balanced_accuracy"].mean()),
        "oof_macro_f1": float(f1_score(y, predictions, average="macro")),
        "oof_balanced_accuracy": float(balanced_accuracy_score(y, predictions)),
        "oof_confusion_matrix_labels_0_1": confusion_matrix(y, predictions, labels=[0,1]).tolist(),
        "elapsed_seconds_first_cv": elapsed, "repeat_scores_match": bool(reproducible),
        "preprocessing_fit_on_fold_train_verified": True, "test_score_computed": False,
    }
    (OUT / "smoke_results.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output["development_experiment"], indent=2))
    print("Split feasibility: 4 datasets x 3 seeds; no identical-feature group leakage.")
    print("API: no live request; configuration presence only recorded, never key contents.")


if __name__ == "__main__":
    main()
