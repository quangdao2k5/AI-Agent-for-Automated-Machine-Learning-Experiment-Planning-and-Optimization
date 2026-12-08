"""Evidence accuracy, bounded memory and interruption recovery contracts."""
import fcntl
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.llm.client import MockLLMClient
from src.llm.memory import build_memory, metric_catalog, validate_evidence
from src.llm.parsing import build_response_schema, parse_llm_response, constrain_evidence_schema
from src.proposer import ProposerFatalError
from src.proposers.llm_agent import LLMAgentProposer
from src.proposers.random_search import RandomSearchProposer
from src.registry import get_registry
from src.runner import run_experiment
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.session import run_session
from src.storage import load_results


def result(eid='one', cv=.8, train=.9):
    config = ExperimentConfig('logistic_regression', {'C': 1.0}, PreprocessingConfig(),
                              dataset='breast_cancer', experiment_id=eid)
    return ExperimentResult(eid, config, 'success', mean_cv_macro_f1=cv,
                            mean_train_macro_f1=train, std_cv_macro_f1=.01,
                            cv_scores={'macro_f1': [.7, .8, .9]},
                            confusion_matrices=[[[10, 2], [3, 20]]])


def make_decision(memory):
    good = next(r for r in memory['diagnostics'] if 'mean_cv_macro_f1' in r['metrics'])
    review = memory['latest_review']
    return {'observation': 'The incumbent remains a useful reference for validation.',
            'hypothesis': 'Regularization may change generalization; this is uncertain.',
            'action_type': 'tune_hyperparameters', 'rationale': 'Isolate regularization.',
            'expected_outcome': 'CV macro-F1 may increase; compare with the incumbent.',
            'conditional_plan': 'If worse, revise this hypothesis and compare a different model.',
            'evidence_ids': [good['experiment_id']],
            'evidence': [{'experiment_id': good['experiment_id'], 'metric': 'mean_cv_macro_f1',
                          'value': round(good['metrics']['mean_cv_macro_f1'], 4)}],
            'reflection': {'last_experiment_id': review['last_experiment_id'],
                           'result_vs_incumbent': review['result_vs_incumbent'],
                           'plan_update': 'Use the observed comparison to revise the next configuration.'},
            'config': {'model_id': 'logistic_regression',
                       'hyperparameters': {'C': 2.0 + memory['completed_slots']},
                       'preprocessing': {'numeric_imputation': 'median', 'numeric_scaling': 'standard'},
                       'class_weight': None}}


class AdaptiveMock(MockLLMClient):
    def chat(self, messages, temperature=None, response_schema=None):
        memory = json.loads(messages[1]['content'].split('\n', 1)[1])['memory']
        self.add_response(json.dumps(make_decision(memory)))
        return super().chat(messages, temperature, response_schema)


