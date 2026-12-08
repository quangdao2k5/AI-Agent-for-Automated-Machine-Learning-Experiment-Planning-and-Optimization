import unittest

from scripts.budget_pair_audit import balanced_frontier, cost_to_target


def point(call, score, spent, required):
    return {'calls': call, 'best_cv': score, 'upper_usd': spent,
            'known_usd': spent, 'admission_cap_usd': required}


def cases(costs):
    return [{'case_id': str(i), 'dataset': dataset, 'role': 'calibration', 'required_cap_usd': amount}
            for i, (dataset, amount) in enumerate(costs)]



class ReviewTests(unittest.TestCase):
    def test_paired_targets_first_hit_and_unreached(self):
        steps = [point(1, .61, .003, .009), point(2, .75, .006, .012), point(3, .8, .01, .02)]
        assert cost_to_target(.6, .65, steps)['calls'] == 2
        assert cost_to_target(.6, .79, steps)['admission_cap_usd'] == .02
        assert cost_to_target(.6, .9, steps) is None


    def test_reject_bad_curve(self):
        with self.assertRaises(ValueError):
            cost_to_target(.6, .9, [point(1, .7, .02, .01)])
        with self.assertRaises(ValueError):
            cost_to_target(.6, .9, [point(1, .7, .01, .02), point(2, .65, .02, .03)])


    def test_unreached_cases_stay_in_denominator(self):
        result = balanced_frontier(cases([('a', .01), ('b', None), ('c', .01)]))
        assert result['status'] == 'coverage_not_attained'
        assert result['candidate_cap_usd'] is None
        self.assertAlmostEqual(result['curve'][-1]['dataset_balanced_hit_rate'], 2/3)


    def test_no_dataset_reweight_by_repetitions(self):
        result = balanced_frontier(cases([('a', .01)] * 10 + [('b', .1), ('c', .1)]))
        assert result['candidate_cap_usd'] == .1
        self.assertAlmostEqual(result['curve'][1]['dataset_balanced_hit_rate'], 1/3)


    def test_rounding_and_small_dataset_gate(self):
        assert balanced_frontier(cases([('a', .02100001)]), min_datasets=1)['candidate_cap_usd'] == .022
        assert balanced_frontier(cases([('a', .01)]))['status'] == 'insufficient_dataset_coverage'


    def test_validation_and_duplicates_must_not_fit(self):
        rows = cases([('a', .01)])
        with self.assertRaises(ValueError):
            balanced_frontier(rows + rows)
        rows[0]['role'] = 'validation'
        with self.assertRaises(ValueError):
            balanced_frontier(rows)
