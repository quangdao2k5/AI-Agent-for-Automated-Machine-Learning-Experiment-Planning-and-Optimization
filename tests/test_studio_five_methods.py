import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import studio_five_methods as study
from scripts.studio_comparison_protocol import ARMS, case_spec


class FiveMethodProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = case_spec('ilpd', 42)

    def exercise(self, arm, reversed_scores):
        ids = [a['id'] for a in self.case['actions']]
        requests = []

        def curve(aid):
            score = (ids.index(aid)+1)/(len(ids)+1)
            if reversed_scores:
                score = 1-score
            return [dict(cutoff=cut, values=dict(macro_f1=score-penalty))
                    for cut,penalty in ((.5,.001),(.25,0.))]

        def fake(case, folder, stage, choices, facts, feedback, previous, blind, audit):
            if blind:
                self.assertEqual(facts, {})
                self.assertIsNone(feedback)
                requests.append(study.blind_request(choices,previous))
                return dict(choice=choices[0],reason='probe',expectation='probe')
            if stage=='threshold':
                return {'choice':'0.5'}
            expected = feedback['previous_check']
            return dict(choice=choices[0], evidence=choices[0], reason='probe',expectation='probe',
                        expected_min_score=.5, previous_result=expected['status'] if expected else 'no_prior_plan',
                        choice_role='leader' if choices[0] in feedback['leader_ids'] else 'alternative')

        with tempfile.TemporaryDirectory() as tmp, patch.object(study, 'proposal', side_effect=fake):
            return study.evaluate_arm(self.case, arm, Path(tmp), curve, audit=False), requests

    def test_hidden_search_inputs_and_actions_do_not_depend_on_scores(self):
        left, requests = self.exercise('blind',False)
        right, other = self.exercise('blind',True)
        self.assertEqual(requests,other)
        self.assertEqual(len(requests),2)
        self.assertEqual(left['trial_ids'],right['trial_ids'])
        self.assertNotEqual(left['winner'],right['winner'])
        for messages,_ in requests:
            self.assertEqual(set(json.loads(messages[-1]['content'])),{'eligible','previous','objective'})

    def test_shared_warmup_distinct_trials_and_threshold(self):
        for arm in ARMS:
            with self.subTest(arm=arm):
                result,_ = self.exercise(arm,False)
                self.assertEqual(len(set(result['trial_ids'])),24)
                self.assertEqual(result['trial_ids'][:8],[a['id'] for a in self.case['actions'][:8]])
                self.assertEqual(result['cutoff'],.25)
                self.assertEqual(result['winner'],max(result['scores'],key=result['scores'].get))
                if arm=='feedback':
                    self.assertEqual(result['product_cutoff'],.5)
