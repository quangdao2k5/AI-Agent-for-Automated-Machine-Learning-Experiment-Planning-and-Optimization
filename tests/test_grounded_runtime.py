import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from scripts.grounded_runtime import runner
from scripts.grounded_runtime.budget import admission,spend
from scripts.grounded_runtime.client import GroundedClient
from scripts.grounded_suite import read,sha
from src.llm.client import LLMUsageTracker,LLMResponse
from src.proposer import ProposerBudgetExhausted,ProposerFatalError
from src.schemas import ExperimentResult
from src.validator import normalize_config

ROOT=runner.ROOT


class FixtureClient:
    """Synthetic response for control-flow tests, not evidence of LLM quality."""
    model='offline-fixture'
    def __init__(self,duplicate=False):
        self.tracker=LLMUsageTracker();self.audit_callback=None;self.duplicate=duplicate;self.messages=[]
    def settings(self):return {'model':self.model,'kind':'offline_fixture','duplicate':self.duplicate}
    def chat(self,messages,temperature=None,response_schema=None):
        self.messages.append(messages)
        context=json.loads(messages[1]['content'].split('\n',1)[1]);memory=context['memory']
        d=memory['diagnostics'][0];metric=next(k for k in d['metrics'] if 'macro' in k and 'train' not in k)
        # Prespecified common RF configuration; no evaluator is read by this client.
        conf={'model_id':'random_forest','hyperparameters':{'n_estimators':100,'max_depth':None,'min_samples_leaf':1,'max_features':'sqrt'},
              'preprocessing':{'numeric_imputation':'mean','numeric_scaling':'standard'},'class_weight':None}
        if self.duplicate:
            conf={'model_id':'logistic_regression','hyperparameters':{'C':1.0},
                  'preprocessing':{'numeric_imputation':'median','numeric_scaling':'standard'},'class_weight':None}
        review=memory['latest_review'];eid=d['experiment_id']
        body={'observation':'The supplied baseline provides a measured reference.',
              'hypothesis':'A tree ensemble may capture nonlinear interactions.',
              'action_type':'switch_model','rationale':'Compare a different model family with the baseline.',
              'expected_outcome':'Validation performance may improve.',
              'conditional_plan':'If it underperforms, revise the model choice.',
              'evidence_ids':[eid],'evidence':[{'experiment_id':eid,'metric':metric,'value':d['metrics'][metric]}],
              'reflection':{'last_experiment_id':review['last_experiment_id'],'result_vs_incumbent':review['result_vs_incumbent'],
                            'plan_update':'Test the nonlinear hypothesis next.'},'config':conf}
        response=LLMResponse(text=json.dumps(body),model=self.model,response_id='fixture_'+str(len(self.messages)),
                            prompt_tokens=0,completion_tokens=0,total_tokens=0)
        self.tracker.record(response)
        if self.audit_callback:self.audit_callback()
        return response


def cached_executor(config,*args,**kwargs):
    raw=read(ROOT/'artifacts/week7/grounded_suite_v1/cases/1120/seed_42/run_10588922.json')
    saved=ExperimentResult.from_dict(raw)
    if normalize_config(saved.config).signature()!=normalize_config(config).signature():
        raise ValueError('Fixture config does not match cached experiment')
    return replace(saved,config=config,experiment_id=config.experiment_id)


