import json
import unittest

import numpy as np

from scripts import feedback_portfolio as policy
from scripts import portfolio_data as data


class FeedbackPortfolioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = data.case('glass', 42)
        cls.actions = {a['id']:a for a in cls.case['actions']}

    def test_only_feedback_sees_measured_scores(self):
        labels = np.array([0,1,0,1])
        def request(scores, visible):
            observation = policy.choose(labels, np.tile(scores,(3,1)))
            history = {k:observation for k in list(self.actions)[:8]}
            return policy.request(self.actions,history,self.case['profile'],None,visible)
        correct, wrong = ([.1,.9,.1,.9],[.9,.1,.9,.1])
        blind = request(correct,False)
        self.assertEqual(blind,request(wrong,False))
        self.assertNotEqual(request(correct,True),request(wrong,True))
        self.assertEqual(blind[1],request(correct,True)[1])
        self.assertIsNone(json.loads(blind[0][1]['content'])['measurements'])

    def test_family_votes_are_distinct_and_reference_only_completed_trials(self):
        measured = dict.fromkeys(list(self.actions)[:8])
        _,schema = policy.request(self.actions,measured,self.case['profile'],None,False)
        plan = dict(choice='ABCD',basis='initial_lr',reason='Dựa trên tám họ có sẵn.')
        self.assertEqual(policy.validate(json.dumps(plan),schema)[0],'ABCD')
        for invalid in [dict(plan,choice='AABC'),dict(plan,basis=list(self.actions)[11])]:
            with self.assertRaises(ValueError):
                policy.validate(json.dumps(invalid),schema)
        pending = policy.pending_by_family(self.actions,measured)
        self.assertEqual(len(set(k for v in pending.values() for k in v)),16)
        self.assertTrue(set(measured).isdisjoint(k for v in pending.values() for k in v))

    def test_weak_blend_falls_back_to_single_chosen_member(self):
        labels = np.array([0,1,0,1])
        predictions = {k:np.tile(labels if k=='a' else 1-labels,(3,1)) for k in 'abcde'}
        points = {k:policy.choose(labels,p) for k,p in predictions.items()}
        winner = policy.select(list(predictions),predictions,labels,points)
        self.assertEqual(winner['members'],['a'])
        self.assertIn('rejected_blend',winner)
        predictions = {k:predictions['a'] for k in predictions}
        winner = policy.select(list(predictions),predictions,labels,points)
        self.assertEqual(len(winner['members']),5)

    def test_rotations_are_not_independent_test_cases(self):
        board = np.array(list('xxxooobbb')).reshape(3,3)
        self.assertEqual(data.symmetry_key(board),data.symmetry_key(np.rot90(board).T))


class FeedbackDecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts import weighted_data
        cls.case=weighted_data.case('biomed',42)
        cls.actions={a['id']:a for a in cls.case['actions']}
        cls.labels=np.array([0,1,0,1])
        cls.correct=np.tile([.1,.8,.2,.9],(3,1))
        cls.wrong=1.-cls.correct

    def test_anchors_and_cutoffs_use_the_same_normalized_weights(self):
        from scripts import feedback_weighted as model
        history={k:policy.choose(self.labels,self.correct) for k in list(self.actions)[:8]}
        for i,p in enumerate(history.values()):
            p['cutoff']=.2+i*.05
        chosen=model.blend(self.actions,history,'D')
        np.testing.assert_allclose(chosen['weights'],[.1,.1,.1,.3,.1,.1,.1,.1])
        self.assertAlmostEqual(chosen['cutoff'],.8*.375+.2*.35)
        self.assertAlmostEqual(model.predict(chosen,{k:np.array([i]) for i,k in enumerate(history)})[0],3.4)

    def test_blind_cannot_see_ranks_winners_or_measurements(self):
        from scripts import feedback_weighted as model
        first={k:policy.choose(self.labels,self.correct) for k in list(self.actions)[:24]}
        second=dict(first,initial_lr=policy.choose(self.labels,self.wrong))
        for visible in (False,True):
            def request(points):
                return model.final_request(self.actions,points,self.case['profile'],None,visible)
            a,b=request(first),request(second)
            self.assertEqual(a==b,not visible)
            self.assertEqual(a[1],b[1])
            self.assertEqual(json.loads(a[0][1]['content'])['evidence'] is None,not visible)

    def test_feedback_drives_an_eligible_batch_and_an_anchor(self):
        from scripts import feedback_weighted as model
        def play(best):
            def decide(count,messages,schema):
                evidence=json.loads(messages[1]['content'])['evidence']
                fields=schema['properties']
                if count==24:
                    choice=evidence['ranking'][0]
                    basis=evidence['leaders'][choice]
                else:
                    basis=evidence['ranked'][0]
                    code='H' if basis=='gaussian_nb_0' else 'A'
                    choice=next(c for c in fields['choice']['enum'] if code in c)
                raw=dict(choice=choice,basis=basis,reason='Chọn theo thứ hạng CV')
                return policy.validate(json.dumps(raw),schema)[1]
            def measure(k):
                return policy.choose(self.labels,self.correct if k==best else self.wrong)
            return model.plan(self.actions,self.case['profile'],measure,True,decide)
        a,b=play('initial_lr'),play('gaussian_nb_0')
        for r in (a,b):
            self.assertEqual(len(set(r['trial_ids'])),24)
            self.assertTrue(set(r['selected']['members'])<=set(r['trial_ids']))
        self.assertNotEqual(a['trial_ids'],b['trial_ids'])
        self.assertEqual(a['selected']['anchor'],'A')
        self.assertEqual(b['selected']['anchor'],'H')

    def test_paired_options_hidden_with_same_legal_choices(self):
        from scripts import feedback_pair_choice as pairs
        history={k:policy.choose(self.labels,self.correct) for k in list(self.actions)[:24]}
        options=pairs.menu(self.actions,history,{k:self.correct for k in history},self.labels)
        self.assertEqual(len(options),36)
        a=pairs.request(self.actions,history,{},None,False,options)
        b=pairs.request(self.actions,history,{},None,True,options)
        self.assertEqual(a[1],b[1])
        self.assertIsNone(json.loads(a[0][1]['content'])['evidence'])

    def test_live_model_switch_preserves_all_budget_groups(self):
        from scripts import studio_web,studio_engine
        from unittest.mock import patch
        original=studio_engine.POLICY
        with patch.object(studio_engine,'POLICY',original):
            studio_web.configure_live_model()
            new=studio_engine.POLICY
            self.assertEqual(original['groups'],new['groups'])
            self.assertEqual(new['model']['id'],new['input_profile']['model'])
            self.assertEqual(new['model']['id'],'gpt-5.4-nano-2026-03-17')
        self.assertIs(original,studio_engine.POLICY)


