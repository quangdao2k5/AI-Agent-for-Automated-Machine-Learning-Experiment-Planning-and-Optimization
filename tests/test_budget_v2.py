import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock
from scripts.budget_v2.guard import admission, quote, MODEL
from scripts.budget_v2.client import RequestBudgetClient
from src.proposer import ProposerBudgetExhausted, ProposerFatalError

PROFILE={'model':MODEL,'encoding':'o200k_base','overhead_tokens':0}
CONFIG={'model':{'id':MODEL,'input':.25,'cached':.025,'output':2.,'context':58192,'reasoning_effort':'low'},
        'max_output_tokens':4000,'stage_cap_usd':1.,'shared_cap_usd':5.,'prior_ledgers':[], 'max_stage_api_attempts':20}
MESSAGES=[{'role':'user','content':'Propose a model.'}]
SCHEMA={'type':'object','properties':{},'required':[],'additionalProperties':False}

class BudgetTests(unittest.TestCase):
    def test_quote_responds_to_payload_not_global_context(self):
        q=quote(MESSAGES,SCHEMA,CONFIG,PROFILE)
        longer=quote([{'role':'user','content':'data '*1000}],SCHEMA,CONFIG,PROFILE)
        self.assertLess(q['reserved_usd'],longer['reserved_usd'])
        self.assertGreaterEqual(q['reserved_usd'],.008)
        self.assertLess(q['reserved_usd'],.022548)

    def test_case_stage_and_shared_caps(self):
        with TemporaryDirectory() as tmp:
            for key in ('case','stage','shared'):
                config={**CONFIG}
                cap=.5
                if key=='case':cap=.009
                else:config[key+'_cap_usd']=.009
                with self.assertRaises(ProposerBudgetExhausted):
                    admission(Path(tmp),config,[],'x',cap,{'reserved_usd':.01})
            self.assertEqual(admission(Path(tmp),CONFIG,[],'x',.01,{'reserved_usd':.01}),.01)

    def test_unknown_and_anomaly_block(self):
        for row in ({'status':'unknown'},{'status':'response','budget_anomaly':True}):
            with self.assertRaises(ProposerFatalError):
                admission(Path('.'),CONFIG,[row],'x',1,{'reserved_usd':.01})

    def test_model_and_negative_overhead_rejected(self):
        for profile in ({**PROFILE,'model':'other'},{**PROFILE,'overhead_tokens':-1}):
            with self.assertRaises(ValueError):quote(MESSAGES,SCHEMA,CONFIG,profile)

    def make_client(self, path):
        c=object.__new__(RequestBudgetClient)
        c.root=path;c.config=CONFIG;c.ledger=path/'ledger.jsonl';c.session='x'
        c.profile=PROFILE;c.case_cap=.2;c.model=MODEL;c.max_tokens=4000
        c._client=NS(chat=NS(completions=NS(create=Mock())))
        c.tracker=Mock();c.audit_callback=None
        return c

    def test_no_transport_when_cap_blocks(self):
        with TemporaryDirectory() as tmp:
            c=self.make_client(Path(tmp));c.case_cap=.001
            with self.assertRaises(ProposerBudgetExhausted):c.chat(MESSAGES,response_schema=SCHEMA)
            c._client.chat.completions.create.assert_not_called()
            self.assertFalse(c.ledger.exists())

    def test_timeout_retains_reservation_and_no_retry(self):
        with TemporaryDirectory() as tmp:
            c=self.make_client(Path(tmp));c._client.chat.completions.create.side_effect=TimeoutError()
            with self.assertRaises(ProposerFatalError):c.chat(MESSAGES,response_schema=SCHEMA)
            row=json.loads(c.ledger.read_text());self.assertEqual(row['status'],'unknown')
            with self.assertRaises(ProposerFatalError):c.chat(MESSAGES,response_schema=SCHEMA)
            self.assertEqual(c._client.chat.completions.create.call_count,1)

    def test_stop_file_blocks_before_transport(self):
        with TemporaryDirectory() as tmp:
            c=self.make_client(Path(tmp));(Path(tmp)/'STOP').write_text('review')
            with self.assertRaises(ProposerFatalError):c.chat(MESSAGES,response_schema=SCHEMA)
            c._client.chat.completions.create.assert_not_called()

    def test_success_saves_usage_and_returns_response(self):
        with TemporaryDirectory() as tmp:
            c=self.make_client(Path(tmp))
            c._client.chat.completions.create.return_value=NS(model=MODEL,id='ok',
                choices=[NS(finish_reason='stop',message=NS(content='{}',refusal=None))],
                usage=NS(prompt_tokens=10,completion_tokens=10,total_tokens=20,
                         prompt_tokens_details=None,completion_tokens_details=None))
            response=c.chat(MESSAGES,response_schema=SCHEMA)
            self.assertEqual(response.text,'{}')
            c.tracker.record.assert_called_once()
            self.assertFalse(json.loads(c.ledger.read_text())['budget_anomaly'])

    def test_underestimated_usage_is_saved_then_blocks(self):
        with TemporaryDirectory() as tmp:
            c=self.make_client(Path(tmp))
            c._client.chat.completions.create.return_value=NS(model=MODEL,id='r',choices=[],usage=NS(
                prompt_tokens=100000,completion_tokens=5000,prompt_tokens_details=None,completion_tokens_details=None))
            with self.assertRaises(ProposerFatalError):c.chat(MESSAGES,response_schema=SCHEMA)
            row=json.loads(c.ledger.read_text())
            self.assertEqual(row['status'],'response');self.assertTrue(row['budget_anomaly'])
            self.assertAlmostEqual(row['upper_cost_usd'],.035)
            with self.assertRaises(ProposerFatalError):c.chat(MESSAGES,response_schema=SCHEMA)
            self.assertEqual(c._client.chat.completions.create.call_count,1)

if __name__=='__main__':unittest.main()
