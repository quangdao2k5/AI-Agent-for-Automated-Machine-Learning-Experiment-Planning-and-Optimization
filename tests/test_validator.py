"""Tests for src.validator."""
import unittest
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.validator import validate_config, check_duplicate


PP = PreprocessingConfig("median", "standard")


class TestValidator(unittest.TestCase):

    def test_valid_lr(self):
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, PP)
        r = validate_config(cfg)
        self.assertTrue(r.is_valid, r.errors)

    def test_valid_rf(self):
        cfg = ExperimentConfig("random_forest", {
            "n_estimators": 200, "max_depth": 10,
            "min_samples_leaf": 2, "max_features": "sqrt",
        }, PP)
        r = validate_config(cfg)
        self.assertTrue(r.is_valid, r.errors)

    def test_unknown_model(self):
        cfg = ExperimentConfig("xgboost", {}, PP)
        r = validate_config(cfg)
        self.assertFalse(r.is_valid)
        self.assertIn("xgboost", r.errors[0])

    def test_unknown_param_key(self):
        cfg = ExperimentConfig("logistic_regression", {"fake_param": 1}, PP)
        r = validate_config(cfg)
        self.assertFalse(r.is_valid)
        self.assertIn("fake_param", r.errors[0])

    def test_value_out_of_choices(self):
        cfg = ExperimentConfig("random_forest", {
            "n_estimators": 999, "max_depth": 10,
            "min_samples_leaf": 2, "max_features": "sqrt",
        }, PP)
        r = validate_config(cfg)
        self.assertFalse(r.is_valid)

    def test_value_out_of_float_range(self):
        cfg = ExperimentConfig("logistic_regression", {"C": 9999.0}, PP)
        r = validate_config(cfg)
        self.assertFalse(r.is_valid)

    def test_class_weight_rejected_for_knn(self):
        cfg = ExperimentConfig("knn", {"n_neighbors": 5, "weights": "uniform", "p": 2},
                               PP, class_weight="balanced")
        r = validate_config(cfg)
        self.assertFalse(r.is_valid)

    def test_class_weight_accepted_for_lr(self):
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, PP,
                               class_weight="balanced")
        r = validate_config(cfg)
        self.assertTrue(r.is_valid, r.errors)

    def test_knn_n_neighbors_exceeds_fold_size(self):
        cfg = ExperimentConfig("knn", {"n_neighbors": 31, "weights": "uniform", "p": 2}, PP)
        r = validate_config(cfg, min_train_fold_size=20)
        self.assertFalse(r.is_valid)
        self.assertIn("n_neighbors", r.errors[0])

    def test_knn_n_neighbors_within_fold_size(self):
        cfg = ExperimentConfig("knn", {"n_neighbors": 5, "weights": "uniform", "p": 2}, PP)
        r = validate_config(cfg, min_train_fold_size=100)
        self.assertTrue(r.is_valid, r.errors)

    def test_duplicate_detected(self):
        c1 = ExperimentConfig("logistic_regression", {"C": 1.0}, PP)
        c2 = ExperimentConfig("logistic_regression", {"C": 1.0}, PP)
        self.assertTrue(check_duplicate(c2, [c1]))

    def test_different_config_not_duplicate(self):
        c1 = ExperimentConfig("logistic_regression", {"C": 1.0}, PP)
        c2 = ExperimentConfig("logistic_regression", {"C": 10.0}, PP)
        self.assertFalse(check_duplicate(c2, [c1]))

    def test_different_preprocessing_not_duplicate(self):
        pp2 = PreprocessingConfig("mean", "robust")
        c1 = ExperimentConfig("logistic_regression", {"C": 1.0}, PP)
        c2 = ExperimentConfig("logistic_regression", {"C": 1.0}, pp2)
        self.assertFalse(check_duplicate(c2, [c1]))


if __name__ == "__main__":
    unittest.main()
