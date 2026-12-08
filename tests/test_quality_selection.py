import unittest
from types import SimpleNamespace
from scripts.quality_v1.selection import shortlist,confirmation_winner

class Config:
 def __init__(self, model, key):self.model_id=model;self.key=key
 def signature(self):return (self.model_id,self.key)

def result(name,model,score,status='success'):
 return SimpleNamespace(experiment_id=name,config=Config(model,name),mean_cv_macro_f1=score,status=status)

class SelectionTests(unittest.TestCase):
 def test_baseline_incumbent_and_diverse_family(self):
  h=[result('initial','lr',.5),result('best','rf',.8),result('near','rf',.79),result('other','svc',.7)]
  self.assertEqual([x.experiment_id for x in shortlist(h)],['best','initial','other'])
 def test_incumbent_baseline_not_duplicated(self):
  h=[result('initial','lr',.8),result('other','rf',.7)]
  self.assertEqual(len(shortlist(h)),2)
 def test_two_complete_repeats_and_stable_tie(self):
  a=result('a','lr',.8);b=result('b','rf',.7)
  self.assertIs(confirmation_winner([a,b],{'a':[.5,.7],'b':[.6,.6]}),a)
  self.assertIs(confirmation_winner([a,b],{'a':[.9,None],'b':[.6,.6]}),b)
  self.assertIsNone(confirmation_winner([a],{'a':[.9]}))

if __name__=='__main__':unittest.main()
