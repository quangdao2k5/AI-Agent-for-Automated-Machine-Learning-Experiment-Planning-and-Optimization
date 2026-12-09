import json
import unittest

from scripts.replay_studio_feedback import reconstruct
from scripts.studio_feedback import decision_request, summarize_batch, validate_plan


GOAL = {'metric':'recall', 'secondary':'precision', 'minimum':.7, 'mode':'maximize', 'target':None}


def trial(aid, family, recall, precision):
    return dict(id=aid, config={'model_id':family}, values=dict(recall=recall, precision=precision))


class StudioFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.trials = [trial('a', 'tree', .82, .8), trial('b', 'svc', .82, .8),
                       trial('a1', 'tree', .95, .69), trial('b1', 'svc', .89, .8)]
        self.previous = dict(after=2, planned_ids=['a1', 'b1'], plan=dict(choice='a', expected_min_score=.9))

    def test_forecast_checks_only_the_selected_family_and_requires_feasibility(self):
        feedback = summarize_batch(self.trials, GOAL, self.previous)
        self.assertEqual(feedback['leader_ids'], ['b1'])
        self.assertEqual(feedback['batch_best']['id'], 'b1')
        check = feedback['previous_check']
        self.assertEqual((check['status'], check['tested_variants']), ('missed', ['a1']))
        self.assertFalse(check['best_variant']['meets_secondary'])

    def test_partial_batch_preserves_uncertainty_until_a_measured_hit(self):
        latest = self.trials[:3]
        self.assertEqual(summarize_batch(latest, GOAL, self.previous)['previous_check']['status'], 'incomplete')
        latest[-1]['values']['precision'] = .7
        self.previous['plan']['expected_min_score'] = .95
        self.assertEqual(summarize_batch(latest, GOAL, self.previous)['previous_check']['status'], 'met')
        self.previous['plan']['expected_operator'] = '>'
        self.assertEqual(summarize_batch(latest, GOAL, self.previous)['previous_check']['status'], 'incomplete')

    def test_unmeasurable_forecasts_and_schedule_mismatch(self):
        del self.previous['plan']['expected_min_score']
        self.assertEqual(summarize_batch(self.trials, GOAL, self.previous)['previous_check']['status'], 'not_evaluable')
        self.previous['plan']['expected_min_score'] = .7
        self.trials[2]['config']['model_id'] = 'svc'
        self.assertEqual(summarize_batch(self.trials, GOAL, self.previous)['previous_check']['status'], 'not_evaluable')
        self.previous['planned_ids'].reverse()
        with self.assertRaises(ValueError):
            summarize_batch(self.trials, GOAL, self.previous)

    def test_tied_leaders_alternative_and_initial_decision(self):
        trials = self.trials[:3]
        feedback = summarize_batch(trials, GOAL, None)
        self.assertEqual(feedback['leader_ids'], ['a', 'b'])
        facts = {r['id']:r['values'] for r in trials}
        _, schema = decision_request(GOAL, 'search', list(facts), facts, feedback, None, 'search')
        plan = dict(choice='b', evidence='a', reason='Same feasible score.', expectation='Next variant improves.',
                    previous_result='no_prior_plan', choice_role='leader', expected_min_score=.83)
        validate_plan(plan, schema, feedback)
        validate_plan(dict(plan, choice='a1', choice_role='alternative'), schema, feedback)
        for change in (dict(choice='a1'), dict(previous_result='met'), dict(expected_min_score=True),
                       dict(expected_min_score=float('nan')), dict(expected_min_score=1.01)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_plan(dict(plan, **change), schema, feedback)

    def test_historical_errors_in_turn_16_are_detected(self):
        for case, leader, variant, status in (
            ('maternal_42', 'random_forest_1', 'random_forest_1', 'met'),
            ('ai4i_137', 'random_forest_2', 'decision_tree_1', 'missed'),
        ):
            with self.subTest(case=case):
                messages, schema, row = reconstruct(case)
                f = row['feedback']
                self.assertEqual(f['leader_ids'], [leader])
                self.assertEqual(f['batch_best']['id'], leader)
                self.assertEqual(f['previous_check']['best_variant']['id'], variant)
                self.assertEqual(f['previous_check']['status'], status)
                context = json.loads(messages[-1]['content'])
                self.assertEqual(set(context['measurements']), set(schema['properties']['choice']['enum']))
                self.assertEqual(len(context['measurements']), 16)
                self.assertNotIn('test', context)
                plan = dict(choice=row['original_turn16_choice'], evidence=variant, previous_result=status,
                            reason='Explore this family.', expectation='A competitive variant.',
                            choice_role='leader', expected_min_score=.8)
                with self.assertRaisesRegex(ValueError, 'rank'):
                    validate_plan(plan, schema, f)
                validate_plan(dict(plan, choice_role='alternative'), schema, f)
                with self.assertRaisesRegex(ValueError, 'forecast'):
                    validate_plan(dict(plan, choice_role='alternative', previous_result='no_prior_plan'), schema, f)
