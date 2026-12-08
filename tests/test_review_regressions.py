"""Regression tests for correctness failures found in the week 2/3 review."""
import json
import multiprocessing as mp
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np
import optuna
import pandas as pd
from sklearn.model_selection import cross_validate

from src import data_manager as dm
from src.pipeline_builder import build_pipeline
from src.proposers.optuna_search import OptunaSearchProposer
from src.proposers.random_search import RandomSearchProposer
from src.registry import Registry, get_registry
from src.runner import run_experiment
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.session import run_session
from src.storage import load_results
from src.validator import check_duplicate, validate_config

ROOT = Path(__file__).resolve().parents[1]
PP = PreprocessingConfig()


def config(model="logistic_regression", hp=None):
    return ExperimentConfig(model, {} if hp is None else hp, PP, dataset="breast_cancer")


def result(cfg, score=0.8, status="success"):
    return ExperimentResult(cfg.experiment_id, cfg, status, mean_cv_macro_f1=score)


def slow_worker(connection, args):
    # Top-level/picklable target: simulates a blocking native call in the child.
    marker = args[0].dataset
    if marker != "breast_cancer":
        Path(marker).write_text("worker entered")
    time.sleep(30)


class TestValidationRegressions(unittest.TestCase):
    def test_float_domain_rejects_coercion_and_nonfinite(self):
        for value in (True, "1.0", float("nan"), float("inf")):
            with self.subTest(value=value):
                self.assertFalse(validate_config(config(hp={"C": value})).is_valid)

    def test_categorical_domains_preserve_types(self):
        for model, hp in (("knn", {"p": True}), ("knn", {"n_neighbors": 3.0}),
                          ("random_forest", {"max_features": 1})):
            self.assertFalse(validate_config(config(model, hp)).is_valid)
        self.assertTrue(validate_config(config("random_forest", {"max_features": 1.0})).is_valid)

    def test_malformed_parameters_and_seed_rejected(self):
        self.assertFalse(validate_config(config(hp=[])).is_valid)
        self.assertFalse(validate_config(replace(config(), seed=True)).is_valid)
        self.assertFalse(validate_config({} ).is_valid)

    def test_omitted_defaults_are_duplicates(self):
        self.assertTrue(check_duplicate(config(), [config(hp={"C": 1.0})]))

    def test_pipeline_uses_registry_defaults(self):
        for model in get_registry().get_model_ids():
            pipeline = build_pipeline(config(model), ["x"], [])
            params = pipeline.named_steps["model"].get_params()
            for key, value in get_registry().get_model_spec(model).defaults.items():
                self.assertEqual(params[key], value, (model, key))

    def test_pipeline_rejects_invalid_config(self):
        with self.assertRaises(ValueError):
            build_pipeline(config(hp={"C": "1.0"}), ["x"], [])

    def test_default_knn_respects_smallest_fold(self):
        self.assertFalse(validate_config(config("knn"), min_train_fold_size=2).is_valid)

    def test_explicit_registry_is_not_ignored(self):
        raw = json.loads((ROOT / "configs/experiment_space.json").read_text())
        raw["models"]["logistic_regression"]["defaults"]["C"] = 2.0
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "space.json"
            path.write_text(json.dumps(raw))
            custom = get_registry(path)
            self.assertEqual(custom.get_model_spec("logistic_regression").defaults["C"], 2.0)
            self.assertEqual(get_registry().get_model_spec("logistic_regression").defaults["C"], 1.0)

    def test_initial_parameter_dicts_are_independent(self):
        proposer = RandomSearchProposer("breast_cancer", 42)
        a = proposer.make_initial_config()
        a.hyperparameters["C"] = 2
        self.assertEqual(proposer.make_initial_config().hyperparameters["C"], 1.0)

    def test_preprocessing_is_fit_only_inside_each_fold(self):
        X = pd.DataFrame({"x": [1., 2., np.nan, 4., 100., 200.],
                          "category": ["a", "a", "b", "b", "c", "c"]})
        y = pd.Series([0, 1, 0, 1, 0, 1])
        folds = [(np.array([j for j in range(6) if j not in (i, i+1)]), np.array([i, i+1]))
                 for i in (0, 2, 4)]
        cv = cross_validate(build_pipeline(config(), ["x"], ["category"]), X, y,
                            cv=folds, return_estimator=True)
        for estimator, (tr, va) in zip(cv["estimator"], folds):
            pre = estimator.named_steps["preprocessor"]
            self.assertEqual(pre.named_transformers_["numeric"].named_steps["imputer"].statistics_[0],
                             X.iloc[tr]["x"].median())
            cats = pre.named_transformers_["categorical"].named_steps["encoder"].categories_[0]
            self.assertEqual(set(cats), set(X.iloc[tr]["category"]))


