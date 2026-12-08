"""Tests for src.pipeline_builder."""
import unittest

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler, RobustScaler

from src.pipeline_builder import build_pipeline
from src.registry import get_registry
from src.schemas import ExperimentConfig, PreprocessingConfig


def _make_data(n=30, seed=0):
    """Small synthetic dataset with numeric + categorical + missing."""
    rng = np.random.RandomState(seed)
    X = pd.DataFrame({
        "feat_a": rng.randn(n),
        "feat_b": rng.randn(n),
        "cat_c": rng.choice(["x", "y", "z"], n),
    })
    # Inject some NaN
    X.loc[0, "feat_a"] = np.nan
    X.loc[2, "cat_c"] = np.nan
    y = pd.Series(rng.choice([0, 1], n))
    return X, y, ["feat_a", "feat_b"], ["cat_c"]


class TestPipelineBuilder(unittest.TestCase):

    def setUp(self):
        self.reg = get_registry()
        self.X, self.y, self.num_cols, self.cat_cols = _make_data()

    def test_all_eight_models_fit_predict(self):
        pp = PreprocessingConfig("median", "standard")
        for mid in self.reg.get_model_ids():
            spec = self.reg.get_model_spec(mid)
            cfg = ExperimentConfig(mid, dict(spec.defaults), pp)
            pipe = build_pipeline(cfg, self.num_cols, self.cat_cols, registry=self.reg)
            pipe.fit(self.X, self.y)
            preds = pipe.predict(self.X)
            self.assertEqual(len(preds), len(self.y), msg=mid)

    def _get_numeric_pipeline(self, pipe):
        """Extract the numeric sub-pipeline from an unfitted ColumnTransformer."""
        ct = pipe.named_steps["preprocessor"]
        for name, transformer, _cols in ct.transformers:
            if name == "numeric":
                return transformer
        return None

    def test_scaling_none_no_scaler(self):
        pp = PreprocessingConfig("median", "none")
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, pp)
        pipe = build_pipeline(cfg, self.num_cols, self.cat_cols)
        num_pipe = self._get_numeric_pipeline(pipe)
        step_names = [name for name, _ in num_pipe.steps]
        self.assertNotIn("scaler", step_names)

    def test_scaling_standard(self):
        pp = PreprocessingConfig("median", "standard")
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, pp)
        pipe = build_pipeline(cfg, self.num_cols, self.cat_cols)
        num_pipe = self._get_numeric_pipeline(pipe)
        scaler = num_pipe.named_steps.get("scaler")
        self.assertIsInstance(scaler, StandardScaler)

    def test_scaling_robust(self):
        pp = PreprocessingConfig("median", "robust")
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, pp)
        pipe = build_pipeline(cfg, self.num_cols, self.cat_cols)
        num_pipe = self._get_numeric_pipeline(pipe)
        scaler = num_pipe.named_steps.get("scaler")
        self.assertIsInstance(scaler, RobustScaler)

    def test_class_weight_set(self):
        pp = PreprocessingConfig("median", "standard")
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, pp, class_weight="balanced")
        pipe = build_pipeline(cfg, self.num_cols, self.cat_cols)
        model = pipe.named_steps["model"]
        self.assertEqual(model.class_weight, "balanced")

    def test_random_state_set(self):
        pp = PreprocessingConfig("median", "standard")
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, pp)
        pipe = build_pipeline(cfg, self.num_cols, self.cat_cols, random_state=137)
        model = pipe.named_steps["model"]
        self.assertEqual(model.random_state, 137)

    def test_handles_missing_values(self):
        pp = PreprocessingConfig("median", "standard")
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, pp)
        pipe = build_pipeline(cfg, self.num_cols, self.cat_cols)
        pipe.fit(self.X, self.y)
        preds = pipe.predict(self.X)
        self.assertEqual(len(preds), len(self.y))

    def test_numeric_only_dataset(self):
        """Pipeline works when there are no categorical columns."""
        pp = PreprocessingConfig("median", "standard")
        cfg = ExperimentConfig("logistic_regression", {"C": 1.0}, pp)
        pipe = build_pipeline(cfg, self.num_cols, [], registry=self.reg)
        pipe.fit(self.X[self.num_cols], self.y)
        preds = pipe.predict(self.X[self.num_cols])
        self.assertEqual(len(preds), len(self.y))


if __name__ == "__main__":
    unittest.main()
