import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
import unittest
from scripts import select_llm as s
from scripts.model_selection_client import SelectionClient
from src.proposer import ProposerBudgetExhausted, ProposerFatalError


class ModelSelectionTests(unittest.TestCase):
    def test_replay_reserves_before_call_not_after(self):
        rows=[{'status':'response','upper_cost_usd':.01,'cost_usd':.001}]*5
        assert s.prefix_count(rows,.04,.022548)==2


    def test_case_guard_blocks_transport(self):
        with TemporaryDirectory() as td:
            client=object.__new__(s.CappedClient)
            client.ledger=Path(td)/'ledger.jsonl';client.session='nano:c';client.case_cap=.01
            client.config={'model':{'input':.2,'output':1.25,'context':58192},'max_output_tokens':4000}
            with patch.object(SelectionClient,'chat') as transport:
                with self.assertRaises(ProposerBudgetExhausted):client.chat([],response_schema={'type':'object'})
                transport.assert_not_called()
                assert not client.ledger.exists()


    def test_transport_parameter_and_accounting(self):
        for effort in [None,'low']:
            self.check_transport(effort)


    def check_transport(self,effort):
        with TemporaryDirectory() as td:
            c=object.__new__(SelectionClient)
            c.root=Path(td);c.ledger=Path(td)/'ledger.jsonl';c.session='m:c';c.model='snapshot';c.max_tokens=4000
            c.config={'model':{'reasoning_effort':effort,'input':.4,'cached':.1,'output':1.6,'context':58192}}
            c.tracker=Mock();c.audit_callback=None;c._client=Mock()
            c._client.chat.completions.create.return_value=SimpleNamespace(model='snapshot',id='r',usage=SimpleNamespace(prompt_tokens=100,completion_tokens=50,total_tokens=150),choices=[SimpleNamespace(finish_reason='stop',message=SimpleNamespace(content='{}',refusal=None))])
            with patch('scripts.model_selection_client.admission',return_value=.03):
                c.chat([],response_schema={'type':'object'})
            kwargs=c._client.chat.completions.create.call_args.kwargs
            assert ('reasoning_effort' in kwargs)==(effort is not None)
            row=json.loads(c.ledger.read_text())
            assert row['status']=='response'
            self.assertAlmostEqual(row['upper_cost_usd'],.00012)


    def test_all_models_can_admit_first_call_under_smallest_cap(self):
        plan=s.read(s.PLAN)
        for spec in plan['models'].values():
            assert s.reservation({**plan['execution'],'model':spec})<=s.amount(.04)


    def test_global_budget_counts_unknown_prior_and_no_retry(self):
        from scripts.grounded_runtime.budget import admission
        config={'model':{'input':.2,'output':1.25,'context':58192},'max_output_tokens':4000,
                'stage_cap_usd':1,'shared_cap_usd':5,'max_stage_api_attempts':320}
        with patch('scripts.grounded_runtime.budget.prior_spend',return_value=s.amount(4.99)):
            with self.assertRaises(ProposerBudgetExhausted):admission(s.ROOT,config,[],'x')
        with patch('scripts.grounded_runtime.budget.prior_spend',return_value=s.amount(1)):
            with self.assertRaises(ProposerFatalError):admission(s.ROOT,config,[{'status':'unknown','reserved_usd':.03}],'x')
