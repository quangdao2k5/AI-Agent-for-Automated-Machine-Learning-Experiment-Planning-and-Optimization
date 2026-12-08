#!/usr/bin/env python
"""CLI to run a single experiment and save the result.

Usage examples
--------------
# Logistic Regression with defaults on Breast Cancer:
python scripts/run_experiment.py --dataset breast_cancer --seed 42 \
    --model logistic_regression --params '{"C": 1.0}'

# Random Forest with custom preprocessing:
python scripts/run_experiment.py --dataset breast_cancer --seed 42 \
    --model random_forest \
    --params '{"n_estimators": 200, "max_depth": 10, "min_samples_leaf": 2, "max_features": "sqrt"}' \
    --imputation mean --scaling robust --class-weight balanced
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

# Ensure project root is on sys.path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data_manager import get_or_create_splits, load_dataset
from src.runner import run_experiment
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.storage import get_session_dir, save_result
from src.validator import validate_config


def main():
    parser = argparse.ArgumentParser(description="Run a single ML experiment")
    parser.add_argument("--dataset", required=True,
                        help="Dataset name (breast_cancer, adult, credit_default, spambase)")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for splits and model (default: 42)")
    parser.add_argument("--model", required=True,
                        help="Model ID from registry")
    parser.add_argument("--params", default="{}",
                        help="JSON string of hyperparameters")
    parser.add_argument("--imputation", default="median",
                        choices=["mean", "median"],
                        help="Numeric imputation strategy (default: median)")
    parser.add_argument("--scaling", default="standard",
                        choices=["none", "standard", "robust"],
                        help="Numeric scaling strategy (default: standard)")
    parser.add_argument("--class-weight", default=None,
                        choices=["balanced"],
                        help="Class weight setting (default: None)")
    parser.add_argument("--method", default="manual",
                        help="Method label for result storage (default: manual)")
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()

    if not math.isfinite(args.timeout) or args.timeout < 0:
        parser.error("--timeout must be finite and nonnegative")
    try:
        hyperparams = json.loads(args.params)
    except json.JSONDecodeError as exc:
        parser.error(f"Invalid --params JSON: {exc.msg}")

    config = ExperimentConfig(
        model_id=args.model,
        hyperparameters=hyperparams,
        preprocessing=PreprocessingConfig(
            numeric_imputation=args.imputation,
            numeric_scaling=args.scaling,
        ),
        class_weight=args.class_weight,
        dataset=args.dataset,
        seed=args.seed,
    )

    validation = validate_config(config)
    if not validation.is_valid:
        parser.error("; ".join(validation.errors))

    print(f"Dataset: {args.dataset}  Seed: {args.seed}")
    print(f"Model: {args.model}")
    print(f"Hyperparameters: {hyperparams}")
    print(f"Preprocessing: imputation={args.imputation}, scaling={args.scaling}")
    print(f"Class weight: {args.class_weight}")
    print()

    # Load data and splits
    X, y, groups, metadata = load_dataset(args.dataset)
    splits = get_or_create_splits(args.dataset, args.seed, loaded_data=(X, y, groups, metadata))

    X_dev = X.iloc[splits["dev_indices"]]
    y_dev = y.iloc[splits["dev_indices"]]

    # Min train fold size for KNN validation
    min_fold = min(len(tr) for tr, _ in splits["cv_folds"])

    # Run
    result = run_experiment(
        config=config,
        X_dev=X_dev,
        y_dev=y_dev,
        cv_folds=splits["cv_folds"],
        numeric_cols=metadata["numeric_columns"],
        categorical_cols=metadata["categorical_columns"],
        min_train_fold_size=min_fold,
        timeout=args.timeout,
    )

    # Save
    session_dir = get_session_dir(args.dataset, args.method, args.seed, run_id=config.experiment_id)
    save_result(result, session_dir)

    # Print summary
    print(f"Status: {result.status}")
    if result.status == "success":
        print(f"CV macro-F1: {result.mean_cv_macro_f1:.6f} ± {result.std_cv_macro_f1:.6f}")
        print(f"Train macro-F1: {result.mean_train_macro_f1:.6f}")
        print(f"CV balanced accuracy: {result.mean_cv_balanced_accuracy:.6f}")
        print(f"Per-fold macro-F1: {result.cv_scores['macro_f1']}")
        if result.confusion_matrices:
            for i, cm in enumerate(result.confusion_matrices):
                print(f"Fold {i} confusion matrix: {cm}")
    else:
        print(f"Error: {result.error_message}")
    print(f"Elapsed: {result.elapsed_seconds:.3f}s")
    print(f"Saved to: {session_dir / 'results.jsonl'}")
    if result.status != "success":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
