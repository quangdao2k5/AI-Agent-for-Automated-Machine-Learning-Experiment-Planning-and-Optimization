"""Week-4 contracts: guarded decisions, repair feedback, safe API and persistent loop."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import httpx
import openai

from src.data_manager import get_dataset_summary
from src.llm.client import LLMClient, LLMOutputError, MockLLMClient
from src.llm.parsing import build_response_schema, parse_llm_response
from src.llm.prompts import build_user_prompt
from src.proposer import ProposerFatalError
from src.proposers.llm_agent import LLMAgentProposer
from src.registry import get_registry
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.session import run_session
from src.storage import load_results


def decision(model='random_forest', refs=None):
    spec = get_registry().get_model_spec(model)
    return {'observation': 'The cited experiment has a measured CV score.',
            'hypothesis': 'A different complexity may improve validation performance.',
            'action_type': 'switch_model', 'rationale': 'Compare a different inductive bias.',
            'expected_outcome': 'CV macro-F1 may improve; verify it before accepting the hypothesis.',
            'conditional_plan': 'If improved, tune complexity; otherwise revise the hypothesis.',
            'evidence_ids': refs or ['known'], 'config': {
                'model_id': model, 'hyperparameters': dict(spec.defaults),
                'preprocessing': {'numeric_imputation': 'median', 'numeric_scaling': 'standard'},
                'class_weight': None}}


def first_result():
    cfg = ExperimentConfig('logistic_regression', {'C': 1.0}, PreprocessingConfig(), experiment_id='known')
    return ExperimentResult('known', cfg, 'success', mean_cv_macro_f1=0.0, mean_train_macro_f1=0.0)


class ScriptedClient(MockLLMClient):
    def chat(self, messages, temperature=None, response_schema=None):
        refs = re.findall(r'experiment_id=([0-9a-z]+)', messages[1]['content'])
        # First call is invalid, second fixes it; fourth repeats the prior RF
        # configuration so the real session must reject it and request a repair.
        choices = ['invalid', 'random_forest', 'decision_tree', 'random_forest', 'gaussian_nb']
        kind = choices[self._call_index]
        self.add_response('{invalid' if kind == 'invalid' else json.dumps(decision(kind, [refs[0]])))
        return super().chat(messages, temperature, response_schema)


class TestDecisionGuards(unittest.TestCase):
    def test_registry_schema_contains_eight_model_branches(self):
        schema = build_response_schema(get_registry())
        branches = schema['properties']['config']['anyOf']
        self.assertEqual(len(branches), 8)
        self.assertEqual({b['properties']['model_id']['enum'][0] for b in branches}, set(get_registry().get_model_ids()))
        self.assertFalse(schema['additionalProperties'])
        self.assertEqual(set(schema['required']), set(schema['properties']))

    def test_missing_reasoning_and_bad_action_are_rejected(self):
        for transform in (lambda d: d.pop('hypothesis'), lambda d: d.update(action_type='execute_code'),
                          lambda d: d.update(observation=''), lambda d: d.update(evidence_ids=[]),
                          lambda d: d.update(hypothesis=['not a string'])):
            data = decision()
            transform(data)
            self.assertIsNotNone(parse_llm_response(json.dumps(data), 'breast_cancer', 42).parse_error)

    def test_system_owned_fields_and_malformed_config_rejected(self):
        for value in ([], 'text', {'model_id': 'random_forest', 'seed': 137}):
            data = decision()
            data['config'] = value
            self.assertIsNotNone(parse_llm_response(json.dumps(data), 'breast_cancer', 42).parse_error)

    def test_nonfinite_json_is_rejected(self):
        data = decision()
        data['config']['hyperparameters']['max_depth'] = float('nan')
        self.assertIsNotNone(parse_llm_response(json.dumps(data), 'breast_cancer', 42).parse_error)

    def test_wrong_evidence_id_is_rejected(self):
        client = MockLLMClient([json.dumps(decision(refs=['invented']))])
        p = LLMAgentProposer('breast_cancer', 42, decision_version=1, llm_client=client)
        with self.assertRaisesRegex(ValueError, 'absent'):
            p.propose([first_result()], 9)

    def test_parse_error_is_in_next_repair_prompt(self):
        client = MockLLMClient(['bad JSON', json.dumps(decision())])
        p = LLMAgentProposer('breast_cancer', 42, decision_version=1, llm_client=client)
        with self.assertRaises(ValueError):
            p.propose([first_result()], 9)
        p.propose([first_result()], 9)
        self.assertIn('REJECTED', client.messages[-1][-1]['content'])
        self.assertIn('Invalid JSON', client.messages[-1][-1]['content'])

    def test_summary_must_be_development_only(self):
        with self.assertRaisesRegex(ValueError, 'development_only'):
            LLMAgentProposer('breast_cancer', 42, decision_version=1, llm_client=MockLLMClient(), dataset_summary={'scope': 'all_data'})
        summary = get_dataset_summary('breast_cancer', 42)
        self.assertEqual(summary['rows'], 455)
        prompt = build_user_prompt([first_result()], 9, summary)
        self.assertIn('455', prompt)
        self.assertIn('experiment_id=known', prompt)
        self.assertIn('0.0000', prompt)
        self.assertNotIn('N/A', prompt)


class TestPersistentAgentLoop(unittest.TestCase):
    def test_real_runner_with_mock_decisions_repairs_and_links_results(self):
        client = ScriptedClient()
        p = LLMAgentProposer('breast_cancer', 42, decision_version=1, llm_client=client)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            results = run_session(p, 'breast_cancer', 42, budget=4, results_root=root, timeout=0)
            folder = root / 'breast_cancer/llm_agent/seed_42'
            self.assertEqual(len(load_results(folder)), 4)
            self.assertTrue(all(r.status == 'success' for r in results))
            entries = [json.loads(line) for line in (folder/'decisions.jsonl').read_text().splitlines()]
            executed = [e for e in entries if e['status'] == 'executed']
            self.assertEqual([e['outcome']['experiment_id'] for e in executed], [r.experiment_id for r in results])
            self.assertEqual(sum(e['status'] == 'invalid_output' for e in entries), 1)
            self.assertEqual(sum(e['status'] == 'rejected' for e in entries), 1)
            self.assertEqual(json.loads((folder/'api_usage.json').read_text())['total_calls'], 5)
            self.assertIn('Previous decisions and their observed outcomes', client.messages[-1][2]['content'])
            self.assertIn('Duplicate', client.messages[-1][-1]['content'])
            manifest = json.loads((folder/'session.json').read_text())
            self.assertEqual(manifest['status'], 'completed')
            self.assertEqual(manifest['proposer']['dataset_summary_scope'], 'development_only')

    def test_fatal_api_failure_stops_without_consuming_remaining_slots(self):
        client = MockLLMClient()
        p = LLMAgentProposer('breast_cancer', 42, decision_version=1, llm_client=client)
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(client, 'chat', side_effect=ProposerFatalError('safe failure')) as call:
                with self.assertRaises(ProposerFatalError):
                    run_session(p, 'breast_cancer', 42, budget=10, results_root=Path(tmp), timeout=0)
            self.assertEqual(call.call_count, 1)
            folder = Path(tmp)/'breast_cancer/llm_agent/seed_42'
            manifest = json.loads((folder/'session.json').read_text())
            self.assertEqual(manifest['status'], 'interrupted')
            self.assertEqual(manifest['completed_slots'], 1)
            self.assertEqual(len(load_results(folder)), 1)
            self.assertEqual(json.loads((folder/'decisions.jsonl').read_text().splitlines()[-1])['status'], 'api_failed')
            self.assertTrue((folder/'api_usage.json').exists())


def response(finish_reason='stop', refusal=None):
    return SimpleNamespace(model='gpt-4o-mini-2024-07-18', id='resp_test',
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(decision()), refusal=refusal),
                                 finish_reason=finish_reason)],
        usage=SimpleNamespace(prompt_tokens=120, completion_tokens=50, total_tokens=170,
                              prompt_tokens_details=SimpleNamespace(cached_tokens=30)))


class TestAPIWrapper(unittest.TestCase):
    def setUp(self):
        self.transport = Mock()
        self.sdk = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=self.transport)))
        self.patch = patch('openai.OpenAI', return_value=self.sdk)
        self.factory = self.patch.start()
        self.addCleanup(self.patch.stop)
        self.client = LLMClient(model='gpt-4o-mini', api_key='test-key-never-log')

    def test_strict_schema_and_cached_usage(self):
        self.transport.return_value = response()
        schema = build_response_schema(get_registry())
        self.client.chat([{'role':'user','content':'JSON'}], response_schema=schema)
        kwargs = self.transport.call_args.kwargs
        self.assertTrue(kwargs['response_format']['json_schema']['strict'])
        self.assertFalse(kwargs['store'])
        self.assertEqual(self.factory.call_args.kwargs['max_retries'], 0)
        self.assertEqual(self.client.tracker.to_dict()['total_cached_prompt_tokens'], 30)
        self.assertEqual(self.client.tracker.total_tokens, 170)

    def test_truncation_and_refusal_are_counted_and_rejected(self):
        for resp in (response('length'), response(refusal='refused')):
            self.transport.return_value = resp
            with self.assertRaises(LLMOutputError):
                self.client.chat([])
        self.assertEqual(self.client.tracker.total_calls, 2)
        self.assertEqual(self.client.tracker.total_tokens, 340)

    def test_connection_retry_is_bounded_and_logged(self):
        err = openai.APIConnectionError(request=httpx.Request('POST','https://api.openai.com/v1/chat/completions'))
        self.transport.side_effect = [err, response()]
        with patch('src.llm.client.time.sleep') as sleep:
            self.client.chat([])
        self.assertEqual(sleep.call_count, 1)
        self.assertEqual(self.client.tracker.to_dict()['total_attempts'], 2)
        self.assertEqual(self.client.tracker.to_dict()['failed_attempts'], 1)

    def test_connection_exhaustion_does_not_retry_forever(self):
        self.transport.side_effect = openai.APIConnectionError(request=httpx.Request('POST','https://api.openai.com'))
        with patch('src.llm.client.time.sleep') as sleep:
            with self.assertRaises(ProposerFatalError):
                self.client.chat([])
        self.assertEqual(self.transport.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_auth_errors_are_safe_and_not_retried(self):
        req = httpx.Request('POST','https://api.openai.com/v1/chat/completions')
        err = openai.AuthenticationError('test-key-never-log', response=httpx.Response(401,request=req),body={})
        self.transport.side_effect = err
        with self.assertRaises(ProposerFatalError) as caught:
            self.client.chat([])
        self.assertEqual(self.transport.call_count, 1)
        self.assertNotIn('test-key-never-log', str(caught.exception))
        self.assertNotIn('test-key-never-log', json.dumps(self.client.tracker.call_log))

    def test_insufficient_quota_does_not_retry(self):
        err = openai.RateLimitError('quota', response=httpx.Response(429,request=httpx.Request('POST','https://api.openai.com')),
                                   body={'code':'insufficient_quota'})
        self.transport.side_effect = err
        with self.assertRaises(ProposerFatalError):
            self.client.chat([])
        self.assertEqual(self.transport.call_count, 1)
