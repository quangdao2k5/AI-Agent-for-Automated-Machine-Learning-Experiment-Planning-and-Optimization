import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import finalize_grounded_budget as f
from src.proposer import ProposerBudgetExhausted,ProposerFatalError

class CompletionTests(unittest.TestCase):
    def test_selection_has_three_calibration_cases_per_group_and_disjoint_datasets(self):
        plan=f.read(f.PLAN);catalog={c['request']['request_id']:c for c in f.read(f.ROOT/'configs/grounded_requests_v2.json')['cases']}
        old=f.read(f.ROOT/'configs/grounded_stage3_v4.json')['allowed_case_ids']
        from collections import Counter
        self.assertEqual(set(Counter(catalog[i]['group'] for i in old+plan['calibration_ids']).values()),{3})
        cal={catalog[i]['request']['dataset'] for i in old+plan['calibration_ids']}
        val={catalog[i]['request']['dataset'] for i in plan['validation_ids']}
        self.assertFalse(cal&val);self.assertEqual(len(val),6)
        self.assertEqual(len(set(catalog[i]['group'] for i in plan['validation_ids'])),6)
        self.assertEqual(float(f.prior_spend(f.ROOT,plan)),.72979175)

    def test_caps_retain_failures_and_never_fit_validation(self):
        plan=f.read(f.PLAN);groups=f.read(f.ROOT/'configs/grounded_partition_v1.json')['cost_caps_usd']
        rows=[]
        for g in groups:
            rows.append({'role':'calibration','group':g,'dataset':'d','case_id':g,'objective':'maximize' if g.startswith('maximize') else 'reach_target',
                         'baseline_cv':.5,'gain_cv':.1,'target_met':False,'first_hit':None,
                         'curve':[{'upper_usd':0,'calls':0,'best_cv':.5},{'upper_usd':.04,'calls':8,'best_cv':.6}]})
        out=f.derive_policy(rows,plan)
        self.assertTrue(all(r['cap_usd']==.07 for r in out.values()))
        rows[0]['role']='validation'
        with self.assertRaises(ValueError):f.derive_policy(rows,plan)

    def test_cap_prevents_transport_and_ledger_write(self):
        with tempfile.TemporaryDirectory() as td:
            client=object.__new__(f.CappedClient);client.config=f.read(f.PLAN)['execution']
            client.ledger=Path(td)/'ledger.jsonl';client.session='case';client.case_cap=.01
            with patch.object(f.runtime.StageClient,'chat') as transport:
                with self.assertRaises(ProposerBudgetExhausted):client.chat([],response_schema={'type':'object','properties':{}})
                transport.assert_not_called();self.assertFalse(client.ledger.exists())

    def test_large_payload_stops_before_transport(self):
        client=object.__new__(f.CappedClient)
        with patch.object(f.runtime.StageClient,'chat') as transport:
            with self.assertRaises(ProposerFatalError):client.chat([{'role':'user','content':'a'*50001}],response_schema={'type':'object','properties':{}})
            transport.assert_not_called()

    def test_old_audit_is_read_only_and_checks_real_data(self):
        out=f.ROOT/'artifacts/week7/grounded_stage3_v4';before=f.sha(out/'analysis.json')
        audited=f.audit_stage(out,write=False)
        self.assertEqual(audited['api_calls'],69);self.assertEqual(audited['claims_checked'],261)
        self.assertEqual(before,f.sha(out/'analysis.json'))

if __name__=='__main__':unittest.main()
