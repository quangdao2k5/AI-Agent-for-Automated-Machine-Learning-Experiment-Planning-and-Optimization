import unittest
from scripts.audit_budget_partition_v3 import audit_profile


def row(did, seed, lo=None, hi=None):
    return {'data_id': did, 'dataset': str(did), 'seed': seed,
            'pair': {'p_low': lo, 'p_high': hi} if lo is not None else None}


class PartitionTests(unittest.TestCase):
    def test_exact_boundary_excludes_high(self):
        a = audit_profile([row(1, 42, .1, .2), row(2, 42, .2, .3)], [42], .2)
        self.assertEqual(a['maximum_matched_cases'], 1)
        self.assertEqual(a['old_boundary']['matched_datasets_all_seeds'], [2])

    def test_disjoint_datasets_cannot_be_fixed_by_moving_cut(self):
        a = audit_profile([row(d, s, lo, hi) for d, lo, hi in [(1,.1,.2),(2,.3,.4),(3,.5,.6)]
                           for s in (42,137,2026)], [42,137,2026], .25)
        self.assertEqual(a['maximum_matched_datasets_all_seeds'], 1)
        self.assertFalse(a['minimum_three_matched_datasets_possible'])

    def test_missing_seed_remains_in_denominator(self):
        a = audit_profile([row(1,42,.1,.4)], [42,137,2026], .2)
        self.assertEqual(a['expected_case_count'], 3)
        self.assertEqual(a['maximum_matched_datasets_all_seeds'], 0)
        self.assertEqual(a['datasets'][0]['reason'], 'missing_pair')

    def test_all_seeds_have_pairs_but_no_common_cut(self):
        a = audit_profile([row(1,42,.1,.2),row(1,137,.3,.4)], [42,137], .15)
        self.assertEqual(a['datasets'][0]['reason'], 'empty_intersection')
        self.assertEqual(a['maximum_matched_cases'], 1)

    def test_three_overlapping_datasets_pass_design_gate(self):
        a = audit_profile([row(d,s,.1+d*.01,.6) for d in (1,2,3) for s in (42,137)], [42,137], .4)
        self.assertTrue(a['minimum_three_matched_datasets_possible'])
        self.assertEqual(a['maximum_matched_cases'], 6)
        self.assertFalse(a['policy_activated'])

    def test_missing_pairs_are_not_synthetic_targets(self):
        a = audit_profile([row(1,42),row(1,137)], [42,137], .2)
        self.assertEqual(a['maximum_matched_cases'], 0)
        self.assertIsNone(a['datasets'][0]['intersection_lower_inclusive'])

    def test_invalid_intervals_and_duplicate_cases_fail(self):
        for rows in ([row(1,42,.2,.2)], [row(1,42,.3,.2)], [row(1,42,float('nan'),.4)],
                     [row(1,42,.1,.2),row(1,42,.1,.3)]):
            with self.assertRaises(ValueError):
                audit_profile(rows, [42], .2)


if __name__ == '__main__':
    unittest.main()
