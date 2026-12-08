import unittest
from scripts.recover_quality_study import prepare
from scripts.grounded_runtime.budget import spend,amount
from scripts.grounded_suite import sha

class RecoveryBudgetTests(unittest.TestCase):
    def test_remaining_allowance_keeps_failed_request_reservation(self):
        for index in (28,35,36,37,38):
            c,s,source,state,rows,config,contract=prepare(index)
            self.assertEqual(amount(config['stage_cap_usd'])+spend(rows),amount(s['cap_usd']))
            self.assertEqual(config['max_stage_api_attempts']+len(rows),46)
            self.assertEqual(rows[-1]['status'],'unknown')
            self.assertGreater(rows[-1]['reserved_usd'],0)
            self.assertEqual(state['events'][-1],contract['failed_request'])
            self.assertEqual(sha(source/'state.json'),contract['parent_state_sha256'])
            self.assertEqual(sha(source/'ledger.jsonl'),contract['parent_ledger_sha256'])

if __name__=='__main__':unittest.main()