class TestDataRegressions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        patcher = patch.object(dm, "SPLITS_DIR", self.path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_summary_excludes_holdout_statistics(self):
        data = dm.load_dataset("breast_cancer")
        X, y, _, _ = data
        splits = dm.get_or_create_splits("breast_cancer", 42, loaded_data=data)
        dev = splits["dev_indices"]
        summary = dm.get_dataset_summary("breast_cancer", 42)
        self.assertEqual(summary["scope"], "development_only")
        self.assertEqual(summary["rows"], len(dev))
        self.assertLess(summary["rows"], len(X))
        self.assertEqual(summary["class_counts"], y.iloc[dev].value_counts().to_dict())

    def test_corrupt_matching_cache_is_rejected(self):
        dm.get_or_create_splits("breast_cancer", 42)
        path = self.path / "breast_cancer_seed42.json"
        saved = json.loads(path.read_text())
        saved["dev_indices"][0] = saved["test_indices"][0]
        path.write_text(json.dumps(saved))
        with self.assertRaisesRegex(ValueError, "disjoint"):
            dm.get_or_create_splits("breast_cancer", 42)

    def test_stale_fingerprint_is_rebuilt(self):
        original = dm.get_or_create_splits("breast_cancer", 42)
        path = self.path / "breast_cancer_seed42.json"
        saved = json.loads(path.read_text())
        saved["prepared_sha256"] = "outdated"
        saved["dev_indices"] = [-1]
        path.write_text(json.dumps(saved))
        restored = dm.get_or_create_splits("breast_cancer", 42)
        np.testing.assert_array_equal(restored["dev_indices"], original["dev_indices"])

    def test_unchecked_group_sidecar_cannot_change_groups(self):
        data = dm.load_dataset("breast_cancer")
        source = dm.DATA_PREPARED / "breast_cancer.csv"
        (self.path / source.name).write_bytes(source.read_bytes())
        (self.path / "breast_cancer_groups.csv").write_text("group\n999\n")
        with patch.object(dm, "DATA_PREPARED", self.path):
            np.testing.assert_array_equal(dm.load_dataset("breast_cancer")[2], data[2])


class TestOptunaRegressions(unittest.TestCase):
    def test_first_trial_contains_real_parameters_and_score(self):
        proposer = OptunaSearchProposer("breast_cancer", 42)
        cfg = proposer.propose([], 20)
        proposer.observe(result(cfg, 0.0))
        trial, = proposer._study.trials
        self.assertEqual(trial.params["model_id"], "logistic_regression")
        self.assertEqual(trial.params["logistic_regression__C"], 1.0)
        self.assertEqual(trial.value, 0.0)
        self.assertEqual(trial.state, optuna.trial.TrialState.COMPLETE)

    def test_error_trial_has_no_fabricated_objective(self):
        proposer = OptunaSearchProposer("breast_cancer", 42)
        cfg = proposer.propose([], 20)
        proposer.observe(result(cfg, None, "timeout"))
        self.assertEqual(proposer._study.trials[0].state, optuna.trial.TrialState.FAIL)
        self.assertIsNone(proposer._study.trials[0].value)

    def test_rejection_closes_trial_before_retry(self):
        proposer = OptunaSearchProposer("breast_cancer", 42)
        cfg = proposer.propose([], 20)
        proposer.reject(cfg, "duplicate")
        next_cfg = proposer.propose([], 20)
        proposer.observe(result(next_cfg))
        self.assertEqual([t.state.name for t in proposer._study.trials], ["FAIL", "COMPLETE"])

    def test_pending_trial_cannot_be_overwritten_or_mismatched(self):
        proposer = OptunaSearchProposer("breast_cancer", 42)
        proposer.propose([], 20)
        with self.assertRaises(RuntimeError):
            proposer.propose([], 20)
        with self.assertRaises(ValueError):
            proposer.observe(result(config()))

    def test_feedback_stays_paired_past_startup(self):
        proposer = OptunaSearchProposer("breast_cancer", 42)
        history = []
        for i in range(8):
            cfg = proposer.propose(history, 8-i)
            r = result(cfg, .7+i*.01)
            history.append(r)
            proposer.observe(r)
        self.assertEqual(len(proposer._study.trials), 8)
        for trial, r in zip(proposer._study.trials, history):
            self.assertEqual(trial.value, r.mean_cv_macro_f1)
            self.assertEqual(trial.params["model_id"], r.config.model_id)
            self.assertEqual(trial.state.name, "COMPLETE")


class TestSessionRegressions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_search(self, proposer=None, **kwargs):
        return run_session(proposer or RandomSearchProposer("breast_cancer", 42),
                           "breast_cancer", 42, budget=1, results_root=self.root, timeout=0, **kwargs)

    def test_existing_session_cannot_be_appended(self):
        self.run_search()
        with self.assertRaises(FileExistsError):
            self.run_search()
        saved = load_results(self.root / "breast_cancer/random_search/seed_42")
        self.assertEqual(len(saved), 1)

    def test_distinct_run_ids_preserve_logs(self):
        self.run_search(run_id="a")
        self.run_search(run_id="b")
        base = self.root / "breast_cancer/random_search/seed_42"
        self.assertEqual(len(load_results(base / "a")), 1)
        self.assertEqual(len(load_results(base / "b")), 1)
        manifest = json.loads((base / "b/session.json").read_text())
        self.assertEqual(manifest["status"], "completed")
        self.assertEqual(len(manifest["registry_sha256"]), 64)

    def test_proposer_context_must_match(self):
        with self.assertRaisesRegex(ValueError, "dataset/seed"):
            self.run_search(RandomSearchProposer("adult", 42))

    def test_failed_proposals_have_no_fake_model(self):
        proposer = RandomSearchProposer("breast_cancer", 42)
        with patch.object(proposer, "propose", return_value=config("invented")), \
                patch.object(proposer, "reject") as reject:
            r, = self.run_search(proposer)
        self.assertEqual(reject.call_count, 3)
        self.assertIsNone(r.config)
        self.assertEqual(r.failure_stage, "proposal")
        self.assertEqual(len(r.proposal_attempts), 3)
        self.assertGreater(r.proposal_seconds, 0)
        loaded, = load_results(self.root / "breast_cancer/random_search/seed_42")
        self.assertIsNone(loaded.config)

    def test_invalid_optuna_proposals_leave_no_running_trials(self):
        proposer = OptunaSearchProposer("breast_cancer", 42)
        suggest = proposer._suggest_config
        with patch.object(proposer, "_suggest_config", side_effect=lambda t: replace(suggest(t), seed=137)):
            r, = self.run_search(proposer)
        self.assertEqual(r.status, "error")
        self.assertEqual(len(proposer._study.trials), 3)
        self.assertTrue(all(t.state.name == "FAIL" for t in proposer._study.trials))


class TestTimeoutRegressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        X, y, groups, meta = dm.load_dataset("breast_cancer")
        splits = dm.create_splits(X, y, groups, 42)
        cls.args = (config(), X.iloc[splits["dev_indices"]], y.iloc[splits["dev_indices"]],
                    splits["cv_folds"], meta["numeric_columns"], [])

    def test_subsecond_deadline_terminates_blocked_worker(self):
        before = {p.pid for p in mp.active_children()}
        with patch("src.runner._worker", slow_worker):
            start = time.perf_counter()
            r = run_experiment(*self.args, timeout=.2)
        self.assertEqual(r.status, "timeout")
        self.assertLess(time.perf_counter()-start, 5)
        self.assertEqual({p.pid for p in mp.active_children()}, before)
        self.assertEqual(run_experiment(*self.args, timeout=10).status, "success")

    def test_deadline_stops_worker_after_execution_started(self):
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp) / "entered.txt"
            args = (replace(self.args[0], dataset=str(marker)), *self.args[1:])
            with patch("src.runner._worker", slow_worker):
                r = run_experiment(*args, timeout=3)
            self.assertTrue(marker.exists(), "Worker must enter its blocking operation")
            self.assertEqual(r.status, "timeout")
            self.assertLess(r.elapsed_seconds, 6)

    def test_metric_collection_failure_is_recorded(self):
        with patch("src.runner.confusion_matrix", side_effect=RuntimeError("metric failed")):
            r = run_experiment(*self.args, timeout=0)
        self.assertEqual(r.status, "error")
        self.assertEqual(r.failure_stage, "execution")
        self.assertIn("metric failed", r.error_message)

    def test_runner_works_outside_main_thread(self):
        with ThreadPoolExecutor(max_workers=1) as pool:
            r = pool.submit(run_experiment, *self.args, timeout=10).result(timeout=15)
        self.assertEqual(r.status, "success")

    def test_invalid_timeout_rejected(self):
        for timeout in (-1, float("nan"), True):
            with self.assertRaises(ValueError):
                run_experiment(*self.args, timeout=timeout)

    def test_overlapping_cv_fold_rejected_before_fit(self):
        cfg, X, y, folds, num, cat = self.args
        bad = [(tr.copy(), va.copy()) for tr, va in folds]
        bad[0][1][0] = bad[0][0][0]
        r = run_experiment(cfg, X, y, bad, num, cat, timeout=0)
        self.assertEqual(r.failure_stage, "validation")


class TestCLIRegressions(unittest.TestCase):
    def test_bad_parameters_have_nonzero_exit_without_traceback(self):
        for params in ('{"C":"1.0"}', '[1]', '{bad'):
            process = subprocess.run([sys.executable, "scripts/run_experiment.py", "--dataset",
                                      "breast_cancer", "--model", "logistic_regression", "--params", params],
                                     cwd=ROOT, capture_output=True, text=True, timeout=15)
            self.assertEqual(process.returncode, 2)
            self.assertNotIn("Traceback", process.stderr)
