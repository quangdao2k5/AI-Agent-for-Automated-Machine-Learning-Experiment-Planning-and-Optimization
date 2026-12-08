import unittest
from dataclasses import replace
from src.schemas import ExperimentResult,ExperimentConfig,PreprocessingConfig
from src.registry import get_registry
from scripts.quality_v1.feedback import context,response_schema,validate_evidence

class MatchedFeedbackTests(unittest.TestCase):
 def setUp(self):
  self.r=ExperimentResult(experiment_id='e',config=ExperimentConfig('logistic_regression',{'C':1},PreprocessingConfig(),experiment_id='e'),status='success',mean_cv_macro_f1=.6,std_cv_macro_f1=.1,mean_train_macro_f1=.8)
 def test_blind_invariant_to_every_outcome(self):
  changed=replace(self.r,status='error',mean_cv_macro_f1=.99,mean_train_macro_f1=.99,std_cv_macro_f1=.001,error_message='outcome secret',cv_scores={'macro_f1':[.99]*3})
  self.assertEqual(context([self.r],{},23,feedback=False),context([changed],{},23,feedback=False))
  self.assertNotEqual(context([self.r],{},23,feedback=True),context([changed],{},23,feedback=True))
 def test_only_feedback_field_differs_and_metadata_test_is_removed(self):
  a=context([self.r],{'test_macro_f1':.99,'n_features':4},23,feedback=True);b=context([self.r],{'test_macro_f1':.99,'n_features':4},23,feedback=False)
  self.assertEqual({k:v for k,v in a.items() if k!='experiment_feedback'},{k:v for k,v in b.items() if k!='experiment_feedback'})
  self.assertNotIn('test_macro_f1',str(a));self.assertIn('config',response_schema(get_registry())['properties'])
 def test_false_claims_and_blind_claims_rejected(self):
  response={'evidence':[{'experiment_id':'e','metric':'mean_cv_macro_f1','value':.6}],'reflection':None}
  self.assertEqual(validate_evidence(response,context([self.r],{},23,feedback=True))['structured_claims_checked'],1)
  with self.assertRaises(ValueError):validate_evidence(response,context([self.r],{},23,feedback=False))
  response['evidence'][0]['value']=.9
  with self.assertRaises(ValueError):validate_evidence(response,context([self.r],{},23,feedback=True))

if __name__=='__main__':unittest.main()