class TestEvidenceAndMemory(unittest.TestCase):
    def setUp(self):
        self.memory = build_memory([result()], [], 19, get_registry())

    def test_measured_catalog_has_correct_confusion_orientation_and_zero(self):
        facts = metric_catalog(result(cv=0, train=0))
        self.assertEqual(facts['mean_cv_macro_f1'], 0)
        self.assertEqual(facts['train_cv_gap'], 0)
        self.assertEqual(facts['confusion.fold_1.fn'], 3)
        self.assertEqual(facts['confusion.fold_1.fp'], 2)
        self.assertEqual(facts['cv_scores.macro_f1.fold_3'], .9)

    def test_rounded_evidence_matches_real_measurement(self):
        d = make_decision(self.memory)
        self.assertEqual(validate_evidence(d, self.memory)['claims_checked'], 1)
        self.assertFalse(validate_evidence(d, self.memory)['free_text_semantics_verified'])

    def test_fabricated_measurement_unavailable_fold_and_boolean_rejected(self):
        for key, value in [('value', .9999), ('metric', 'cv_scores.macro_f1.fold_4'),
                           ('experiment_id', 'invented'), ('value', True), ('value', float('nan'))]:
            with self.subTest(key=key, value=value):
                d = make_decision(self.memory);d['evidence'][0][key] = value
                with self.assertRaises(ValueError):validate_evidence(d, self.memory)

    def test_confusion_counts_must_match_exactly(self):
        d = make_decision(self.memory)
        d['evidence'][0].update(metric='confusion.fold_1.fn', value=3.00001)
        with self.assertRaises(ValueError):validate_evidence(d, self.memory)

    def test_reflection_cannot_claim_false_improvement_or_old_result(self):
        for key, value in [('result_vs_incumbent', 'not_improved'), ('last_experiment_id', 'old')]:
            d = make_decision(self.memory);d['reflection'][key] = value
            with self.assertRaisesRegex(ValueError, 'Reflection'):validate_evidence(d, self.memory)

    def test_memory_preserves_best_latest_errors_and_stays_bounded(self):
        history = [result(str(i), cv=.99 if i==0 else .5) for i in range(200)]
        history[-1].status='timeout';history[-1].mean_cv_macro_f1=None;history[-1].error_message='timeout'
        memory = build_memory(history, [], 2, get_registry(), max_chars=8000)
        self.assertLessEqual(len(json.dumps(memory,ensure_ascii=False,separators=(',',':'))),8000)
        self.assertEqual(memory['best_experiment_id'],'0')
        self.assertEqual(memory['latest_review']['result_vs_incumbent'],'failed')
        self.assertIn('199',{d['experiment_id'] for d in memory['diagnostics']})
        self.assertGreater(memory['omitted_tried_configs'],0)
        self.assertEqual(memory['recent_errors'][-1]['error'],'timeout')
        self.assertNotIn('test_score',json.dumps(memory))

    def test_week5_schema_requires_claims_and_reflection(self):
        schema=build_response_schema(get_registry(),decision_version=2)
        self.assertIn('evidence',schema['required']);self.assertIn('reflection',schema['required'])
        d=make_decision(self.memory)
        self.assertIsNone(parse_llm_response(json.dumps(d),'breast_cancer',42,decision_version=2).parse_error)
        del d['reflection']
        self.assertIsNotNone(parse_llm_response(json.dumps(d),'breast_cancer',42,decision_version=2).parse_error)

    def test_per_turn_schema_limits_ids_metric_keys_claim_count_and_reflection(self):
        template=build_response_schema(get_registry(),decision_version=2)
        schema=constrain_evidence_schema(template,self.memory)
        self.assertEqual(schema['properties']['evidence']['maxItems'],6)
        self.assertEqual(schema['properties']['evidence_ids']['items']['enum'],['one'])
        branch=schema['properties']['evidence']['items']['anyOf'][0]['properties']
        self.assertEqual(branch['experiment_id']['enum'],['one'])
        self.assertIn('confusion.fold_1.fn',branch['metric']['enum'])
        self.assertNotIn('confusion_matrix',branch['metric']['enum'])
        self.assertEqual(schema['properties']['reflection']['properties']['last_experiment_id']['enum'],['one'])
        self.assertEqual(template['properties']['evidence']['items']['properties']['metric'],{'type':'string'})

    def test_dynamic_schema_is_recorded_with_each_agent_request(self):
        d=make_decision(self.memory)
        agent=LLMAgentProposer('breast_cancer',42,llm_client=MockLLMClient([json.dumps(d)]))
        agent.propose([result()],19)
        entry=agent.get_reasoning_log()[0]
        self.assertEqual(entry['response_schema']['properties']['evidence_ids']['items']['enum'],['one'])
        self.assertEqual(len(entry['response_schema_sha256']),64)

    def test_oversized_input_stops_before_an_api_request(self):
        client=AdaptiveMock()
        agent=LLMAgentProposer('breast_cancer',42,llm_client=client,
                              dataset_summary={'scope':'development_only','name':'x'*50000})
        with self.assertRaisesRegex(ProposerFatalError,'character limit'):
            agent.propose([result()],19)
        self.assertEqual(client.tracker.total_calls,0)

    def test_invalid_evidence_is_sent_back_for_repair_without_running_ml(self):
        d=make_decision(self.memory);d['evidence'][0]['value']=.999
        client=MockLLMClient([json.dumps(d),json.dumps(make_decision(self.memory))])
        agent=LLMAgentProposer('breast_cancer',42,llm_client=client)
        with self.assertRaisesRegex(ValueError,'Evidence mismatch'):agent.propose([result()],19)
        config=agent.propose([result()],19)
        self.assertEqual(config.model_id,'logistic_regression')
        self.assertIn('Evidence mismatch',client.messages[-1][-1]['content'])


