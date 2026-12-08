"""Tests for proposer implementations and session runner."""
import unittest

from src.proposers.random_search import RandomSearchProposer
from src.proposers.optuna_search import OptunaSearchProposer
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.registry import get_registry
from src.validator import validate_config


PP = PreprocessingConfig("median", "standard")


class TestRandomSearch(unittest.TestCase):

    def test_first_proposal_is_lr_default(self):
        p = RandomSearchProposer("breast_cancer", 42)
        cfg = p.propose([], 20)
        self.assertEqual(cfg.model_id, "logistic_regression")
        self.assertEqual(cfg.hyperparameters["C"], 1.0)
        self.assertIsNone(cfg.class_weight)

    def test_subsequent_proposals_are_valid(self):
        p = RandomSearchProposer("breast_cancer", 42)
        reg = get_registry()
        # Simulate first result
        first = ExperimentResult(
            experiment_id="e001",
            config=p.make_initial_config(),
            status="success",
            mean_cv_macro_f1=0.95,
        )
        for _ in range(20):
            cfg = p.propose([first], 19)
            r = validate_config(cfg, reg)
            self.assertTrue(r.is_valid, f"Invalid: {r.errors} for {cfg.model_id}")

    def test_diverse_models(self):
        """Over 50 samples, should see more than one model."""
        p = RandomSearchProposer("breast_cancer", 42)
        first = ExperimentResult(
            experiment_id="e001",
            config=p.make_initial_config(),
            status="success",
            mean_cv_macro_f1=0.95,
        )
        models = set()
        for _ in range(50):
            cfg = p.propose([first], 19)
            models.add(cfg.model_id)
        self.assertGreater(len(models), 1)

    def test_diverse_preprocessing(self):
        p = RandomSearchProposer("breast_cancer", 42)
        first = ExperimentResult(
            experiment_id="e001",
            config=p.make_initial_config(),
            status="success",
            mean_cv_macro_f1=0.95,
        )
        imps = set()
        scales = set()
        for _ in range(50):
            cfg = p.propose([first], 19)
            imps.add(cfg.preprocessing.numeric_imputation)
            scales.add(cfg.preprocessing.numeric_scaling)
        self.assertGreater(len(imps), 1)
        self.assertGreater(len(scales), 1)

    def test_name(self):
        p = RandomSearchProposer("breast_cancer", 42)
        self.assertEqual(p.name, "random_search")


class TestOptunaSearch(unittest.TestCase):

    def test_first_proposal_is_lr_default(self):
        p = OptunaSearchProposer("breast_cancer", 42)
        cfg = p.propose([], 20)
        self.assertEqual(cfg.model_id, "logistic_regression")
        self.assertEqual(cfg.hyperparameters["C"], 1.0)

    def test_subsequent_proposals_are_valid(self):
        p = OptunaSearchProposer("breast_cancer", 42)
        reg = get_registry()
        first_cfg = p.propose([], 20)
        first_result = ExperimentResult(
            experiment_id="e001",
            config=first_cfg,
            status="success",
            mean_cv_macro_f1=0.95,
        )
        p.tell_last_result(first_result)

        for i in range(5):
            cfg = p.propose([first_result], 19)
            r = validate_config(cfg, reg)
            self.assertTrue(r.is_valid, f"Invalid: {r.errors} for {cfg.model_id}")
            result = ExperimentResult(
                experiment_id=f"e{i+2:03d}",
                config=cfg,
                status="success",
                mean_cv_macro_f1=0.90,
            )
            p.tell_last_result(result)

    def test_startup_trials(self):
        p = OptunaSearchProposer("breast_cancer", 42)
        self.assertEqual(p.n_startup_trials, 5)

    def test_name(self):
        p = OptunaSearchProposer("breast_cancer", 42)
        self.assertEqual(p.name, "optuna_tpe")


if __name__ == "__main__":
    unittest.main()
