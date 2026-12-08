"""Frozen protocol, blind observations, deterministic replay and holdout boundaries."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import numpy as np

from src.audit import audit_session
from src.benchmark import make_proposer, run_matrix, summarize_matrix, estimate_cost, LOCAL
from src.final_evaluation import evaluate_final, _fit_test
from src.llm.client import LLMClient, MockLLMClient, LLMResponse
from src.llm.parsing import parse_llm_response
from src.proposer import Proposer, ProposerBudgetExhausted
from src.proposers.no_feedback import NoFeedbackProposer
from src.proposers.replay import ReplayProposer
from src.proposers.rule_based import RuleBasedProposer
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.session import run_session
from src.storage import load_results, write_json_atomic
from src.validator import validate_config
from src.versioning import freeze_release, verify_release
from test_week5_memory_resume import AdaptiveMock


def fake_run(config, *args, **kwargs):
    # Stable scores to test state reconstruction without repeating expensive ML fits.
    score = .6 + int(hashlib.sha256(repr(config.signature()).encode()).hexdigest()[:4], 16) / 655350
    return ExperimentResult(config.experiment_id, config, 'success', mean_cv_macro_f1=score,
                            mean_train_macro_f1=score + .02, elapsed_seconds=.01,
                            confusion_matrices=[[[10, 1], [1, 10]]])


class BlindMock(MockLLMClient):
    def chat(self, messages, temperature=None, response_schema=None):
        obs = json.loads(messages[1]['content'])['observation']
        self.add_response(json.dumps({'observation': 'Numeric dataset properties motivate scaling.',
            'hypothesis': 'Regularization may affect generalization.', 'action_type': 'tune_hyperparameters',
            'rationale': 'Explore regularization without observed outcomes.', 'expected_outcome': 'An untested hypothesis.',
            'conditional_plan': 'If feedback were available, compare generalization.',
            'config': {'model_id': 'logistic_regression', 'hyperparameters': {'C': 2.0 + obs['completed_slots']},
                       'preprocessing': {'numeric_imputation': 'median', 'numeric_scaling': 'standard'}, 'class_weight': None}}))
        return super().chat(messages, temperature, response_schema)


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def folder(self, method):
        return self.root / 'breast_cancer' / method / 'seed_42'


class TestBlind(Fixture):
    def test_counterfactual_metrics_errors_and_rejections_do_not_change_request(self):
        config = ExperimentConfig('logistic_regression', {'C': 1.0}, PreprocessingConfig(), dataset='breast_cancer')
        history = [fake_run(config)]
        agent = NoFeedbackProposer('breast_cancer', 42, llm_client=BlindMock())
        agent._pending_rejection = 'secret_score_99123'
        first = agent._build_messages(history, 19)
        schema = copy.deepcopy(agent._response_schema)
        changed = copy.deepcopy(history)
        changed[0].status = 'timeout'; changed[0].mean_cv_macro_f1 = .99123
        changed[0].mean_train_macro_f1 = .12123
        changed[0].error_message = 'secret_fit_failure_99123'
        changed[0].confusion_matrices = [[[999, 0], [0, 999]]]
        agent._pending_rejection = 'secret_fit_failure_99123'
        self.assertEqual(first, agent._build_messages(changed, 19))
        self.assertEqual(schema, agent._response_schema)
        self.assertNotIn('99123', json.dumps(first))
        self.assertNotIn('reflection', schema['properties'])
        self.assertNotIn('evidence', schema['properties'])

    def test_resume_and_audit_all_requests_without_feedback(self):
        def agent(): return NoFeedbackProposer('breast_cancer', 42, llm_client=BlindMock())
        with patch('src.session.run_experiment', side_effect=fake_run):
            first = run_session(agent(), 'breast_cancer', 42, 4, results_root=self.root, timeout=0, stop_after=2)
            resumed = run_session(agent(), 'breast_cancer', 42, 4, results_root=self.root, timeout=0, resume=True)
        folder = self.folder('llm_no_feedback')
        self.assertEqual([r.experiment_id for r in first], [r.experiment_id for r in resumed[:2]])
        self.assertEqual(audit_session(folder)['completed_slots'], 4)
        rows = [json.loads(s) for s in (folder / 'decisions.jsonl').read_text().splitlines()]
        rows[-1]['messages'][1]['content'] += ' leaked test score'
        (folder / 'decisions.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
        with self.assertRaisesRegex(ValueError, 'unapproved'):
            audit_session(folder)

    def test_parser_rejects_feedback_fields_in_blind_decision(self):
        client = BlindMock(); agent = NoFeedbackProposer('breast_cancer', 42, llm_client=client)
        result = fake_run(agent.make_initial_config())
        agent.propose([result], 19)
        decision = agent.get_reasoning_log()[-1]['decision']
        self.assertIsNone(parse_llm_response(json.dumps(decision), 'breast_cancer', 42, decision_version=3).parse_error)
        decision['evidence_ids'] = ['fake']
        self.assertIsNotNone(parse_llm_response(json.dumps(decision), 'breast_cancer', 42, decision_version=3).parse_error)


class TestRules(unittest.TestCase):
    def test_overfit_reduces_C_instead_of_increasing_it(self):
        agent = RuleBasedProposer('breast_cancer', 42)
        result = fake_run(agent.make_initial_config()); result.mean_train_macro_f1 = .99
        result.mean_cv_macro_f1 = .7
        proposal = agent.propose([result], 19)
        self.assertEqual(agent.last_rule, 'reduce_overfit')
        self.assertAlmostEqual(proposal.hyperparameters['C'], 1 / 3)
        self.assertTrue(validate_config(proposal).is_valid)

    def test_class_recall_gap_uses_supported_weighting(self):
        agent = RuleBasedProposer('breast_cancer', 42)
        result = fake_run(agent.make_initial_config())
        result.confusion_matrices = [[[90, 10], [80, 20]]]
        self.assertEqual(agent.propose([result], 19).class_weight, 'balanced')

    def test_failure_switches_family_and_stagnation_eventually_explores_all_eight(self):
        agent = RuleBasedProposer('breast_cancer', 42)
        history = [fake_run(agent.make_initial_config())]
        history[0].status = 'error'; history[0].mean_cv_macro_f1 = None
        self.assertNotEqual(agent.propose(history, 19).model_id, 'logistic_regression')
        history[0].status = 'success'; history[0].mean_cv_macro_f1 = .99
        history[0].mean_train_macro_f1 = .99
        for _ in range(15):
            proposal = agent.propose(history, 20 - len(history))
            self.assertTrue(validate_config(proposal).is_valid)
            result = fake_run(proposal); history.append(result); agent.observe(result)
        self.assertEqual(len({r.config.model_id for r in history}), 8)


class TestReplay(Fixture):
    def test_rejected_proposal_replays_rng_and_optuna_fail_trial(self):
        for name, cls in LOCAL.items():
            with self.subTest(method=name):
                folder = self.root / name; folder.mkdir()
                write_json_atomic(folder / 'session.json', {'budget': 4})
                agent = ReplayProposer(cls('breast_cancer', 42)); agent.on_session_start(folder)
                history = [fake_run(agent.propose([], 4))]; agent.observe(history[0])
                rejected = agent.propose(history, 3); agent.reject(rejected, 'simulated rejection')
                result = fake_run(agent.propose(history, 3)); agent.observe(result); history.append(result)
                restored = ReplayProposer(cls('breast_cancer', 42)); restored.on_session_resume(folder, history)
                self.assertEqual(agent.propose(history, 2).signature(), restored.propose(history, 2).signature())

    def test_exhausted_proposal_slot_observe_is_replayed(self):
        class ExhaustingProposer(Proposer):
            failures = 0
            @property
            def name(self): return 'exhausting'
            def propose(self, history, budget_remaining):
                if len(history) <= 1: return self.make_initial_config()
                return ExperimentConfig('logistic_regression', {'C': 2.0 + self.failures},
                                        PreprocessingConfig(), dataset=self.dataset, seed=self.seed)
            def observe(self, result):
                if result.config is None: self.failures += 1
        with patch('src.session.run_experiment', side_effect=fake_run):
            run_session(ReplayProposer(ExhaustingProposer('breast_cancer', 42)), 'breast_cancer', 42, 3,
                        results_root=self.root, timeout=0, stop_after=2)
            rows = run_session(ReplayProposer(ExhaustingProposer('breast_cancer', 42)), 'breast_cancer', 42, 3,
                               results_root=self.root, timeout=0, resume=True)
        self.assertEqual(rows[1].failure_stage, 'proposal')
        self.assertEqual(rows[2].config.hyperparameters['C'], 3.0)

    def test_pause_resume_matches_uninterrupted_sequence_including_TPE_after_startup(self):
        for name, cls in LOCAL.items():
            with self.subTest(method=name), patch('src.session.run_experiment', side_effect=fake_run):
                full = run_session(ReplayProposer(cls('breast_cancer', 42)), 'breast_cancer', 42, 9,
                                   results_root=self.root / 'full', timeout=0)
                run_session(ReplayProposer(cls('breast_cancer', 42)), 'breast_cancer', 42, 9,
                            results_root=self.root / 'resumed', timeout=0, stop_after=3)
                resumed = run_session(ReplayProposer(cls('breast_cancer', 42)), 'breast_cancer', 42, 9,
                                      results_root=self.root / 'resumed', timeout=0, resume=True)
                self.assertEqual([r.config.signature() for r in full], [r.config.signature() for r in resumed])

    def test_pending_fit_and_committed_before_observe_recover(self):
        for name, cls in LOCAL.items():
            with self.subTest(method=name):
                count = 0
                def interrupt(config, *args, **kwargs):
                    nonlocal count
                    count += 1
                    if count == 2: raise KeyboardInterrupt()
                    return fake_run(config)
                with patch('src.session.run_experiment', side_effect=interrupt):
                    with self.assertRaises(KeyboardInterrupt):
                        run_session(ReplayProposer(cls('breast_cancer', 42)), 'breast_cancer', 42, 3, results_root=self.root, timeout=0)
                pending = json.loads((self.folder(name) / 'checkpoint.json').read_text())['config']['experiment_id']
                with patch('src.session.run_experiment', side_effect=fake_run):
                    restored = run_session(ReplayProposer(cls('breast_cancer', 42)), 'breast_cancer', 42, 3,
                                           results_root=self.root, timeout=0, resume=True)
                self.assertEqual(restored[1].experiment_id, pending)
        agent = ReplayProposer(LOCAL['optuna_tpe']('breast_cancer', 137))
        with patch('src.session.run_experiment', side_effect=fake_run), patch.object(agent, 'observe', side_effect=KeyboardInterrupt()):
            with self.assertRaises(KeyboardInterrupt):
                run_session(agent, 'breast_cancer', 137, 3, results_root=self.root, timeout=0)
        with patch('src.session.run_experiment', side_effect=fake_run):
            rows = run_session(ReplayProposer(LOCAL['optuna_tpe']('breast_cancer', 137)), 'breast_cancer', 137, 3,
                               results_root=self.root, timeout=0, resume=True)
        self.assertEqual(len(rows), 3)

    def test_tampered_journal_is_rejected(self):
        cls = LOCAL['optuna_tpe']
        with patch('src.session.run_experiment', side_effect=fake_run):
            run_session(ReplayProposer(cls('breast_cancer', 42)), 'breast_cancer', 42, 3, results_root=self.root, timeout=0, stop_after=1)
        path = self.folder('optuna_tpe') / 'proposals.json'
        journal = json.loads(path.read_text()); journal['events'][0]['config']['hyperparameters']['C'] = 47.0
        path.write_text(json.dumps(journal))
        with self.assertRaises(ValueError):
            run_session(ReplayProposer(cls('breast_cancer', 42)), 'breast_cancer', 42, 3, results_root=self.root, timeout=0, resume=True)


class TestBudget(Fixture):
    def test_http_attempt_and_observed_token_caps_block_before_call(self):
        for field, value in [('max_session_attempts', 1), ('max_session_tokens', 100)]:
            client = LLMClient(api_key='test-placeholder', model='snapshot', **{field: value})
            client.tracker.record(LLMResponse('', prompt_tokens=100, completion_tokens=50, total_tokens=150))
            with patch.object(client._client.chat.completions, 'create') as create:
                with self.assertRaises(ProposerBudgetExhausted): client.chat([])
                create.assert_not_called()

    def test_budget_stop_retains_incumbent_and_is_terminal(self):
        client = AdaptiveMock()
        with patch.object(client, 'chat', side_effect=ProposerBudgetExhausted('cap')), patch('src.session.run_experiment', side_effect=fake_run):
            results = run_session(make_proposer('llm_agent', 'breast_cancer', 42, {}, client),
                                  'breast_cancer', 42, 3, results_root=self.root, timeout=0)
        self.assertEqual(len(results), 1)
        manifest = json.loads((self.folder('llm_agent') / 'session.json').read_text())
        self.assertEqual(manifest['status'], 'budget_exhausted')
        self.assertEqual(audit_session(self.folder('llm_agent'))['completed_slots'], 1)

    def test_cached_input_cost_not_double_counted(self):
        price = {'model': 'm', 'input_per_million_usd': .15, 'cached_input_per_million_usd': .075, 'output_per_million_usd': .6}
        cost = estimate_cost([{'status': 'response', 'model': 'm', 'prompt_tokens': 1000, 'cached_prompt_tokens': 500, 'completion_tokens': 100}], price)
        self.assertAlmostEqual(cost, .0001725)


class TestFinalAndFreeze(Fixture):
    def test_fit_only_development_predict_only_holdout(self):
        from src.data_manager import load_dataset, get_or_create_splits
        data = load_dataset('breast_cancer'); X, y, _, meta = data
        split = get_or_create_splits('breast_cancer', 42, loaded_data=data)
        pipeline = Mock(); pipeline.predict.return_value = y.iloc[split['test_indices']].to_numpy()
        config = RuleBasedProposer('breast_cancer', 42).make_initial_config()
        with patch('src.final_evaluation.build_pipeline', return_value=pipeline), patch('src.final_evaluation.joblib.dump'):
            report = _fit_test(config, X, y, split, meta, self.root / 'model')
        self.assertEqual(report['test_macro_f1'], 1)
        np.testing.assert_array_equal(pipeline.fit.call_args.args[0].index, X.iloc[split['dev_indices']].index)
        np.testing.assert_array_equal(pipeline.predict.call_args.args[0].index, X.iloc[split['test_indices']].index)

    def test_final_tie_uses_first_cv_winner_and_is_idempotent(self):
        def tied(config, *a, **kw):
            result = fake_run(config); result.mean_cv_macro_f1 = .8
            return result
        with patch('src.session.run_experiment', side_effect=tied):
            results = run_session(ReplayProposer(LOCAL['random_search']('breast_cancer', 42)), 'breast_cancer', 42, 2,
                                  results_root=self.root, timeout=0)
        folder = self.folder('random_search')
        first = evaluate_final(folder)
        self.assertEqual(first['selected_experiment_id'], results[0].experiment_id)
        self.assertEqual(first['status'], 'success')
        with patch('src.final_evaluation._fit_test', side_effect=AssertionError('must not refit')):
            self.assertEqual(first, evaluate_final(folder))
        self.assertTrue((folder / 'model.joblib').exists())

    def test_no_test_for_unfinished_search_and_final_timeout_is_retained(self):
        with patch('src.session.run_experiment', side_effect=fake_run):
            run_session(ReplayProposer(LOCAL['random_search']('breast_cancer', 42)), 'breast_cancer', 42, 2,
                        results_root=self.root, timeout=0, stop_after=1)
        with self.assertRaisesRegex(ValueError, 'finish'):
            evaluate_final(self.folder('random_search'))
        with patch('src.session.run_experiment', side_effect=fake_run):
            run_session(ReplayProposer(LOCAL['random_search']('breast_cancer', 42)), 'breast_cancer', 42, 2,
                        results_root=self.root, timeout=0, resume=True)
        report = evaluate_final(self.folder('random_search'), timeout=.000001)
        self.assertEqual(report['status'], 'timeout')
        self.assertEqual(report, evaluate_final(self.folder('random_search'), timeout=.000001))
        self.assertFalse((self.folder('random_search') / 'model.joblib').exists())

    def test_release_detects_changes_and_excludes_secrets(self):
        release = self.root / 'release'
        manifest = freeze_release(release)
        self.assertNotIn('.env', manifest['files'])
        self.assertEqual(manifest, verify_release(release / 'manifest.json'))
        with patch('src.versioning.release_files', return_value={}):
            with self.assertRaisesRegex(ValueError, 'differs'): verify_release(release / 'manifest.json')
        (release / 'source.tar.gz').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'archive'): verify_release(release / 'manifest.json')

    def test_five_method_matrix_pause_resume_and_completed_run_skip(self):
        release = self.root / 'release'; freeze_release(release)
        out = self.root / 'matrix'
        clients = lambda method: AdaptiveMock() if method == 'llm_agent' else BlindMock()
        with patch('src.session.run_experiment', side_effect=fake_run):
            paused = run_matrix(out, release / 'manifest.json', pilot=True, pause_after=3, client_factory=clients)
            self.assertTrue(all(row['status'] == 'paused' for row in paused['runs']))
            self.assertTrue(all(row['test_macro_f1'] is None for row in paused['runs']))
            done = run_matrix(out, release / 'manifest.json', pilot=True, resume=True, client_factory=clients)
        self.assertEqual(len(done['runs']), 5)
        self.assertTrue(all(row['completed_slots'] == 6 and row['final_status'] == 'success' for row in done['runs']))
        sessions = [json.loads(p.read_text()) for p in out.rglob('session.json')]
        for key in ('source_sha256', 'registry_sha256', 'splits_sha256', 'prepared_sha256', 'budget', 'timeout_seconds'):
            self.assertEqual(len({s[key] for s in sessions}), 1)
        with patch('src.benchmark.make_proposer', side_effect=AssertionError('must skip completed search')):
            again = run_matrix(out, release / 'manifest.json', pilot=True, resume=True, client_factory=clients)
        self.assertEqual(done, again)
        self.assertTrue((out / 'summary.csv').exists())
        with self.assertRaisesRegex(ValueError, 'Existing matrix'):
            run_matrix(out, release / 'manifest.json', pilot=True, client_factory=clients)
