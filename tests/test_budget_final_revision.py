import unittest
from scripts.budget_repair_v4 import final_validation as f,analysis
from scripts.grounded_suite import read


class FinalRevisionTests(unittest.TestCase):
    def test_revisions_are_minimal_and_old_test_not_relabelled(self):
        r=read(f.BASE/'revised_caps.json');cal=read(f.OLD/'frozen_caps.json');old=read(f.OLD/'confirmation.json')
        for group,v in r['groups'].items():
            self.assertEqual(v['original_independent_test'],old['groups'][group])
            self.assertGreaterEqual(v['cap_usd'],v['old_cap_usd'])
            parts=[[x for x in d['rows'] if x['group']==group] for d in (cal,old)]
            for rows in parts:self.assertGreaterEqual(analysis.weighted_rate(rows,v['cap_usd'])['rate'],.8-1e-12)
            if v['revised']:
                self.assertTrue(any(analysis.weighted_rate(rows,v['cap_usd']-.001)['rate']<.8-1e-12 for rows in parts))

    def test_new_stage_fits_existing_total_without_double_counting(self):
        r=read(f.BASE/'revised_caps.json')
        self.assertAlmostEqual(r['previous_budget_usd'],3.57045875)
        self.assertLessEqual(r['previous_budget_usd']+9*f.CAP,f.TOTAL)
        self.assertEqual(len(set(f.PLAN)),3)
        self.assertTrue(set(f.PLAN).isdisjoint(f.study.CALIBRATION+f.study.CONFIRMATION))


if __name__=='__main__':unittest.main()
