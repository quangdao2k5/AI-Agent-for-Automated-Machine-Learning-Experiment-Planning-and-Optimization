import unittest
from scripts.policy_json_adapter import canonical_hyperparameters
from src.registry import get_registry
from src.schemas import ExperimentConfig,PreprocessingConfig
from src.validator import validate_config

class WireAdapterTests(unittest.TestCase):
    def test_wire_one_means_unique_allowed_float_but_runtime_int_stays_invalid(self):
        reg=get_registry();hp=dict(reg.get_model_spec('random_forest').defaults);hp['max_features']=1
        self.assertFalse(validate_config(ExperimentConfig('random_forest',hp,PreprocessingConfig()),reg).is_valid)
        canonical=canonical_hyperparameters('random_forest',hp)
        self.assertIs(type(canonical['max_features']),float)
        self.assertEqual(canonical['max_features'],1.)
        self.assertTrue(validate_config(ExperimentConfig('random_forest',canonical,PreprocessingConfig()),reg).is_valid)
        self.assertIs(type(hp['max_features']),int)

    def test_does_not_coerce_strings_booleans_or_unknown_numeric_values(self):
        for value in (True,'1',.5,2):
            canonical=canonical_hyperparameters('random_forest',{'max_features':value})
            self.assertIs(type(canonical['max_features']),type(value))
            self.assertEqual(canonical['max_features'],value)

    def test_ambiguous_numeric_domain_is_rejected(self):
        from types import SimpleNamespace
        reg=SimpleNamespace(get_model_spec=lambda _:SimpleNamespace(parameters={'x':SimpleNamespace(choices=[1,1.])}))
        with self.assertRaises(ValueError):canonical_hyperparameters('fixture',{'x':1},reg)

if __name__=='__main__':unittest.main()
