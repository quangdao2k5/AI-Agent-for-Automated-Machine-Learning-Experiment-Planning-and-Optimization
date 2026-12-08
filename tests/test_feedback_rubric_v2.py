from copy import deepcopy
import unittest

from scripts.feedback_rubric_v2 import applicability, blank_review, summarize, validate_review


def packet(feedback=True):
    context = {'experiment_feedback': [{'score': .7}] if feedback else None,
               'previous_plans': [], 'dataset': {'n': 100}}
    return {'sample_id': 's1', 'arm': 'with_feedback' if feedback else 'without_feedback',
            'context': context, 'decision': {'rationale': 'Try a larger leaf on small data'},
            'applicability': applicability(context)}


def reviewed(p):
    r = blank_review(p)
    r.update(status='reviewed', reviewer='test reviewer', reviewer_type='human', outcomes_visible_to_reviewer=False)
    for key in r['scores']:
        r['scores'][key] = 1
        r['evidence'][key] = {'decision_quote': 'larger leaf', 'context_pointer': 'dataset.n', 'reason': 'Test reason'}
    if p['arm'] == 'without_feedback':
        r['scores']['feedback'] = None
    return r



class ReviewTests(unittest.TestCase):
    def test_feedback_without_plan_is_still_scoreable(self):
        p = packet()
        assert p['applicability']['feedback'] == 'applicable'
        assert p['applicability']['plan_continuity'] == 'not_observable_no_previous_plan'
        validate_review(p, reviewed(p))


    def test_blind_arm_no_zero_feedback_or_invented_plan(self):
        p = packet(False)
        r = reviewed(p)
        validate_review(p, r)
        r['scores']['feedback'] = 0
        with self.assertRaises(ValueError):
            validate_review(p, r)
        r = reviewed(p)
        r['plan_continuity'] = 'followed_with_reason'
        with self.assertRaises(ValueError):
            validate_review(p, r)


    def test_quote_and_context_must_exist(self):
        p = packet()
        for field, value in [('decision_quote', 'a fabricated quotation'), ('context_pointer', 'unknown.field')]:
            r = reviewed(p)
            r['evidence']['grounding'][field] = value
            with self.assertRaises(ValueError):
                validate_review(p, r)


    def test_pending_is_not_zero_or_complete(self):
        p = packet()
        summary = summarize([p], [blank_review(p)])
        assert not summary['complete'] and summary['aggregates'] == [] and summary['reviewed_count'] == 0
        with self.assertRaises(ValueError):
            summarize([p], [])


    def test_all_fixed_samples_and_visibility_required(self):
        p = packet()
        r = reviewed(p)
        assert summarize([p], [r])['complete']
        with self.assertRaises(ValueError):
            summarize([p], [r, deepcopy(r)])
        r['outcomes_visible_to_reviewer'] = None
        with self.assertRaises(ValueError):
            validate_review(p, r)


    def test_cannot_hide_ignored_visible_feedback_as_na(self):
        p = packet()
        r = reviewed(p)
        r['scores']['feedback'] = None
        with self.assertRaises(ValueError):
            validate_review(p, r)
