import unittest
from dataclasses import replace
from tests.test_action_changes import ActionChangesTests
from scripts.action_changes_v2 import effective_key
from src.schemas import ExperimentConfig,PreprocessingConfig


class NumericIdentityTests(unittest.TestCase):
    def test_continuous_integer_float_are_equal(self):
        a=ExperimentConfig('svc',{'C':10,'gamma':'scale'},PreprocessingConfig())
        self.assertEqual(effective_key(a,{'n_features':3}),effective_key(replace(a,hyperparameters={'C':10.0,'gamma':'scale'}),{'n_features':3}))

    def test_different_continuous_values_not_rounded(self):
        a=ExperimentConfig('svc',{'C':10.,'gamma':'scale'},PreprocessingConfig())
        b=replace(a,hyperparameters={'C':10.000000001,'gamma':'scale'})
        self.assertNotEqual(effective_key(a,{'n_features':3}),effective_key(b,{'n_features':3}))

    def test_invalid_discrete_numeric_type_not_collapsed(self):
        a=ExperimentConfig('random_forest',{'max_features':1.0},PreprocessingConfig())
        effective_key(a,{'n_features':3})
        with self.assertRaises(ValueError):effective_key(replace(a,hyperparameters={'max_features':1}),{'n_features':3})


if __name__=='__main__':unittest.main()
