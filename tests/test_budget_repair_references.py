import unittest
from unittest.mock import patch
from scripts.budget_repair_v4.references import legacy_tree_parameters,compile_reference,load
from scripts.measure_sonar_budget_references import compile_reference as sonar_compile,load as sonar_load


class ReferencesTests(unittest.TestCase):
    def test_gini_bound_exhaustive_small_nodes(self):
        for n in range(2,151):
            bound=2*(n-1)/(n*n)
            for k in range(1,n):
                self.assertGreaterEqual(2*k*(n-k)/(n*n)+1e-15,bound)

    def test_reject_weighted_or_effective_old_threshold(self):
        p={'criterion':'gini','class_weight':None,'presort':False,'min_impurity_split':1e-7}
        mapped,proof=legacy_tree_parameters(p,5300)
        self.assertNotIn('min_impurity_split',mapped)
        self.assertGreater(proof['minimum_positive_binary_gini'],1e-7)
        for changed in ({'class_weight':'balanced'},{'criterion':'entropy'},{'presort':True},
                        {'min_impurity_split':.1}):
            with self.assertRaises(ValueError):legacy_tree_parameters({**p,**changed},5300)

    def test_legacy_public_tree_keeps_full_configuration(self):
        X,_,_,_=load(59);cfg,ref=compile_reference(59,1836071,X,42)
        self.assertEqual(cfg.model_id,'decision_tree')
        self.assertEqual(cfg.hyperparameters,{'max_depth':None,'min_samples_leaf':1})
        self.assertIsNone(cfg.class_weight)
        self.assertEqual(cfg.preprocessing.numeric_scaling,'none')
        self.assertIn('legacy_tree_stop_proof',ref)

    def test_absent_imputer_is_not_accepted_for_missing_data(self):
        X,_,_,_=load(59);X=X.copy();X.iloc[0,0]=float('nan')
        with self.assertRaises(ValueError):compile_reference(59,1836071,X,42)

    def test_modern_sonar_params_not_changed_to_fit_registry(self):
        X,_,_,_=sonar_load()
        c,_=sonar_compile(10560793,X,137)
        self.assertEqual(c.hyperparameters,{'C':10,'gamma':.01})
        self.assertEqual(c.preprocessing.numeric_scaling,'standard')
        rf,_=sonar_compile(10595782,X,137)
        self.assertEqual(rf.hyperparameters['n_estimators'],100)
        self.assertEqual(rf.preprocessing.numeric_scaling,'none')


if __name__=='__main__':unittest.main()
