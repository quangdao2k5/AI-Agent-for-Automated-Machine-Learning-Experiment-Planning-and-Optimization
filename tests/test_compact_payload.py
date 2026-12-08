"""Cost optimization must preserve facts, constraints, resume and blind isolation."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.audit import audit_session
from src.llm.client import COST_MODEL, LLMClient, LLMResponse, MockLLMClient
from src.llm.memory import build_memory, validate_evidence
from src.llm.parsing import build_response_schema, constrain_evidence_schema
from src.llm.payload import (pack_memory, unpack_memory, pack_configs, unpack_configs,
                             factor_schema, rejection_data)
from src.proposer import ProposerBudgetExhausted, ProposerFatalError
from src.proposers.llm_agent import LLMAgentProposer
from src.proposers.no_feedback import NoFeedbackProposer
from src.registry import get_registry
from src.session import run_session
from test_week5_memory_resume import result, make_decision
from test_week6 import fake_run, BlindMock


def expand(schema):
    def walk(value):
        if isinstance(value, list): return [walk(v) for v in value]
        if not isinstance(value, dict): return value
        if '$ref' in value: return walk(schema['$defs'][value['$ref'].split('/')[-1]])
        return {k: walk(v) for k, v in value.items() if k != '$defs'}
    return walk(schema)


class CompactMock(MockLLMClient):
    def chat(self, messages, temperature=None, response_schema=None):
        memory = unpack_memory(json.loads(messages[1]['content'].split('\n', 1)[1])['memory'])
        self.add_response(json.dumps(make_decision(memory)))
        return super().chat(messages, temperature, response_schema)


class TestEncoding(unittest.TestCase):
    def test_all_saved_requests_preserve_facts_and_schema(self):
        root = Path(__file__).resolve().parents[1] / 'artifacts/week7/cost_probe_20261023/sessions/breast_cancer'
        checked = 0
        for method in ('llm_agent', 'llm_no_feedback'):
            for line in (root / method / 'seed_42/decisions.jsonl').read_text().splitlines():
                entry = json.loads(line)
                if entry.get('source') != 'llm': continue
                if method == 'llm_agent':
                    memory = json.loads(entry['messages'][1]['content'].split('\n', 1)[1])['memory']
                    self.assertEqual(unpack_memory(pack_memory(memory)), memory)
                    self.assertEqual(validate_evidence(entry['decision'], memory),
                                     validate_evidence(entry['decision'], unpack_memory(pack_memory(memory))))
                else:
                    configs = json.loads(entry['messages'][1]['content'])['observation']['tried_configs']
                    self.assertEqual(unpack_configs(pack_configs(configs)), configs)
                self.assertEqual(expand(factor_schema(entry['response_schema'])), entry['response_schema'])
                checked += 1
        self.assertEqual(checked, 44)

    def test_missing_zero_and_failed_metrics_not_invented(self):
        rows = [result('one', 0, 0), result('failed')]
        rows[-1].status = 'error'; rows[-1].mean_cv_macro_f1 = None
        memory = build_memory(rows, [], 18, get_registry())
        self.assertEqual(unpack_memory(pack_memory(memory)), memory)
        for table in ({'columns': [], 'rows': [[1]]},
                      {'columns': pack_configs([])['columns'], 'rows': [[1]]}):
            with self.assertRaises(ValueError): unpack_configs(table)

    def test_invalid_metric_claims_still_rejected(self):
        memory = build_memory([result()], [], 19, get_registry())
        for field, value in [('value', .999), ('metric', 'invented'), ('experiment_id', 'future')]:
            decision = make_decision(memory); decision['evidence'][0][field] = value
            with self.assertRaises(ValueError):
                validate_evidence(decision, unpack_memory(pack_memory(memory)))

    def test_all_model_constraints_preserved(self):
        registry = get_registry()
        for version in (2, 3):
            schema = build_response_schema(registry, decision_version=version)
            if version == 2:
                schema = constrain_evidence_schema(schema, build_memory([result()], [], 19, registry))
            compact = factor_schema(schema)
            self.assertEqual(expand(compact), schema)
            self.assertEqual(len(compact['properties']['config']['anyOf']), 8)
            self.assertLess(len(json.dumps(compact)), len(json.dumps(schema)))

    def test_duplicate_retry_contains_exact_config_without_outcomes(self):
        history = [result()]
        entry = {'status': 'rejected', 'rejection_reason': 'Duplicate configuration (including registry defaults)',
                 'proposed_config': history[0].config.to_dict()}
        retry = rejection_data([entry], history, get_registry(), blind=True)
        self.assertEqual(retry['matching_history_indices'], [0])
        self.assertEqual(retry['rejected_config']['hyperparameters']['C'], 1.0)
        changed = copy.deepcopy(history)
        changed[0].mean_cv_macro_f1 = .991234; changed[0].status = 'timeout'
        changed[0].error_message = 'secret_results'; changed[0].experiment_id = 'secret_id'
        self.assertEqual(retry, rejection_data([entry], changed, get_registry(), blind=True))
        self.assertNotIn('secret', json.dumps(retry))


class TestCompactSessions(unittest.TestCase):
    def test_resume_and_audit_both_variants_and_reject_tampering(self):
        for cls, client in ((LLMAgentProposer, CompactMock), (NoFeedbackProposer, BlindMock)):
            with self.subTest(method=cls.__name__), tempfile.TemporaryDirectory() as tmp:
                def agent(): return cls('breast_cancer', 42, llm_client=client(), payload_version=2)
                with patch('src.session.run_experiment', side_effect=fake_run):
                    first = run_session(agent(), 'breast_cancer', 42, 4, results_root=Path(tmp), timeout=0, stop_after=2)
                    final = run_session(agent(), 'breast_cancer', 42, 4, results_root=Path(tmp), timeout=0, resume=True)
                folder = Path(tmp) / 'breast_cancer' / agent().name / 'seed_42'
                self.assertEqual(first[0].experiment_id, final[0].experiment_id)
                self.assertEqual(audit_session(folder)['api_response_count'], 3)
                entries = [json.loads(s) for s in (folder/'decisions.jsonl').read_text().splitlines()]
                entries[-1]['messages'][1]['content'] += ' invented feedback'
                (folder/'decisions.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in entries))
                with self.assertRaises(ValueError): audit_session(folder)

    def test_retry_after_duplicate_can_resume_and_audit(self):
        class DuplicateOnce(CompactMock):
            def chat(self, messages, temperature=None, response_schema=None):
                if not self.tracker.total_calls:
                    memory = unpack_memory(json.loads(messages[1]['content'].split('\n', 1)[1])['memory'])
                    decision = make_decision(memory)
                    decision['config'] = memory['tried_configs'][0]['config']
                    self.add_response(json.dumps(decision))
                    return MockLLMClient.chat(self, messages, temperature, response_schema)
                return super().chat(messages, temperature, response_schema)
        with tempfile.TemporaryDirectory() as tmp, patch('src.session.run_experiment', side_effect=fake_run):
            client = DuplicateOnce()
            agent = LLMAgentProposer('breast_cancer', 42, llm_client=client, payload_version=2)
            run_session(agent, 'breast_cancer', 42, 3, results_root=Path(tmp), timeout=0, stop_after=2)
            resumed = LLMAgentProposer('breast_cancer', 42, llm_client=CompactMock(), payload_version=2)
            run_session(resumed, 'breast_cancer', 42, 3, results_root=Path(tmp), timeout=0, resume=True)
            self.assertEqual(json.loads(client.messages[1][-1]['content'])['matching_history_indices'], [0])
            self.assertEqual(audit_session(Path(tmp)/'breast_cancer/llm_agent/seed_42')['duplicate_proposals'], 1)

    def test_blind_counterfactual_outcomes_do_not_change_compact_request(self):
        agent = NoFeedbackProposer('breast_cancer', 42, llm_client=BlindMock(), payload_version=2)
        history = [result()]
        first = agent._build_messages(history, 19)
        changed = copy.deepcopy(history)
        changed[0].mean_cv_macro_f1 = .123456789; changed[0].status = 'failed'
        changed[0].error_message = 'secret'; changed[0].confusion_matrices = [[[0, 999], [999, 0]]]
        self.assertEqual(first, agent._build_messages(changed, 19))


class TestUSDCap(unittest.TestCase):
    def client(self, cap=.05):
        return LLMClient(model=COST_MODEL, api_key='test-placeholder', require_model_match=True,
                         max_session_cost_usd=cap)

    def test_reserve_blocks_before_network_even_when_actual_spend_below_cap(self):
        client = self.client(.02)  # Full-window reservation is .0204.
        with patch.object(client._client.chat.completions, 'create') as create:
            with self.assertRaises(ProposerBudgetExhausted): client.chat([])
            create.assert_not_called()

    def test_guard_rebuilds_from_ledger_ignoring_cache_discount(self):
        client = self.client(.03)
        client.tracker.record(LLMResponse('', prompt_tokens=100000, cached_prompt_tokens=100000,
                                         completion_tokens=1000, total_tokens=101000, model=COST_MODEL))
        with patch.object(client._client.chat.completions, 'create') as create:
            with self.assertRaises(ProposerBudgetExhausted): client.chat([])
            create.assert_not_called()

    def test_unknown_usage_or_model_mismatch_stops(self):
        for row in ({'status': 'unknown'}, {'status': 'error'}, {'status': 'response', 'model': 'other'}):
            client = self.client(); client.tracker.call_log = [row]
            with patch.object(client._client.chat.completions, 'create') as create:
                with self.assertRaises(ProposerBudgetExhausted): client.chat([])
                create.assert_not_called()

    def test_reservation_durable_before_dispatch_and_interrupt_fails_closed(self):
        client = self.client(); snapshots = []
        client.audit_callback = lambda: snapshots.append(copy.deepcopy(client.tracker.call_log))
        with patch.object(client._client.chat.completions, 'create', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt): client.chat([])
        self.assertEqual(snapshots[0][0]['status'], 'unknown')
        resumed = self.client(); resumed.tracker.call_log = snapshots[-1]
        with self.assertRaises(ProposerBudgetExhausted): resumed._check_budget()

    def test_success_replaces_reservation_and_keeps_actual_usage(self):
        client = self.client()
        response = SimpleNamespace(usage=SimpleNamespace(prompt_tokens=100, completion_tokens=10,
            total_tokens=110, prompt_tokens_details=SimpleNamespace(cached_tokens=0)), model=COST_MODEL,
            id='fixture', choices=[SimpleNamespace(finish_reason='stop', message=SimpleNamespace(content='{}', refusal=None))])
        with patch.object(client._client.chat.completions, 'create', return_value=response) as create:
            client.chat([])
        self.assertEqual(len(client.tracker.call_log), 1)
        self.assertEqual(client.tracker.total_tokens, 110)
        self.assertEqual(create.call_args.kwargs['service_tier'], 'default')

    def test_missing_usage_is_not_recorded_as_free_response(self):
        client = self.client()
        with patch.object(client._client.chat.completions, 'create', return_value=SimpleNamespace(usage=None)):
            with self.assertRaises(ProposerFatalError): client.chat([])
        self.assertEqual(client.tracker.to_dict()['unknown_usage_attempts'], 1)
        with self.assertRaises(ProposerBudgetExhausted): client._check_budget()

    def test_unknown_pricing_and_invalid_caps_rejected(self):
        for cap in (float('nan'), float('inf'), -1, 0, True):
            with self.assertRaises(ValueError): self.client(cap)
        with self.assertRaises(ValueError):
            LLMClient(model='other', api_key='test-placeholder', max_session_cost_usd=.05)
