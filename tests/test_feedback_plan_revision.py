import json

import unittest

from scripts.study_feedback_plan_revision import apply_revision, request

PREFIX = [f'p{i}' for i in range(16)]
DRAFT = [f'd{i}' for i in range(8)]
ACTIONS = {aid:{'config':dict(model_id='svc', hyperparameters={}, preprocessing={}, class_weight=None)}
           for aid in PREFIX + DRAFT + ['x','y','z']}


def plan(changes, value=None):
    return json.dumps(dict(changes=changes,evidence_id=PREFIX[0],observed_macro_f1=value,explanation='Keep broad coverage.'))


class PlanRevisionTest(unittest.TestCase):
    def test_only_feedback_field_differs_and_citation_must_match(self):
        obs = {a:{'macro_f1':.8} for a in PREFIX}
        blind, schema = request({},ACTIONS,PREFIX,DRAFT,None)
        visible, other = request({},ACTIONS,PREFIX,DRAFT,obs)
        assert schema==other and blind[0]==visible[0]
        a,b = (json.loads(messages[1]['content']) for messages in (blind,visible))
        assert a.pop('results') is None and b.pop('results')==obs and a==b
        for raw,observations in [(plan([]),obs),(plan([], .8),None),(plan([], .9),obs)]:
            with self.assertRaises(ValueError):
                apply_revision(raw,ACTIONS,PREFIX,DRAFT,observations)
        assert apply_revision(plan([],.8),ACTIONS,PREFIX,DRAFT,obs)[0]==DRAFT


    def test_no_repeated_trials_and_matching_slot_budget(self):
        change = {'remove':'d3','add':'x'}
        assert apply_revision(plan([change]),ACTIONS,PREFIX,DRAFT,None)[0][3]=='x'
        for wrong in [[change,change],[change,{'remove':'d2','add':'x'}],
                      [{'remove':'d2','add':'p2'}],[{'remove':'d2','add':'d1'}],
                      [change,{'remove':'d4','add':'y'},{'remove':'d5','add':'z'}]]:
            with self.assertRaises(ValueError):
                apply_revision(plan(wrong),ACTIONS,PREFIX,DRAFT,None)
