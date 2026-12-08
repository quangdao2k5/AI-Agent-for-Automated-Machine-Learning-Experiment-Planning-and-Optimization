import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from scripts.run_budget_calibration import CalibrationClient, costs, dataset, achieved
from src.proposer import ProposerFatalError, ProposerBudgetExhausted
from src.data_manager import validate_cv_folds

class TestCalibration(unittest.TestCase):
    def test_confirmation_shares_the_original_envelope(self):
        from scripts.confirm_calibration_budget import confirmation_config
        original=json.loads(Path('configs/budget_calibration.json').read_text())
        for spent in (.1,.5,.70):
            c=confirmation_config(original,spent)
            self.assertLessEqual(spent+c['total_cap_usd']+c['prior_attempt_reserve_usd'],1.)
            self.assertLessEqual(c['total_cap_usd'],.10)
            self.assertEqual(c['session_cap_usd'],.05)
            self.assertEqual(len(c['models']),1)
            self.assertEqual(len(c['cases']),2)
            self.assertTrue(all(case['slots']==20 for case in c['cases']))
        self.assertTrue(all(c['slots']<=10 for c in original['cases']))
        with self.assertRaises(ValueError): confirmation_config(original,.77)

    def test_continuation_charges_unknown_reservation_to_both_guards(self):
        from scripts.continue_budget_calibration import bounded_costs
        rows=[{'session':'a','status':'response','cost_usd':.01,'upper_cost_usd':.02},
              {'session':'a','status':'unknown','reserved_usd':.08}]
        self.assertAlmostEqual(bounded_costs(rows),.01)
        self.assertAlmostEqual(bounded_costs(rows,conservative=True),.10)
        self.assertAlmostEqual(bounded_costs(rows,'a',conservative=True),.10)
        self.assertEqual(bounded_costs(rows,'b',conservative=True),0.)
        with self.assertRaises(ProposerFatalError):
            bounded_costs([{'session':'a','status':'unknown'}],conservative=True)
        c=object.__new__(CalibrationClient)
        c.spec={'context':100000,'input':.1,'output':.4};c.max_tokens=100
        c.session='a'
        with tempfile.TemporaryDirectory() as d:
            c.ledger=Path(d)/'ledger.jsonl'
            c.ledger.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            before=c.ledger.read_bytes()
            with patch('scripts.run_budget_calibration.costs',bounded_costs):
                for total,session in [(.105,1.),(1.,.105)]:
                    c.config={'max_api_attempts':14,'total_cap_usd':total,'session_cap_usd':session}
                    with self.assertRaises(ProposerBudgetExhausted): c.chat([])
            self.assertEqual(c.ledger.read_bytes(),before)

    def test_data_and_goals(self):
        for name in ['linear','moons','mixed','imbalanced','breast_cancer','high_dim','noisy']:
            X,y,folds,nums,cats=dataset(name,42)
            validate_cv_folds(folds,len(X),y)
            self.assertEqual(set(nums+cats),set(X.columns))
        self.assertIsNone(achieved({'goal':'search'},.9,.8,5))
        self.assertFalse(achieved({'goal':'improve','delta':.01},.805,.8,5))
        self.assertFalse(achieved({'goal':'target','target':.99},.9,.8,5))
        self.assertFalse(achieved({'goal':'valid'},.9,.8,1))

    def test_cost_guard_and_unknown_ledger(self):
        row={'session':'a','status':'response','cost_usd':.01,'upper_cost_usd':.02}
        self.assertEqual(costs([row]),.01)
        self.assertEqual(costs([row],conservative=True),.02)
        with self.assertRaises(ProposerFatalError): costs([{'session':'a','status':'unknown'}])
        c=object.__new__(CalibrationClient)
        c.spec={'context':1000000,'input':.1,'output':.4};c.max_tokens=4000
        c.config={'max_api_attempts':14,'total_cap_usd':.1,'session_cap_usd':.25};c.session='a'
        with tempfile.TemporaryDirectory() as d:
            c.ledger=Path(d)/'ledger.jsonl'
            with self.assertRaises(ProposerBudgetExhausted): c.chat([])
            self.assertFalse(c.ledger.exists())

    def test_reservation_survives_network_failure(self):
        from src.llm.client import LLMUsageTracker
        c=object.__new__(CalibrationClient)
        c.model='fixture';c.spec={'context':1000,'input':.1,'output':.4}
        c.max_tokens=100;c.config={'max_api_attempts':14,'total_cap_usd':1.,'session_cap_usd':.25}
        c.session='a';c.tracker=LLMUsageTracker();c.audit_callback=None
        create=SimpleNamespace(create=lambda **kwargs: (_ for _ in ()).throw(RuntimeError('secret')))
        c._client=SimpleNamespace(chat=SimpleNamespace(completions=create))
        with tempfile.TemporaryDirectory() as d:
            c.ledger=Path(d)/'ledger.jsonl'
            with self.assertRaisesRegex(ProposerFatalError,'API failed: RuntimeError'): c.chat([],response_schema={'type':'object'})
            self.assertEqual(json.loads(c.ledger.read_text())['status'],'unknown')
            with self.assertRaises(ProposerFatalError): c.chat([])

if __name__=='__main__':unittest.main()
