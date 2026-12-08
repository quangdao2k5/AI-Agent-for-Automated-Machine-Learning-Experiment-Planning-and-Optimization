import unittest
from dataclasses import replace
from scripts.matched_v2.decision import build_request,canonical_feature_schema,feature_count
from scripts.quality_v1.feedback import response_schema
from scripts.matched_v1.decision import validate_shape
from src.registry import get_registry
from src.schemas import ExperimentConfig,ExperimentResult,PreprocessingConfig


class BoundaryRepairTests(unittest.TestCase):
    def setUp(self):
        cfg=ExperimentConfig('logistic_regression',{'C':1.},PreprocessingConfig())
        self.history=[ExperimentResult('initial_lr',cfg,'success',mean_cv_macro_f1=.6),
                      ExperimentResult('turn_02',cfg,'success',mean_cv_macro_f1=.5)]
        self.metadata={'n_features':3,'missing_values':{}}

    def test_same_schema_and_identifier_for_both_arms(self):
        a,sa,ca=build_request(self.history,self.metadata,feedback=True)
        b,sb,cb=build_request(self.history,self.metadata,feedback=False)
        self.assertEqual(sa,sb)
        self.assertEqual(a[0],b[0])
        self.assertEqual({k:v for k,v in ca.items() if k!='experiment_feedback'},
                         {k:v for k,v in cb.items() if k!='experiment_feedback'})
        changed=[replace(r,mean_cv_macro_f1=.99,status='error') for r in self.history]
        self.assertEqual(b,build_request(changed,self.metadata,feedback=False)[0])

    def test_old_reflection_id_rejected_by_schema_itself(self):
        _,schema,_=build_request(self.history,self.metadata,feedback=True)
        reflection=schema['properties']['reflection']
        validate_shape({'experiment_id':'turn_02','assessment':'Review','next_plan':'Plan'},reflection)
        with self.assertRaises(ValueError):
            validate_shape({'experiment_id':'initial_lr','assessment':'Review','next_plan':'Plan'},reflection)
        validate_shape(None,reflection)  # The no-feedback arm still uses the same schema.

    def test_alias_removal_preserves_every_distinct_feature_count(self):
        branches=response_schema(get_registry())['properties']['config']['anyOf']
        for branch in branches:
            if branch['properties']['model_id']['enum'][0] not in ('random_forest','extra_trees'):continue
            schema=branch['properties']['hyperparameters']['properties']['max_features']
            original=[v for b in schema['anyOf'] for v in b['enum']]
            for n in (1,2,3,18,21,31,100):
                fixed=canonical_feature_schema(schema,n)
                choices=[v for b in fixed['anyOf'] for v in b['enum']]
                counts=[feature_count(v,n) for v in choices]
                self.assertEqual(len(counts),len(set(counts)))
                self.assertEqual(set(counts),{feature_count(v,n) for v in original})


if __name__=='__main__':unittest.main()
