import copy
import unittest
from scripts.operating_request_caps import choose_operating_caps


class OperatingCapTests(unittest.TestCase):
    def proposal(self, strict=None, successes=(2, 3, 4), scores=(.70, .75, .80)):
        rows = [{'group': 'fixture', 'cap_usd': cap, 'usable': True,
                 'quality_met': i < count, 'replay': {'best_cv': score}}
                for cap, count, score in zip((.12, .16, .24), successes, scores)
                for i in range(6)]
        return {'groups': {'fixture': strict}, 'evidence': rows}

    def test_preserves_original_passing_cap_even_if_larger_scores_higher(self):
        p = self.proposal(.16, (2, 5, 6))
        self.assertEqual(choose_operating_caps(p)['fixture']['operating_cap_usd'], .16)

    def test_fallback_prioritizes_success_then_score_and_does_not_claim_pass(self):
        p = self.proposal(None, (2, 4, 4))
        before = copy.deepcopy(p)
        selected = choose_operating_caps(p)['fixture']
        self.assertEqual(selected['operating_cap_usd'], .24)
        self.assertIsNone(selected['training_quality_cap_usd'])
        self.assertEqual(p, before)
        p = self.proposal(None, (4, 3, 3), (.7, .8, .9))
        self.assertEqual(choose_operating_caps(p)['fixture']['operating_cap_usd'], .12)

    def test_cheapest_exact_tie_and_rejects_incomplete_or_unknown_evidence(self):
        p = self.proposal(None, (4, 4, 4), (.8, .8, .8))
        self.assertEqual(choose_operating_caps(p)['fixture']['operating_cap_usd'], .12)
        p['evidence'][0]['usable'] = False
        with self.assertRaises(ValueError): choose_operating_caps(p)
        p['evidence'].pop()
        with self.assertRaises(ValueError): choose_operating_caps(p)

    def test_routing_reports_failure_without_claiming_quality_certification(self):
        from scripts.apply_request_budget import assign_operating_budget, assign_budget
        policy = {'status': 'prospectively_evaluated_operating_policy',
                  'classifier_version': 'objective-data-v1', 'version': 'fixture',
                  'model': 'fixture', 'max_ml_slots': 24,
                  'metadata_bounds': {'n_samples': [800,960], 'n_features': [2,80],
                                      'minority_fraction': [.1,.5], 'missing_fraction': [0,.15]},
                  'groups': {'maximize__numeric': {'operating_cap_usd': .16,
                      'quality_gate_passed': False, 'validation_successes': 2, 'validation_n': 3}}}
        request = {'objective': 'maximize', 'metric': 'macro_f1', 'constraints': {}}
        metadata = {'n_samples': 800, 'n_features': 16, 'minority_fraction': .5,
                    'missing_fraction': 0, 'has_categorical': False}
        result = assign_operating_budget(request, metadata, policy)
        self.assertEqual(result['session_cap_usd'], .16)
        self.assertEqual(result['mode'], 'best_effort')
        self.assertFalse(result['quality_gate_passed'])
        with self.assertRaises(ValueError): assign_budget(request, metadata, policy)
        with self.assertRaises(ValueError):
            assign_operating_budget(request, {**metadata, 'n_samples': 5000}, policy)


if __name__ == '__main__':
    unittest.main()
