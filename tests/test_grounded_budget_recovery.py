import unittest
from scripts import finalize_grounded_budget_v2 as f

class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=f.read(f.PLAN)
        cls.old=f.ROOT/cls.plan['reuse_interrupted_calibration']
        cls.before=f.sha(cls.old/'ledger.jsonl')
        cls.audit=f.audit_stage(cls.old,write=False)
    def test_unknown_timeout_is_kept_at_full_reservation(self):
        self.assertEqual(self.audit['unknown_attempts'],1)
        self.assertAlmostEqual(self.audit['upper_usd']-self.audit['known_usd'],.022548)
        self.assertEqual(float(f.prior_spend(f.ROOT,self.plan)),.99735675)
        self.assertEqual(f.sha(self.old/'ledger.jsonl'),self.before)
    def test_interrupted_maximize_uses_full_conservative_cost(self):
        rows=f.audit_stage(f.ROOT/'artifacts/week7/grounded_stage3_v4',write=False)['cases']+self.audit['cases']
        policy=f.derive_policy(rows,self.plan)
        numeric=policy['maximize__numeric']
        evidence=next(e for e in numeric['evidence'] if e['case_id']=='case_1120_42_maximize')
        self.assertEqual(evidence['basis'],'interrupted_full_conservative_cost_not_95pct')
        self.assertEqual(evidence['needed_upper_usd'],.10905275)
        self.assertEqual(numeric['cap_usd'],.14)
    def test_no_completed_or_interrupted_case_is_reissued(self):
        old_ids={c['case_id'] for c in self.audit['cases']}
        self.assertFalse(old_ids&set(self.plan['calibration_ids']))
        self.assertEqual(len(self.plan['calibration_ids']),3)
        self.assertEqual(self.plan['execution']['api_timeout_seconds'],180)

if __name__=='__main__':unittest.main()