class GroundedRuntimeTests(unittest.TestCase):
    def setUp(self):
        from src.proposers import llm_agent
        self.addCleanup(setattr, llm_agent, 'validate_decision_config', llm_agent.validate_decision_config)
        self.addCleanup(setattr, llm_agent, 'parse_llm_response', llm_agent.parse_llm_response)

    @classmethod
    def setUpClass(cls):
        cls.bundle=runner.load_case('case_1120_42_target_2')
        cls.config={**read(ROOT/'configs/grounded_probe_v1.json'),'backend':'offline_fixture'}

    def test_goal_stop_resume_no_duplicate_call_or_retraining(self):
        with tempfile.TemporaryDirectory() as td:
            c=FixtureClient();result=runner.run_case(self.bundle,c,td,self.config,executor=cached_executor)
            self.assertEqual(result['status'],'target_met');self.assertEqual(len(c.messages),1)
            self.assertEqual(result['ml_results'],2)
            c2=FixtureClient()
            result2=runner.run_case(self.bundle,c2,td,self.config,resume=True,
                    executor=lambda *a,**k:self.fail('Completed session reran ML'))
            self.assertEqual(result,result2);self.assertFalse(c2.messages)
            self.assertNotIn('witness',json.dumps(c.messages))
            self.assertNotIn('reference_cv',json.dumps(c.messages))
            self.assertNotIn('run_10588922',json.dumps(c.messages))

    def test_pause_resume_preserves_baseline_and_calls_once(self):
        with tempfile.TemporaryDirectory() as td:
            c=FixtureClient();r=runner.run_case(self.bundle,c,td,self.config,pause_after_slots=1,executor=cached_executor)
            self.assertEqual(r['status'],'paused');self.assertEqual(len(c.messages),0)
            c2=FixtureClient();r=runner.run_case(self.bundle,c2,td,self.config,resume=True,executor=cached_executor)
            self.assertEqual(r['status'],'target_met');self.assertEqual(len(c2.messages),1)

    def test_pending_accepted_proposal_is_reused_after_ml_interruption(self):
        with tempfile.TemporaryDirectory() as td:
            c=FixtureClient()
            with self.assertRaises(RuntimeError):
                runner.run_case(self.bundle,c,td,self.config,executor=lambda *a,**k:(_ for _ in ()).throw(RuntimeError('fixture')))
            self.assertEqual(len(c.messages),1)
            c2=FixtureClient();r=runner.run_case(self.bundle,c2,td,self.config,resume=True,executor=cached_executor)
            self.assertEqual(r['status'],'target_met');self.assertEqual(len(c2.messages),0)

    def test_duplicate_stops_after_two_invalid_proposals(self):
        with tempfile.TemporaryDirectory() as td:
            c=FixtureClient(duplicate=True)
            r=runner.run_case(self.bundle,c,td,self.config,executor=lambda *a,**k:self.fail('Duplicate executed'))
            self.assertEqual(r['status'],'invalid_output_stop');self.assertEqual(len(c.messages),2)

    def test_maximize_does_not_claim_target_and_contract_changes_rejected(self):
        bundle=copy.deepcopy(self.bundle);bundle.case['request']['objective']='maximize';del bundle.case['request']['target_cv']
        with tempfile.TemporaryDirectory() as td:
            config={**self.config,'max_ml_slots':2}
            r=runner.run_case(bundle,FixtureClient(),td,config,executor=cached_executor)
            self.assertEqual(r['status'],'completed');self.assertFalse(r['target_met'])
            with self.assertRaisesRegex(ValueError,'contract'):
                runner.run_case(bundle,FixtureClient(),td,{**config,'max_ml_slots':3},resume=True)

    def test_modified_committed_results_rejected_before_call(self):
        with tempfile.TemporaryDirectory() as td:
            runner.run_case(self.bundle,FixtureClient(),td,self.config,pause_after_slots=1)
            p=Path(td)/'results.jsonl';p.write_text(p.read_text()+'\n')
            with self.assertRaisesRegex(ValueError,'bytes changed'):
                runner.run_case(self.bundle,FixtureClient(),td,self.config,resume=True)

    def test_json_numeric_enum_binding_preserves_original_and_rejects_tampering(self):
        from src.schemas import ExperimentConfig,PreprocessingConfig
        from src.registry import get_registry
        from scripts.policy_json_adapter import parse_wire
        c=FixtureClient();a=runner.make_agent(self.bundle,c)
        response=c.chat(a._build_messages([self.bundle.baseline],23))
        raw=json.loads(response.text);raw['config']['hyperparameters']['max_features']=1
        text=json.dumps(raw);parsed=parse_wire(text,'openml_1120',42,decision_version=2)
        self.assertIsNone(parsed.parse_error)
        config=parsed.config
        self.assertIs(type(config.hyperparameters['max_features']),float)
        entry={'source':'llm','experiment_id':config.experiment_id,'proposed_config':config.to_dict(),
               'decision':raw,'raw_response':text}
        runner.validate_bound_decision(entry,config,get_registry())
        self.assertIs(type(entry['decision']['config']['hyperparameters']['max_features']),int)
        bad=copy.deepcopy(entry);bad['decision']['config']['hyperparameters']['n_estimators']=200
        with self.assertRaises(ValueError):runner.validate_bound_decision(bad,config,get_registry())

    def test_transport_failure_is_reserved_before_call_and_never_retried(self):
        with tempfile.TemporaryDirectory() as td:
            c=object.__new__(GroundedClient);c.root=ROOT;c.config=self.config
            c.ledger=Path(td)/'ledger.jsonl';c.session='fixture';c.model=self.config['model']['id']
            c.max_tokens=self.config['max_output_tokens'];c.tracker=LLMUsageTracker();c.audit_callback=None
            invocations=[]
            def fail(**kwargs):
                rows=[json.loads(l) for l in c.ledger.read_text().splitlines()]
                self.assertEqual(rows[-1]['status'],'unknown');invocations.append(1)
                raise TimeoutError('fixture secret must not enter audit')
            c._client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=fail)))
            schema={'type':'object','properties':{}}
            with self.assertRaises(ProposerFatalError):c.chat([],response_schema=schema)
            with self.assertRaises(ProposerFatalError):c.chat([],response_schema=schema)
            self.assertEqual(len(invocations),1)
            self.assertNotIn('fixture secret',(Path(td)/'last_api_error.json').read_text())

    def test_shared_budget_unknown_and_retry_limits(self):
        cfg=self.config;session='fixture'
        self.assertEqual(admission(ROOT,cfg,[],session),.108)
        row={'session':session,'status':'response','cost_usd':.004,'upper_cost_usd':.005}
        self.assertEqual(admission(ROOT,cfg,[row],session),.108)
        with self.assertRaises(ProposerBudgetExhausted):admission(ROOT,cfg,[row,row],session)
        with self.assertRaises(ProposerBudgetExhausted):admission(ROOT,{**cfg,'stage_cap_usd':.1},[],session)
        with self.assertRaises(ProposerBudgetExhausted):admission(ROOT,{**cfg,'shared_cap_usd':4.85},[],session)
        unknown={'status':'unknown','reserved_usd':.108}
        with self.assertRaises(ProposerFatalError):admission(ROOT,cfg,[unknown],session)
        self.assertEqual(float(spend([unknown])),.108)


if __name__=='__main__':unittest.main()