class TestResume(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.folder=self.root/'breast_cancer/llm_agent/seed_42'

    def agent(self,client=None):
        return LLMAgentProposer('breast_cancer',42,llm_client=client or AdaptiveMock())

    def run_agent(self,agent=None,**kw):
        return run_session(agent or self.agent(),'breast_cancer',42,budget=4,results_root=self.root,timeout=0,**kw)

    def test_pause_and_fresh_process_resume_preserve_ids_metrics_tokens(self):
        initial=self.run_agent(stop_after=2)
        original=(self.folder/'results.jsonl').read_bytes()
        self.assertEqual(json.loads((self.folder/'session.json').read_text())['status'],'paused')
        resumed=self.run_agent(resume=True)
        self.assertEqual(len(resumed),4)
        self.assertTrue((self.folder/'results.jsonl').read_bytes().startswith(original))
        self.assertEqual([r.experiment_id for r in initial],[r.experiment_id for r in resumed[:2]])
        usage=json.loads((self.folder/'api_usage.json').read_text());self.assertEqual(usage['total_calls'],3)
        self.assertEqual(usage['total_tokens'],450)
        memory=json.loads((self.folder/'memory.json').read_text())
        self.assertEqual(memory['completed_slots'],4);self.assertEqual(memory['budget_remaining'],0)
        self.assertEqual(json.loads((self.folder/'session.json').read_text())['resume_count'],1)

    def test_resume_pending_accepted_config_without_extra_api_call(self):
        count=0
        def interrupt(config,*args,**kwargs):
            nonlocal count
            count+=1
            if count==2:raise KeyboardInterrupt()
            return run_experiment(config,*args,**kwargs)
        with patch('src.session.run_experiment',side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):self.run_agent()
        pending=json.loads((self.folder/'checkpoint.json').read_text())['config']['experiment_id']
        resumed=self.run_agent(resume=True)
        self.assertEqual(resumed[1].experiment_id,pending)
        self.assertEqual(json.loads((self.folder/'api_usage.json').read_text())['total_calls'],3)
        self.assertFalse((self.folder/'checkpoint.json').exists())

    def test_result_committed_before_observe_is_reconciled(self):
        agent=self.agent()
        with patch.object(agent,'observe',side_effect=KeyboardInterrupt()):
            with self.assertRaises(KeyboardInterrupt):self.run_agent(agent)
        self.assertEqual(len(load_results(self.folder)),1)
        resumed=self.run_agent(resume=True)
        entries=[json.loads(x) for x in (self.folder/'decisions.jsonl').read_text().splitlines()]
        self.assertTrue(any(e.get('reconciled_on_resume') for e in entries))
        self.assertEqual(len(resumed),4)
        self.assertEqual(len([e for e in entries if e['status']=='executed']),4)

    def test_api_fatal_resume_keeps_bounded_proposal_attempts(self):
        client=AdaptiveMock();original=client.chat;counter=0
        def interrupt(*args,**kwargs):
            nonlocal counter
            counter+=1
            if counter==1:
                client.add_response('bad JSON')
                return MockLLMClient.chat(client,*args,**kwargs)
            raise ProposerFatalError('simulated infrastructure failure')
        with patch.object(client,'chat',side_effect=interrupt):
            with self.assertRaises(ProposerFatalError):self.run_agent(self.agent(client))
        client2=AdaptiveMock();original2=client2.chat;counter2=0
        def one_more_bad(*args,**kwargs):
            nonlocal counter2
            counter2+=1
            if counter2==1:
                client2.add_response('still bad JSON')
                return MockLLMClient.chat(client2,*args,**kwargs)
            return original2(*args,**kwargs)
        with patch.object(client2,'chat',side_effect=one_more_bad):
            resumed=self.run_agent(self.agent(client2),resume=True)
        self.assertEqual(resumed[1].failure_stage,'proposal')
        self.assertEqual(len(resumed[1].proposal_attempts),3)
        self.assertEqual(len(resumed),4)

    def test_inflight_api_interruption_preserves_unknown_usage(self):
        client=AdaptiveMock()
        with patch.object(client,'chat',side_effect=KeyboardInterrupt()):
            with self.assertRaises(KeyboardInterrupt):self.run_agent(self.agent(client))
        self.run_agent(resume=True)
        usage=json.loads((self.folder/'api_usage.json').read_text())
        self.assertEqual(usage['unknown_usage_attempts'],1)
        self.assertEqual(usage['total_calls'],3)
        self.assertEqual(usage['total_tokens'],450)
        self.assertEqual(usage['total_attempts'],4)

    def test_committed_llm_result_reconciles_without_extra_api_call(self):
        agent=self.agent();observe=agent.observe;count=0
        def interrupt(result):
            nonlocal count
            count+=1
            if count==2:raise KeyboardInterrupt()
            observe(result)
        with patch.object(agent,'observe',side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):self.run_agent(agent)
        first_ids=[r.experiment_id for r in load_results(self.folder)]
        self.assertEqual(len(first_ids),2)
        resumed=self.run_agent(resume=True)
        self.assertEqual([r.experiment_id for r in resumed[:2]],first_ids)
        self.assertEqual(json.loads((self.folder/'api_usage.json').read_text())['total_calls'],3)
        entries=[json.loads(x) for x in (self.folder/'decisions.jsonl').read_text().splitlines()]
        self.assertEqual(len([e for e in entries if e['status']=='executed']),4)

    def test_changed_contract_is_rejected_before_logs_are_modified(self):
        self.run_agent(stop_after=2);original=(self.folder/'results.jsonl').read_bytes()
        path=self.folder/'session.json';manifest=json.loads(path.read_text());manifest['source_sha256']='changed'
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,'source_sha256'):self.run_agent(resume=True)
        self.assertEqual((self.folder/'results.jsonl').read_bytes(),original)

    def test_completed_or_truncated_session_is_not_silently_resumed(self):
        self.run_agent()
        with self.assertRaisesRegex(ValueError,'unfinished'):self.run_agent(resume=True)
        path=self.folder/'session.json';manifest=json.loads(path.read_text());manifest['status']='interrupted'
        path.write_text(json.dumps(manifest))
        with (self.folder/'results.jsonl').open('a') as f:f.write('{truncated')
        with self.assertRaises(json.JSONDecodeError):self.run_agent(resume=True)

    def test_another_writer_holding_lock_is_rejected(self):
        self.folder.mkdir(parents=True)
        with (self.folder/'.session.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaisesRegex(RuntimeError,'lock'):self.run_agent()

    def test_resume_not_silently_enabled_for_stateful_baselines(self):
        baseline=RandomSearchProposer('breast_cancer',42)
        run_session(baseline,'breast_cancer',42,budget=4,results_root=self.root,timeout=0,stop_after=1)
        with self.assertRaisesRegex(ValueError,'not implemented'):
            run_session(RandomSearchProposer('breast_cancer',42),'breast_cancer',42,budget=4,
                        results_root=self.root,timeout=0,resume=True)
