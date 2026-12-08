import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from scripts.grounded_runtime import runner as old_runner
from scripts.grounded_runtime_v2 import runtime
from scripts.grounded_runtime.budget import prior_spend, admission
from scripts.grounded_suite import read
from src.llm.memory import build_memory as old_memory, validate_evidence
from src.llm.parsing import constrain_evidence_schema
from src.registry import get_registry
from tests.test_grounded_runtime import FixtureClient, cached_executor


class InitializationRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = runtime.load_case('case_1120_42_target_2')
        cls.config = {**read(runtime.ROOT/'configs/grounded_stage1_v2.json'), 'backend': 'offline_fixture'}

    def test_initial_state_schema_and_evidence_reject_false_improvement(self):
        client = FixtureClient()
        agent = runtime.make_agent(self.bundle, client)
        messages = agent._build_messages([self.bundle.baseline], 23)
        memory = agent._memory
        self.assertEqual(memory['latest_review']['result_vs_incumbent'], 'initial_baseline')
        self.assertIsNone(memory['latest_review']['previous_best_id'])
        self.assertIsNone(memory['latest_review']['cv_delta_from_previous_best'])
        self.assertFalse(memory['latest_review']['has_previous_agent_plan'])
        schema = constrain_evidence_schema(agent._response_schema, memory)
        self.assertEqual(schema['properties']['reflection']['properties']['result_vs_incumbent']['enum'], ['initial_baseline'])
        decision = json.loads(client.chat(messages).text)
        validate_evidence(decision, memory)
        decision['reflection']['result_vs_incumbent'] = 'improved'
        with self.assertRaisesRegex(ValueError, 'Reflection mismatch'):
            validate_evidence(decision, memory)
        self.assertIn('no\npredecessor', messages[0]['content'])
        self.assertNotIn('reference_cv', json.dumps(messages))

    def test_real_feedback_still_compares_to_previous_incumbent(self):
        baseline = self.bundle.baseline
        next_result = replace(baseline, experiment_id='second', mean_cv_macro_f1=baseline.mean_cv_macro_f1+.01)
        entries = [{'status': 'executed', 'experiment_id': 'second', 'decision': {'hypothesis': 'test'}}]
        memory = runtime.build_memory([baseline, next_result], entries, 22, get_registry())
        review = memory['latest_review']
        self.assertEqual(review['phase'], 'feedback')
        self.assertEqual(review['result_vs_incumbent'], 'improved')
        self.assertEqual(review['previous_best_id'], baseline.experiment_id)
        self.assertTrue(review['has_previous_agent_plan'])
        failed = replace(next_result, status='failed', mean_cv_macro_f1=None)
        self.assertEqual(runtime.build_memory([baseline, failed], entries, 22, get_registry())['latest_review']['result_vs_incumbent'], 'failed')

    def test_v1_globals_and_contract_remain_unchanged(self):
        import src.proposers.llm_agent as original
        original_builder = original.build_memory
        runtime.make_agent(self.bundle, FixtureClient())
        self.assertIs(original.build_memory, original_builder)
        self.assertEqual(old_memory([self.bundle.baseline], [], 23, get_registry())['latest_review']['result_vs_incumbent'], 'improved')
        from scripts.attainable_target_gate import verify_hashes
        verify_hashes(runtime.ROOT, read(runtime.ROOT/'artifacts/week7/grounded_runner_v1/live_contract.json')['sources'])

    def test_pause_resume_initial_memory_and_terminal_no_calls(self):
        with tempfile.TemporaryDirectory() as td:
            first = FixtureClient()
            runtime.run_case(self.bundle, first, td, self.config, pause_after_slots=1, executor=cached_executor)
            self.assertFalse(first.messages)
            self.assertEqual(read(Path(td)/'memory.json')['latest_review']['result_vs_incumbent'], 'initial_baseline')
            second = FixtureClient()
            result = runtime.run_case(self.bundle, second, td, self.config, resume=True, executor=cached_executor)
            self.assertEqual(result['status'], 'target_met')
            self.assertEqual(len(second.messages), 1)
            entries = [json.loads(s) for s in (Path(td)/'decisions.jsonl').read_text().splitlines()]
            decision = next(e['decision'] for e in entries if e['source'] == 'llm')
            self.assertEqual(decision['reflection']['result_vs_incumbent'], 'initial_baseline')
            third = FixtureClient()
            again = runtime.run_case(self.bundle, third, td, self.config, resume=True,
                executor=lambda *a, **k: self.fail('Completed session trained again'))
            self.assertEqual(again, result)
            self.assertFalse(third.messages)

    def test_new_authorization_charges_probe_once_and_excludes_old_studies(self):
        self.assertEqual(float(prior_spend(runtime.ROOT, self.config)), .00312575)
        self.assertEqual(len(self.config['prior_ledgers']), 1)
        self.assertNotIn('request_policy', self.config['prior_ledgers'][0]['path'])
        self.assertEqual(admission(runtime.ROOT, self.config, [], 'case'), .108)


if __name__ == '__main__':
    unittest.main()
