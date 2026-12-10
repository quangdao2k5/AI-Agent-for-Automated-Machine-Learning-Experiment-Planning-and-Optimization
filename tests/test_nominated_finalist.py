import json
import unittest

import numpy as np

from scripts import feedback_direct_batch
from scripts import nominated_finalist_data as data
from scripts import nominated_finalist_planner as planner
from scripts import study_nominated_finalist as study


class NominatedFinalistTests(unittest.TestCase):
    def test_nominee_has_a_slot_and_ties_keep_leader(self):
        points={'leader':{'cutoff':.5},'alternative':{'cutoff':.4}}
        values={'leader':np.array([.1,.4,.9,.4]),'alternative':np.array([.1,.45,.65,.55])}
        labels=[0,0,1,0]
        options,best=study.choose_finalists('leader','alternative',.60,points,values.get,labels)
        self.assertEqual(len(options),3)
        self.assertEqual(best['id'],'leader')
        values['leader'][1]=.7
        _,best=study.choose_finalists('leader','alternative',.60,points,values.get,labels)
        self.assertEqual((best['id'],best['cutoff']),('alternative',.60))

    def test_blind_messages_ignore_scores_and_forecast_outcomes(self):
        profile={'n_features':4,'minority_fraction':.4}
        actions={f'svc_{i}':dict(family='svc',config=dict(hyperparameters={'C':i+1},class_weight=None)) for i in range(20)}
        prefix=list(actions)[:12]
        prior={'basis':prefix[0],'probe':prefix[-1],'expected_min_score':.5}
        def measured(s):
            return {a:dict(values={'macro_f1':s},cutoff=.5,repeats=[dict(macro_f1=s,TP=5,TN=5,FN=2,FP=2)]) for a in prefix}
        self.assertEqual(planner.request(actions,measured(.4),profile,prior,False),
                         planner.request(actions,measured(.7),profile,prior,False))
        msg,schema,status=planner.request(actions,measured(.7),profile,prior,True)
        self.assertEqual(status,'met')
        self.assertEqual(list(json.loads(msg[1]['content'])['cv']),prefix)
        self.assertEqual(schema,planner.request(actions,measured(.7),profile,prior,False)[1])
        pool=feedback_direct_batch.candidates(actions,measured(.7))
        valid=dict(batch=pool[:4],basis=prefix[-1],probe=pool[1],expected_min_score=.7,previous_result=status,cutoff=.6,reason='Test alternative.')
        self.assertEqual(planner.validate(json.dumps(valid),pool,measured(.7),status)[0],pool[:4])
        with self.assertRaises(ValueError):
            planner.validate(json.dumps(dict(valid,probe=pool[4])),pool,measured(.7),status)

    def test_all_test_rows_used_once_and_absent_from_search_and_judge(self):
        for name in data.SOURCES:
            test_indices=[]
            for seed in data.SEEDS:
                X,_,parts,_=data.partitions(name,seed)
                self.assertFalse(set(parts['test']) & set(parts['search']) or set(parts['judge']) & set(parts['search'])
                                 or set(parts['test']) & set(parts['judge']))
                test_indices.extend(parts['test'])
            self.assertEqual(sorted(test_indices),list(range(len(X))))
