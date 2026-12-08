import unittest
from dataclasses import replace
from scripts.prepare_budget_witness_v3 import signature,compile_public
from scripts.verify_budget_witness_v3 import score_pair
from scripts import grounded_suite,grounded_extension
from src.schemas import ExperimentConfig,PreprocessingConfig


class WitnessTests(unittest.TestCase):
    def test_same_public_config_after_seed_is_not_second_target(self):
        c=ExperimentConfig('decision_tree',{'max_depth':None,'min_samples_leaf':1},PreprocessingConfig())
        self.assertEqual(signature(c),signature(replace(c,seed=137,experiment_id='different')))
        self.assertNotEqual(signature(c),signature(replace(c,hyperparameters={'max_depth':5,'min_samples_leaf':1})))

    def test_two_scores_must_be_distinct_and_improve_baseline(self):
        candidates=[{'run_id':1,'status':'success','score':.7}, {'run_id':2,'status':'success','score':.7},
                    {'run_id':3,'status':'success','score':.5}]
        self.assertIsNone(score_pair(.6,candidates,.25))

    def test_failed_run_cannot_supply_target(self):
        rows=[{'run_id':1,'status':'success','score':.7},{'run_id':2,'status':'error','score':.9}]
        self.assertIsNone(score_pair(.6,rows,.25))

    def test_lower_higher_not_automatically_different_groups(self):
        rows=[{'run_id':1,'status':'success','score':.65},{'run_id':2,'status':'success','score':.69}]
        self.assertFalse(score_pair(.6,rows,.25)['crosses_old_boundary'])
        rows[1]['score']=.8
        p=score_pair(.6,rows,.25)
        self.assertTrue(p['crosses_old_boundary']);self.assertEqual(p['low_witness_run'],1)

    def test_public_duplicate_is_detected_without_training(self):
        a,_=compile_public(10592083,15,['x'],42)
        b,_=compile_public(10592102,15,['x'],42)
        self.assertEqual(signature(a),signature(b))

    def test_rejected_reference_restores_historical_source_paths(self):
        old=(grounded_suite.SOURCES,grounded_extension.SOURCES)
        with self.assertRaises(ValueError):compile_public(10439035,15,['x'],42)
        self.assertEqual(old,(grounded_suite.SOURCES,grounded_extension.SOURCES))


if __name__=='__main__':unittest.main()
