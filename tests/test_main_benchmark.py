from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from scripts import main_benchmark as b
from scripts.run_grounded_stage import OfflineClient


class MainBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle=b.runtime.load_case('case_1063_42_maximize')
        cls.config=b.read(b.PLAN)['execution']

    def fake_executor(self,c,*args,**kwargs):
        return replace(self.bundle.baseline,config=c,experiment_id=c.experiment_id)

    def test_local_resume_matches_uninterrupted_ask_tell(self):
        for method in b.LOCAL:
            with self.subTest(method=method),TemporaryDirectory() as td:
                full=Path(td)/'full';resumed=Path(td)/'resumed';client=SimpleNamespace(method=method)
                b.runner.run_case(self.bundle,client,full,self.config,pause_after_slots=5,executor=self.fake_executor)
                b.runner.run_case(self.bundle,client,resumed,self.config,pause_after_slots=3,executor=self.fake_executor)
                b.runner.run_case(self.bundle,client,resumed,self.config,resume=True,pause_after_slots=5,executor=self.fake_executor)
                a=[b.ExperimentResult.from_dict(r).config.signature() for r in b.read_rows(full/'results.jsonl')]
                c=[b.ExperimentResult.from_dict(r).config.signature() for r in b.read_rows(resumed/'results.jsonl')]
                self.assertEqual(a,c)
                events=b.read(resumed/'local_journal.json')
                self.assertEqual(len([e for e in events if e['status']=='executed']),5)

    def test_blind_messages_and_schema_do_not_depend_on_outcomes(self):
        # The frozen CLI installs its wire parser and resume validator for its process.
        from src.proposers import llm_agent
        self.addCleanup(setattr, llm_agent, 'validate_decision_config', llm_agent.validate_decision_config)
        self.addCleanup(setattr, llm_agent, 'parse_llm_response', llm_agent.parse_llm_response)
        client=OfflineClient();client.method='llm_no_feedback'
        agent=b.make_agent(self.bundle,client)
        original=self.bundle.baseline
        changed=replace(original,mean_cv_macro_f1=0.123987654321,mean_train_macro_f1=0.987123456789,
                        status='error',error_message='PRIVATE_FAILURE_SENTINEL')
        before=agent._build_messages([original],23);schema=json.dumps(agent._response_schema,sort_keys=True)
        after=agent._build_messages([changed],23)
        self.assertEqual(before,after)
        self.assertEqual(schema,json.dumps(agent._response_schema,sort_keys=True))
        self.assertNotIn('PRIVATE_FAILURE_SENTINEL',json.dumps(after))
        self.assertNotIn('0.123987654321',json.dumps(after))
        self.assertNotIn('evidence',agent._response_schema['properties'])
        self.assertNotIn('reflection',agent._response_schema['properties'])

    def test_matrix_budget_fits_without_reusing_api_cost(self):
        plan=b.read(b.PLAN);policy=b.read(b.ROOT/plan['policy_path'])
        total=sum(2*policy['groups'][b.runtime.load_case(cid).case['group']]['cap_usd'] for cid in plan['case_ids'])
        self.assertAlmostEqual(total,2.28)
        self.assertLessEqual(b.amount(round(total,8))+b.prior_spend(b.ROOT,plan),b.amount(5))
        self.assertEqual(len(set(r['path'] for r in plan['prior_ledgers'])),len(plan['prior_ledgers']))


if __name__=='__main__':unittest.main()
