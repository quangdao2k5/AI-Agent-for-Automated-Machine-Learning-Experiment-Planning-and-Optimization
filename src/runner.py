"""Validated CV execution with a process deadline covering fit and metric collection."""
from __future__ import annotations

import math
import multiprocessing as mp
import time

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import cross_validate
from threadpoolctl import threadpool_limits

from src.data_manager import validate_cv_folds
from src.pipeline_builder import build_pipeline
from src.registry import Registry, get_registry
from src.schemas import ExperimentConfig, ExperimentResult
from src.validator import normalize_config, validate_config

DEFAULT_TIMEOUT = 120


@threadpool_limits.wrap(limits=1)
def _execute(config, X, y, folds, numeric_cols, categorical_cols, registry):
    start = time.perf_counter()
    try:
        pipeline = build_pipeline(config, numeric_cols, categorical_cols,
                                  random_state=config.seed, registry=registry)
        scores = cross_validate(
            pipeline, X, y, cv=folds,
            scoring={"macro_f1": "f1_macro", "balanced_accuracy": "balanced_accuracy"},
            return_train_score=True, return_estimator=True, error_score="raise",
            n_jobs=1,
        )
        for key in ("test_macro_f1", "test_balanced_accuracy", "train_macro_f1", "train_balanced_accuracy"):
            if not np.isfinite(scores[key]).all():
                raise ValueError(f"Non-finite metric: {key}")
        cms = [confusion_matrix(y.iloc[va], estimator.predict(X.iloc[va]), labels=[0, 1]).tolist()
               for estimator, (_, va) in zip(scores["estimator"], folds)]
        return ExperimentResult(
            experiment_id=config.experiment_id, config=config, status="success",
            elapsed_seconds=time.perf_counter() - start,
            execution_seconds=time.perf_counter() - start,
            cv_scores={"macro_f1": scores["test_macro_f1"].tolist(),
                       "balanced_accuracy": scores["test_balanced_accuracy"].tolist()},
            train_scores={"macro_f1": scores["train_macro_f1"].tolist(),
                          "balanced_accuracy": scores["train_balanced_accuracy"].tolist()},
            mean_cv_macro_f1=float(np.mean(scores["test_macro_f1"])),
            std_cv_macro_f1=float(np.std(scores["test_macro_f1"])),
            mean_train_macro_f1=float(np.mean(scores["train_macro_f1"])),
            mean_cv_balanced_accuracy=float(np.mean(scores["test_balanced_accuracy"])),
            confusion_matrices=cms,
        )
    except Exception as exc:
        return ExperimentResult(
            experiment_id=config.experiment_id, config=config, status="error",
            failure_stage="execution", error_message=f"{type(exc).__name__}: {exc}",
            execution_seconds=time.perf_counter() - start,
            elapsed_seconds=time.perf_counter() - start,
        )


def _worker(connection, args):
    try:
        connection.send(_execute(*args))
    finally:
        connection.close()


def run_experiment(
    config: ExperimentConfig,
    X_dev: pd.DataFrame,
    y_dev: pd.Series,
    cv_folds: list[tuple[np.ndarray, np.ndarray]],
    numeric_cols: list[str],
    categorical_cols: list[str],
    registry: Registry | None = None,
    min_train_fold_size: int | None = None,
    timeout: float | None = None,
) -> ExperimentResult:
    """Run three-fold CV without accessing test data.

    The default 120-second deadline covers process startup, preprocessing, fit,
    scoring and confusion matrices. A spawned worker is terminated on timeout,
    including when native estimator code blocks. timeout=0 explicitly disables
    isolation/deadline for debugging. elapsed_seconds includes worker overhead;
    execution_seconds records work inside the worker when it finishes.
    """
    reg = registry or get_registry()
    limit = DEFAULT_TIMEOUT if timeout is None else timeout
    if type(limit) not in (int, float) or not math.isfinite(limit) or limit < 0:
        raise ValueError("timeout must be finite and nonnegative (0 disables it)")
    validation = validate_config(config, reg, min_train_fold_size)
    try:
        if not validation.is_valid:
            raise ValueError("Validation failed: " + "; ".join(validation.errors))
        if len(X_dev) != len(y_dev):
            raise ValueError("Feature/target lengths differ")
        validate_cv_folds(cv_folds, len(X_dev), y_dev)
        validation = validate_config(config, reg, min(len(tr) for tr, _ in cv_folds))
        if not validation.is_valid:
            raise ValueError("Validation failed: " + "; ".join(validation.errors))
    except (ValueError, TypeError) as exc:
        return ExperimentResult(experiment_id=config.experiment_id, config=config,
                                status="error", failure_stage="validation", error_message=str(exc))
    config = normalize_config(config, reg)
    args = (config, X_dev, y_dev, cv_folds, numeric_cols, categorical_cols, reg)
    if limit == 0:
        return _execute(*args)

    ctx = mp.get_context("spawn")
    receiver, sender = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_worker, args=(sender, args), daemon=True)
    start = time.perf_counter()
    started = False
    try:
        process.start()
        started = True
        sender.close()
        if not receiver.poll(max(0, limit - (time.perf_counter() - start))):
            result = ExperimentResult(
                experiment_id=config.experiment_id, config=config, status="timeout",
                failure_stage="execution", error_message=f"Experiment exceeded {limit}s deadline")
        else:
            result = receiver.recv()
    except (EOFError, OSError, RuntimeError) as exc:
        result = ExperimentResult(experiment_id=config.experiment_id, config=config,
                                  status="error", failure_stage="worker",
                                  error_message=f"Worker failed: {exc}")
    finally:
        receiver.close()
        sender.close()
        if started:
            if process.is_alive():
                process.terminate()
            process.join(timeout=2)
            if process.is_alive():
                process.kill()
                process.join()
            process.close()
    result.elapsed_seconds = time.perf_counter() - start
    return result
