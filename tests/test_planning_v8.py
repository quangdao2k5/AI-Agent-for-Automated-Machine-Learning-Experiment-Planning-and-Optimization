import json
import unittest
from dataclasses import replace
from pathlib import Path

from scripts.planning_v8 import decision as v8
from src.schemas import ExperimentResult

BASE = Path('artifacts/quality_study_v1/sessions')


class FeedbackFactsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = json.loads((BASE/'openml_1068_seed_42/with_feedback/repeat_1/state.json').read_text())
        cls.history = [ExperimentResult.from_dict(r) for r in cls.state['results'][:19]]
        cls.metadata = cls.state['events'][0]['supplied']['dataset']

    def response(self, history=None, feedback=True):
        h = history or self.history
        _, schema, ctx = v8.build_request(h, self.metadata, feedback=feedback)
        # Existing next trial is legal and was not in its prefix.
        source = next(e for e in self.state['events'] if e['turn'] == 20 and e['status'] == 'executed')
        d = dict(source['decision'])
        d['observation'] = v8.observation(h, feedback)
        return d, schema, ctx

    def validate(self, d, schema, ctx, history=None):
        return v8.validate_response(json.dumps(d), schema, ctx, history or self.history,
                                    dataset='openml_1068', seed=42, experiment_id='probe')

    def test_latest_is_not_incumbent(self):
        facts = v8.decision_state(self.history)
        self.assertEqual(facts['latest_result']['experiment_id'], 'turn_19')
        self.assertEqual(facts['incumbent']['experiment_id'], 'turn_17')
        self.assertEqual(facts['latest_vs_previous_incumbent']['outcome'], 'worse')
        self.assertEqual(len(facts['paired_repeat_deltas']), 3)

    def test_reject_wrong_latest_or_outcome_or_incumbent(self):
        for field, wrong in [('latest_id', 'turn_17'), ('outcome', 'improved'), ('previous_incumbent_id', 'turn_18')]:
            d, schema, ctx = self.response(); d['observation'][field] = wrong
            with self.assertRaisesRegex(ValueError, 'Observation contradicts'):
                self.validate(d, schema, ctx)

    def test_no_metric_leak(self):
        a, sa, ca = v8.build_request(self.history, self.metadata, feedback=False)
        changed = [replace(r, status='error', mean_cv_macro_f1=.99, mean_train_macro_f1=.99,
                           cv_scores={'macro_f1':[.99]*9}, confusion_matrices=[[[1,2],[3,4]]]*9) for r in self.history]
        b, sb, cb = v8.build_request(changed, self.metadata, feedback=False)
        self.assertEqual((a,sa,ca), (b,sb,cb))
        _, sf, _ = v8.build_request(self.history, self.metadata, feedback=True)
        self.assertEqual(sa,sf)
        self.assertEqual(v8.observation(changed, False)['outcome'], 'unknown')

    def test_observation_does_not_validate_prose(self):
        d, schema, ctx = self.response(); d['reflection'] = 'This free text requires separate review.'
        _, _, audit = self.validate(d,schema,ctx)
        self.assertFalse(audit['free_text_verified'])
        self.assertEqual(audit['verified_observation']['latest_id'], 'turn_19')

    def test_duplicate_error_names_original(self):
        d,schema,ctx = self.response()
        d['config'] = v8.compact_config(self.history[16].config)
        with self.assertRaises(ValueError) as cm:
            self.validate(d,schema,ctx)
        error=json.loads(str(cm.exception))
        self.assertIn('turn_17', error['matching_experiment_ids'])
        self.assertIn('effective_config',error)

    def test_precision_and_recall_are_distinct(self):
        r=replace(self.history[0],confusion_matrices=[[[8,2],[1,3]]])
        facts=v8.metrics(r)
        self.assertAlmostEqual(facts['class_precision'][1],3/5)
        self.assertAlmostEqual(facts['class_recall'][1],3/4)

    def test_initial_and_failure(self):
        self.assertEqual(v8.observation(self.history[:1],True)['outcome'],'initial')
        h=self.history[:-1]+[replace(self.history[-1],status='error',mean_cv_macro_f1=None)]
        self.assertEqual(v8.observation(h,True)['outcome'],'failed')


if __name__ == '__main__':
    unittest.main()
