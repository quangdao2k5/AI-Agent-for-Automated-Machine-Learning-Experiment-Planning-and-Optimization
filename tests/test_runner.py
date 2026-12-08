"""Tests for src.runner (integration — requires prepared data files)."""
import unittest

from src.data_manager import load_dataset, create_splits
from src.runner import run_experiment
from src.schemas import ExperimentConfig, PreprocessingConfig


PP = PreprocessingConfig("median", "standard")


class TestRunner(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        X, y, groups, meta = load_dataset("breast_cancer")
        splits = create_splits(X, y, groups, 42)
        cls.X_dev = X.iloc[splits["dev_indices"]]
        cls.y_dev = y.iloc[splits["dev_indices"]]
        cls.cv_folds = splits["cv_folds"]
        cls.num_cols = meta["numeric_columns"]
        cls.cat_cols = meta["categorical_columns"]
        cls.min_fold = min(len(tr) for tr, _ in cls.cv_folds)

    def _run(self, config):
        return run_experiment(
            config, self.X_dev, self.y_dev, self.cv_folds,
            self.num_cols, self.cat_cols, min_train_fold_size=self.min_fold,
        )

    def test_lr_success(self):
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, PP,
                               dataset="breast_cancer", seed=42)
        r = self._run(cfg)
        self.assertEqual(r.status, "success")
        self.assertGreater(r.mean_cv_macro_f1, 0.9)

    def test_invalid_model_returns_error(self):
        cfg = ExperimentConfig("xgboost", {}, PP, dataset="breast_cancer", seed=42)
        r = self._run(cfg)
        self.assertEqual(r.status, "error")
        self.assertIn("xgboost", r.error_message)

    def test_result_fields_populated(self):
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, PP,
                               dataset="breast_cancer", seed=42)
        r = self._run(cfg)
        self.assertIsNotNone(r.cv_scores)
        self.assertIsNotNone(r.train_scores)
        self.assertIsNotNone(r.mean_cv_macro_f1)
        self.assertIsNotNone(r.std_cv_macro_f1)
        self.assertIsNotNone(r.mean_train_macro_f1)
        self.assertIsNotNone(r.mean_cv_balanced_accuracy)
        self.assertGreater(r.elapsed_seconds, 0)

    def test_confusion_matrices_shape(self):
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, PP,
                               dataset="breast_cancer", seed=42)
        r = self._run(cfg)
        self.assertEqual(len(r.confusion_matrices), 3)  # 3 folds
        for cm in r.confusion_matrices:
            self.assertEqual(len(cm), 2)
            self.assertEqual(len(cm[0]), 2)

    def test_reproducibility(self):
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, PP,
                               dataset="breast_cancer", seed=42)
        r1 = self._run(cfg)
        r2 = self._run(cfg)
        self.assertEqual(r1.cv_scores["macro_f1"], r2.cv_scores["macro_f1"])

    def test_train_scores_populated(self):
        cfg = ExperimentConfig("random_forest", {
            "n_estimators": 100, "max_depth": 5,
            "min_samples_leaf": 1, "max_features": "sqrt",
        }, PP, dataset="breast_cancer", seed=42)
        r = self._run(cfg)
        self.assertEqual(r.status, "success")
        self.assertEqual(len(r.train_scores["macro_f1"]), 3)

    def test_week1_smoke_match(self):
        """LR result should match week1 smoke test: 0.973763."""
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, PP,
                               dataset="breast_cancer", seed=42)
        r = self._run(cfg)
        self.assertAlmostEqual(r.mean_cv_macro_f1, 0.973763, places=4)


if __name__ == "__main__":
    unittest.main()
