import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from decimal import Decimal
from contextlib import redirect_stdout
import io

from scripts.grounded_runtime_v4 import decision,runtime
from scripts.grounded_runtime.budget import prior_spend
from scripts.grounded_suite import read
from src.registry import get_registry
from src.validator import validate_config
from src.proposer import ProposerFatalError
from tests.test_grounded_runtime import cached_executor
from tests.test_grounded_runtime_v3 import TypedFixtureClient


class DerivedFixtureClient(TypedFixtureClient):
    def chat(self,*args,**kwargs):
        response=super().chat(*args,**kwargs)
        data=json.loads(response.text);del data['change_summary']
        return replace(response,text=json.dumps(data))


class DerivedFactsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle=runtime.load_case('case_1120_42_target_2')
        cls.config={**read(runtime.ROOT/'configs/grounded_stage3_v4.json'),'backend':'offline_fixture'}

    def test_actual_rejected_proposals_are_valid_without_llm_bookkeeping(self):
        count=0
        for path in (runtime.ROOT/'artifacts/week7/grounded_stage2_v3/live').glob('*/decisions.jsonl'):
            for entry in map(json.loads,path.read_text().splitlines()):
                if not entry.get('error','').startswith('Changed components mismatch'):continue
                raw=copy.deepcopy(entry['decision']);del raw['change_summary']
                memory=json.loads(entry['messages'][1]['content'].split('\n',1)[1])['memory']
                parsed=decision.parse_wire(json.dumps(raw),'replay',42)
                self.assertIsNone(parsed.parse_error)
                self.assertTrue(validate_config(parsed.config).is_valid)
                checks=decision.validate_evidence(parsed.raw_json,memory)
                self.assertEqual(checks['change_summary_source'],'python_derived')
                self.assertIn('model',[c['component'] for c in checks['actual_changes']])
                count+=1
        self.assertEqual(count,16)

    def test_typed_plan_and_latest_binding_still_reject_invalid_content(self):
        client=DerivedFixtureClient();agent=runtime.make_agent(self.bundle,client)
        raw=json.loads(client.chat(agent._build_messages([self.bundle.baseline],23)).text)
        bad=copy.deepcopy(raw);bad['conditional_plan']['otherwise']='repeat_cv'
        self.assertIsNotNone(decision.parse_wire(json.dumps(bad),'data',42).parse_error)
        bad=copy.deepcopy(raw);bad['reflection']['reviewed_plan_experiment_id']='stale'
        with self.assertRaises(ValueError):decision.validate_evidence(bad,agent._memory)
        self.assertNotIn('change_summary',agent._response_schema['properties'])
        checks=decision.validate_evidence(raw,agent._memory)
        self.assertEqual(checks['attribution'],'joint_change')
        self.assertFalse(checks['llm_change_claim_checked'])

    def test_cooperative_stop_makes_no_transport_call_and_no_reservation(self):
        with tempfile.TemporaryDirectory() as td:
            client=object.__new__(runtime.StageClient);client.ledger=Path(td)/'ledger.jsonl'
            client._client=SimpleNamespace()
            (Path(td)/'STOP').touch()
            with self.assertRaisesRegex(ProposerFatalError,'Stage stopped'):client.chat([])
            self.assertFalse(client.ledger.exists())

    def test_run_resume_preserves_original_response_and_derived_facts(self):
        with tempfile.TemporaryDirectory() as td:
            client=DerivedFixtureClient()
            result=runtime.run_case(self.bundle,client,td,self.config,executor=cached_executor)
            self.assertEqual(result['status'],'target_met')
            entry=next(e for e in map(json.loads,(Path(td)/'decisions.jsonl').read_text().splitlines()) if e['source']=='llm')
            self.assertNotIn('change_summary',json.loads(entry['raw_response']))
            self.assertEqual(entry['evidence_validation']['change_summary_source'],'python_derived')
            client2=DerivedFixtureClient()
            again=runtime.run_case(self.bundle,client2,td,self.config,resume=True,
                executor=lambda *a,**k:self.fail('Completed session retrained'))
            self.assertEqual(result,again);self.assertFalse(client2.messages)

    def test_every_prior_ledger_is_still_charged(self):
        self.assertEqual(float(prior_spend(runtime.ROOT,self.config)),.4441725)
        self.assertEqual(len(self.config['prior_ledgers']),3)

    def test_stage_halts_before_next_case_after_repeated_invalid_outputs(self):
        import scripts.run_grounded_stage3 as stage
        catalog={e['request']['request_id']:e for e in read(runtime.ROOT/'configs/grounded_requests_v2.json')['cases']}
        bundles={key:SimpleNamespace(case=catalog[key],baseline=None) for key in self.config['allowed_case_ids']}
        with tempfile.TemporaryDirectory() as td, redirect_stdout(io.StringIO()):
            with patch.object(stage,'OUT',Path(td)), patch.object(stage,'load_case',side_effect=bundles.get), \
                 patch.object(stage,'make_agent',return_value=SimpleNamespace(_build_messages=lambda *a:[])), \
                 patch.object(stage,'source_hashes',return_value={}), \
                 patch.object(stage,'StageClient'), patch.object(stage.fcntl,'flock'), \
                 patch.object(stage,'prior_spend',return_value=Decimal('.4441725')), \
                 patch.object(stage,'run_case',return_value={'status':'invalid_output_stop'}) as run, \
                 patch('sys.argv',['run_grounded_stage3.py','--live']):
                stage.main()
            self.assertEqual(run.call_count,1)
            self.assertTrue((Path(td)/'STOP').exists())
            self.assertEqual(read(Path(td)/'stage_halt.json')['reason'],'invalid_output_stop')


if __name__=='__main__':unittest.main()