class StackingTests(unittest.TestCase):
    def test_stack_uses_only_oof_scores_and_training_prevalence(self):
        from scripts import feedback_stack
        from sklearn.linear_model import LogisticRegression
        x=np.array([.2,.6,.3,.4,.6,.8])
        y=np.array([0,1,0,0,0,1])
        inputs={'left':np.array([x,x+.01,x-.01]),'right':np.tile(x[::-1],(3,1))}
        choice=feedback_stack.fit_combiner(['left','right'],inputs,y)
        self.assertAlmostEqual(choice['cutoff'],1/(1+np.sqrt(2)))
        self.assertEqual(choice['members'],['left','right'])
        ref=LogisticRegression(C=10,max_iter=2000).fit(np.column_stack([x,x[::-1]]),y)
        np.testing.assert_allclose(choice['coef'],ref.coef_[0])
        inputs['left'][1,1]=np.nan
        with self.assertRaises(ValueError):
            feedback_stack.fit_combiner(['left','right'],inputs,y)

    def test_stack_preserves_hidden_plan_with_changed_feedback(self):
        from scripts import feedback_stack
        from scripts import stack_confirmation_data as data
        case=data.case('moons',42)
        actions={a['id']:a for a in case['actions']}
        def replay(values,visible):
            received=[]
            def decide(count,messages,schema):
                received.append(messages)
                self.assertIn(count,(8,16))
                payload=json.loads(messages[1]['content'])
                self.assertEqual(payload['evidence'] is not None,visible)
                self.assertEqual(len(payload['tried']),count)
                return dict(choice='ABCD' if count==8 else 'EFGH',basis='initial_lr',reason='Kiểm tra')
            result=feedback_stack.plan(actions,case['profile'],lambda k:policy.choose(
                np.array([0,1,0,1]),np.tile(values,(3,1))),visible,decide)
            self.assertEqual(len(set(result['trial_ids'])),24)
            self.assertEqual(len(result['trace']),2)
            self.assertEqual(result['trace'][1]['families'],list(policy.family_codes(actions).values())[4:])
            return received
        good=[.1,.9,.1,.9]
        bad=good[::-1]
        self.assertEqual(replay(good,False),replay(bad,False))
        self.assertNotEqual(replay(good,True),replay(bad,True))

    def test_paired_permutation_matches_bruteforce(self):
        from itertools import product
        from scripts.audit_paired_choice import sign_flip
        for deltas in ([0,0,0],[.01,.01,-.005,0.],[.2,.25,.3,-.11,.015]):
            limit=abs(sum(deltas))-1e-12
            counts=sum(abs(sum(d*s for d,s in zip(deltas,signs)))>=limit
                       for signs in product((-1,1),repeat=len(deltas)))
            self.assertEqual(sign_flip(deltas),counts/2**len(deltas))
