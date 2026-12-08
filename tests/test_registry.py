"""Tests for src.registry."""
import unittest
from src.registry import Registry, get_registry, ParameterDomain


class TestRegistry(unittest.TestCase):

    def setUp(self):
        self.reg = Registry()

    def test_loads_eight_models(self):
        ids = self.reg.get_model_ids()
        self.assertEqual(len(ids), 8)

    def test_all_model_ids(self):
        expected = {
            "logistic_regression", "decision_tree", "random_forest",
            "extra_trees", "hist_gradient_boosting", "svc", "knn", "gaussian_nb",
        }
        self.assertEqual(set(self.reg.get_model_ids()), expected)

    def test_get_model_spec_returns_spec(self):
        spec = self.reg.get_model_spec("random_forest")
        self.assertEqual(spec.model_id, "random_forest")
        self.assertEqual(spec.sklearn_class_name, "RandomForestClassifier")

    def test_unknown_model_raises(self):
        with self.assertRaises(KeyError):
            self.reg.get_model_spec("xgboost")

    def test_get_sklearn_class(self):
        from sklearn.linear_model import LogisticRegression
        self.assertIs(self.reg.get_sklearn_class("logistic_regression"), LogisticRegression)

    def test_class_weight_support(self):
        for mid in ("logistic_regression", "decision_tree", "random_forest",
                     "extra_trees", "hist_gradient_boosting", "svc"):
            spec = self.reg.get_model_spec(mid)
            self.assertTrue(spec.supports_class_weight, msg=mid)
        for mid in ("knn", "gaussian_nb"):
            spec = self.reg.get_model_spec(mid)
            self.assertFalse(spec.supports_class_weight, msg=mid)

    def test_parameter_domain_choices(self):
        spec = self.reg.get_model_spec("random_forest")
        dom = spec.parameters["n_estimators"]
        self.assertTrue(dom.contains(100))
        self.assertTrue(dom.contains(200))
        self.assertFalse(dom.contains(999))

    def test_parameter_domain_float_range(self):
        spec = self.reg.get_model_spec("logistic_regression")
        dom = spec.parameters["C"]
        self.assertTrue(dom.contains(1.0))
        self.assertTrue(dom.contains(0.001))
        self.assertTrue(dom.contains(100.0))
        self.assertFalse(dom.contains(0.0001))
        self.assertFalse(dom.contains(200.0))

    def test_preprocessing_options(self):
        opts = self.reg.get_preprocessing_options()
        self.assertIn("numeric_imputation", opts)
        self.assertIn("numeric_scaling", opts)
        self.assertIn("mean", opts["numeric_imputation"])
        self.assertIn("standard", opts["numeric_scaling"])

    def test_defaults_within_domains(self):
        for mid in self.reg.get_model_ids():
            spec = self.reg.get_model_spec(mid)
            for pname, domain in spec.parameters.items():
                val = spec.defaults[pname]
                self.assertTrue(domain.contains(val),
                                msg=f"{mid}.{pname}={val} not in domain")


if __name__ == "__main__":
    unittest.main()
