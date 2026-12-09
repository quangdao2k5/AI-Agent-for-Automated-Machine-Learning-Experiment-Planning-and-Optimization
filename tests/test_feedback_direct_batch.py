import json
import unittest

from scripts.feedback_direct_batch import candidates, describe, request, rule_batch, validate


class DirectBatchTests(unittest.TestCase):
    def setUp(self):
        self.actions={}
        for variant in range(5):
            for i in range(8):
                family=f'f{i}'
                self.actions[f'{family}_{variant}']=dict(family=family, config=dict(hyperparameters={'depth':1+variant},class_weight=None))
        self.measured={aid:self.point(i/20) for i,aid in enumerate(list(self.actions)[:8])}
        self.profile={'train_rows':200}
        self.batch=list(self.actions)[-8:]

    def point(self,value):
        return dict(cutoff=.5,values={'macro_f1':value},repeats=[dict(macro_f1=value,TP=5,FN=2,TN=5,FP=1)])

    def test_blind_input_is_identical_after_score_reversal(self):
        prior=dict(batch=self.batch,probe=self.batch[0],expected_min_score=.8)
        before={**self.measured,**{a:self.point(.25) for a in self.batch}}
        after={a:self.point(1-p['values']['macro_f1']) for a,p in before.items()}
        after[prior['probe']]=self.point(.8)
        self.assertEqual(request(self.actions,before,self.profile,prior,False),request(self.actions,after,self.profile,prior,False))
        x,schema,out1=request(self.actions,before,self.profile,prior,True)
        _,schema2,out2=request(self.actions,after,self.profile,prior,True)
        self.assertEqual((out1,out2),('missed','met'))
        self.assertEqual(schema,schema2)
        self.assertEqual(schema,request(self.actions,before,self.profile,prior,False)[1])
        self.assertEqual(set(json.loads(x[1]['content'])['observations']),set(before))

    def test_unseen_late_variants_executable_directly_and_bad_evidence_rejected(self):
        allowed=candidates(self.actions,self.measured)
        self.assertEqual(describe(self.actions)[self.batch[0]],{'depth':5})
        plan=dict(batch=self.batch,probe=self.batch[0],basis=list(self.measured)[0],expected_min_score=.7,
                  previous_result='none',reason='Explore a different depth.')
        self.assertEqual(validate(json.dumps(plan),self.actions,allowed,self.measured,'none')[0],self.batch)
        for update in (dict(batch=self.batch[:-1]),dict(batch=self.batch[:-1]+self.batch[:1]),dict(probe='missing'),
                       dict(basis=self.batch[0]),dict(expected_min_score=True),dict(previous_result='met')):
            with self.subTest(update=update),self.assertRaises(ValueError):
                validate(json.dumps({**plan,**update}),self.actions,allowed,self.measured,'none')

    def test_rule_has_equal_budget_and_can_explore_a_less_tested_family(self):
        for _ in range(2):
            batch=rule_batch(self.actions,self.measured)
            self.assertEqual(len(set(batch)),8)
            self.assertGreaterEqual(len({self.actions[a]['family'] for a in batch}),3)
            self.assertTrue(set(batch).isdisjoint(self.measured))
            self.measured.update((aid,self.point(.5)) for aid in batch)
