import json
import unittest
import tempfile
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
from dataclasses import replace
from scripts.matched_v1.data import load_data, bundle, DATASETS, SEEDS
from scripts.matched_v1.decision import build_request, validate_response
from scripts.prepare_matched_feedback import prepare
from scripts.matched_v1.runner import run_llm
from src.proposer import ProposerBudgetExhausted
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.registry import get_registry


class MatchedStudyTests(unittest.TestCase):
    def test_sources_and_numeric_year(self):
        X, _, _, meta = load_data(43)
        self.assertEqual(X.shape, (306, 3))
        self.assertEqual(X['Patients_year_of_operation'].min(), 58)
        X, _, _, meta = load_data(1467)
        self.assertEqual(X.shape, (540, 18))
        self.assertEqual(meta['dropped_columns'], ['V1', 'V2'])

    def test_matrix_pairing_and_budget(self):
        m = prepare()
        self.assertEqual(len(m['sessions']), 63)
        self.assertAlmostEqual(m['total_session_caps_usd'], 3.564)
        for c in m['cases']:
            sessions = [s for s in m['sessions'] if s['case_id'] == c['case_id']]
            self.assertEqual(len(sessions), 7)
            for r in (1, 2):
                pair = [s for s in sessions if s['repeat'] == r and s['method'].endswith('feedback')]
                self.assertEqual(len(pair), 2)
                self.assertEqual(pair[0]['cap_usd'], pair[1]['cap_usd'])

    def test_all_splits_isolate_duplicate_groups(self):
        for did in DATASETS:
            _, _, groups, _ = load_data(did)
            for seed in SEEDS:
                b = bundle(did, seed)
                dev, test = b['split']['dev_indices'], b['split']['test_indices']
                self.assertTrue(set(groups[dev]).isdisjoint(groups[test]))
                self.assertEqual(len(b['X']), len(dev))

    def test_matched_payload_only_outcomes_differ(self):
        b = bundle(43, 42)
        initial = ExperimentConfig('logistic_regression', {'C': 1.}, PreprocessingConfig(), experiment_id='initial')
        h = [ExperimentResult('initial', initial, 'success', mean_cv_macro_f1=.6)]
        a, sa, ca = build_request(h, b['metadata'], feedback=True)
        z, sz, cz = build_request(h, b['metadata'], feedback=False)
        self.assertEqual(sa, sz)
        self.assertEqual(a[0], z[0])
        self.assertEqual({k:v for k,v in ca.items() if k!='experiment_feedback'},
                         {k:v for k,v in cz.items() if k!='experiment_feedback'})
        changed = [replace(h[0], mean_cv_macro_f1=.99, status='error', error_message='secret')]
        self.assertEqual(z, build_request(changed, b['metadata'], feedback=False)[0])
        self.assertNotIn('logistic_regression', [x['properties']['model_id']['enum'][0] for x in sa['properties']['config']['anyOf']])

    def test_strict_output_and_evidence_gate(self):
        b = bundle(43, 42)
        initial = ExperimentConfig('logistic_regression', {'C':1.}, PreprocessingConfig(), experiment_id='initial')
        h = [ExperimentResult('initial', initial, 'success', mean_cv_macro_f1=.6)]
        _, schema, ctx = build_request(h, b['metadata'], feedback=True)
        spec = get_registry().get_model_spec('gaussian_nb')
        d = {'hypothesis':'Compare another family', 'rationale':'LR measured .6', 'expected_outcome':'Unknown until measured',
             'config': {'model_id':'gaussian_nb','hyperparameters':dict(spec.defaults),
                        'preprocessing':{'numeric_imputation':'median','numeric_scaling':'standard'},'class_weight':None},
             'evidence':[{'experiment_id':'initial','metric':'mean_cv_macro_f1','value':.6}],
             'reflection':{'experiment_id':'initial','assessment':'Initial measurement','next_plan':'Explore'}}
        cfg, _, audit = validate_response(json.dumps(d),schema,ctx,h,dataset='openml_43',seed=42,experiment_id='next')
        self.assertEqual(cfg.model_id,'gaussian_nb')
        self.assertEqual(audit['structured_claims_checked'],1)
        d['evidence'][0]['value'] = .99
        with self.assertRaises(ValueError):
            validate_response(json.dumps(d),schema,ctx,h,dataset='openml_43',seed=42,experiment_id='next')

    def test_resume_accepted_response_never_calls_api_again(self):
        b = bundle(43,42)
        cfg = ExperimentConfig('logistic_regression', {'C':1.},PreprocessingConfig(),dataset='openml_43',seed=42,experiment_id='initial')
        initial = ExperimentResult('initial',cfg,'success',mean_cv_macro_f1=.6)
        session = {'id':'test', 'method':'without_feedback'}
        spec = get_registry().get_model_spec('gaussian_nb')
        raw = json.dumps({'hypothesis':'Explore', 'rationale':'Untried family','expected_outcome':'Unknown',
                         'config':{'model_id':'gaussian_nb','hyperparameters':dict(spec.defaults),
                                   'preprocessing':{'numeric_imputation':'median','numeric_scaling':'standard'},'class_weight':None},
                         'evidence':[], 'reflection':None})
        calls=[]
        def chat(*args,**kwargs):
            calls.append(1)
            return SimpleNamespace(text=raw,response_id='mock_response')
        client=SimpleNamespace(chat=chat)
        def interrupted(*args,**kwargs):raise RuntimeError('simulated interruption')
        def executed(config,*args,**kwargs):return ExperimentResult(config.experiment_id,config,'success',mean_cv_macro_f1=.7)
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(RuntimeError):
                run_llm(session,{'data_id':43,'seed':42},b,initial,directory,client,executor=interrupted,max_slots=2)
            state=run_llm(session,{'data_id':43,'seed':42},b,initial,directory,client,executor=executed,max_slots=2,recover_cpu=True)
            self.assertEqual(len(calls),1)
            self.assertEqual(state['status'],'completed')
            self.assertEqual(state['events'][0]['cpu_recoveries'],1)
            run_llm(session,{'data_id':43,'seed':42},b,initial,directory,client,executor=executed,max_slots=2)
            self.assertEqual(len(calls),1)

    def test_budget_stop_keeps_initial_without_fake_trial(self):
        b=bundle(43,42)
        cfg=ExperimentConfig('logistic_regression',{'C':1.},PreprocessingConfig(),dataset='openml_43',seed=42,experiment_id='initial')
        initial=ExperimentResult('initial',cfg,'success',mean_cv_macro_f1=.6)
        def denied(*args,**kwargs):raise ProposerBudgetExhausted('case limit')
        with tempfile.TemporaryDirectory() as directory:
            state=run_llm({'id':'test','method':'with_feedback'}, {'data_id':43,'seed':42},b,initial,directory,SimpleNamespace(chat=denied))
            self.assertEqual(state['status'],'budget_exhausted')
            self.assertEqual(len(state['results']),1)

    def test_cpu_comparators_replay_after_interruption(self):
        from scripts.run_matched_baselines import run
        from src.proposer import INITIAL_CONFIG_KWARGS
        b=bundle(43,42)
        initial=ExperimentResult('initial',ExperimentConfig(**INITIAL_CONFIG_KWARGS,dataset='openml_43',seed=42,experiment_id='initial'),'success',mean_cv_macro_f1=.6,mean_train_macro_f1=.65)
        for method in ('random_search','optuna_tpe','rule_based'):
            calls=[]
            def executor(config,*args,**kwargs):
                calls.append(config)
                if len(calls)==3:raise RuntimeError('CPU interruption')
                score=.5+get_registry().get_model_ids().index(config.model_id)/100
                return ExperimentResult(config.experiment_id,config,'success',mean_cv_macro_f1=score,mean_train_macro_f1=score+.1)
            with tempfile.TemporaryDirectory() as directory, patch('scripts.run_matched_baselines.run_experiment',executor), patch('builtins.print'):
                session={'id':'mock','method':method}
                with self.assertRaises(RuntimeError):run(session,{'data_id':43,'seed':42},b,initial,Path(directory))
                run(session,{'data_id':43,'seed':42},b,initial,Path(directory),recover_cpu=True)
                state=json.loads((Path(directory)/'state.json').read_text())
                self.assertEqual(state['status'],'completed')
                self.assertEqual(len(state['results']),24)
                self.assertEqual(len(calls),24)  # 23 new experiments + 1 interrupted CPU attempt.


if __name__ == '__main__':
    unittest.main()
