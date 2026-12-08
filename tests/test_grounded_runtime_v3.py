import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from scripts.grounded_runtime_v3 import decision, runtime
from scripts.grounded_runtime.budget import prior_spend
from scripts.grounded_suite import read
from src.registry import get_registry
from src.schemas import ExperimentResult
from tests.test_grounded_runtime import FixtureClient, cached_executor


class TypedFixtureClient(FixtureClient):
    def chat(self, messages, temperature=None, response_schema=None):
        response = super().chat(messages, temperature, response_schema)
        data = json.loads(response.text)
        memory = json.loads(messages[1]['content'].split('\n', 1)[1])['memory']
        reference = memory['proposal_reference']
        changes = decision.config_changes(reference['config'], data['config'])
        data['change_summary'] = {
            'reference_experiment_id': reference['experiment_id'],
            'changed_components': [c['component'] for c in changes],
            'attribution': 'single_component' if len(changes)==1 else 'joint_change' if changes else 'no_change'}
        data['conditional_plan'] = {'if_improved': 'tune_hyperparameters:random_forest:n_estimators',
                                    'otherwise': 'switch_model:hist_gradient_boosting'}
        data['reflection']['reviewed_plan_experiment_id'] = memory['latest_test']['plan_experiment_id']
        return replace(response, text=json.dumps(data))


class ProtocolRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = runtime.load_case('case_1120_42_target_2')
        cls.config = {**read(runtime.ROOT/'configs/grounded_stage2_v3.json'), 'backend':'offline_fixture'}

    def prepare(self):
        client=TypedFixtureClient(); agent=runtime.make_agent(self.bundle, client)
        messages=agent._build_messages([self.bundle.baseline],23)
        raw=json.loads(client.chat(messages).text)
        return agent, raw

    def test_fixed_protocol_typed_plan_and_initial_null_binding(self):
        agent, raw=self.prepare()
        memory=agent._memory
        self.assertIn('repeat_cv', memory['evaluation_protocol']['unavailable_operations'])
        self.assertNotIn('repeat_cv', memory['allowed_plan_actions'])
        schema=decision.constrain_evidence_schema(agent._response_schema,memory)
        self.assertEqual(schema['properties']['reflection']['properties']['reviewed_plan_experiment_id'], {'type':'null'})
        self.assertEqual(schema['properties']['conditional_plan']['type'],'object')
        parsed=decision.parse_wire(json.dumps(raw),'openml_1120',42)
        self.assertIsNone(parsed.parse_error)
        self.assertEqual(parsed.raw_json, raw)
        checks=decision.validate_evidence(raw,memory)
        self.assertTrue(checks['change_summary_checked'])
        self.assertFalse(checks['free_text_semantics_verified'])

    def test_repeated_cv_unknown_parameter_and_prose_plan_rejected(self):
        _,raw=self.prepare()
        for action in ['repeat_cv','tune_hyperparameters:random_forest:nonexistent','switch_model:xgboost']:
            bad=copy.deepcopy(raw);bad['conditional_plan']['if_improved']=action
            self.assertIsNotNone(decision.parse_wire(json.dumps(bad),'data',42).parse_error)
        bad=copy.deepcopy(raw);bad['conditional_plan']='repeat CV to confirm stability'
        self.assertIsNotNone(decision.parse_wire(json.dumps(bad),'data',42).parse_error)

    def test_omitted_changes_false_single_and_wrong_reference_rejected(self):
        agent,raw=self.prepare()
        self.assertEqual(raw['change_summary']['attribution'],'joint_change')
        for field,value in [('attribution','single_component'),('changed_components',['model']),('reference_experiment_id','stale')]:
            bad=copy.deepcopy(raw);bad['change_summary'][field]=value
            with self.assertRaises(ValueError):decision.validate_evidence(bad,agent._memory)
        bad=copy.deepcopy(raw);bad['change_summary']['changed_components'].append('model')
        with self.assertRaises(ValueError):decision.validate_evidence(bad,agent._memory)

    def test_latest_test_plan_is_matched_by_id_not_list_order(self):
        baseline=self.bundle.baseline
        latest=replace(baseline, experiment_id='latest', mean_cv_macro_f1=baseline.mean_cv_macro_f1+.01)
        entries=[{'status':'executed','experiment_id':'latest','decision':{'hypothesis':'ACTUAL latest test','expected_outcome':'improve','conditional_plan':{'if_improved':'switch_model:knn','otherwise':'switch_model:svc'}}},
                 {'status':'executed','experiment_id':'old','decision':{'hypothesis':'STALE hypothesis'}}]
        memory=decision.build_memory([baseline,latest],entries,22,get_registry())
        self.assertEqual(memory['latest_test']['tested_hypothesis'],'ACTUAL latest test')
        self.assertEqual(memory['latest_test']['plan_experiment_id'],'latest')
        agent,raw=self.prepare()
        raw['reflection']['reviewed_plan_experiment_id']='old'
        with self.assertRaisesRegex(ValueError,'different tested plan'):decision.validate_evidence(raw,agent._memory)

    def test_delta_normalization_and_multiple_same_model_parameters(self):
        _,raw=self.prepare();before=raw['config'];after=copy.deepcopy(before)
        after['hyperparameters'].update(n_estimators=400,min_samples_leaf=2)
        changes=decision.config_changes(before,after)
        self.assertEqual({c['component'] for c in changes},{'hyperparameters.n_estimators','hyperparameters.min_samples_leaf'})
        before['hyperparameters']['max_features']=1
        after=copy.deepcopy(before);after['hyperparameters']['max_features']=1.0
        self.assertEqual(decision.config_changes(before,after),[])

    def test_run_resume_raw_binding_and_memory(self):
        with tempfile.TemporaryDirectory() as td:
            client=TypedFixtureClient()
            result=runtime.run_case(self.bundle,client,td,self.config,executor=cached_executor)
            self.assertEqual(result['status'],'target_met')
            entries=[json.loads(l) for l in (Path(td)/'decisions.jsonl').read_text().splitlines()]
            entry=next(e for e in entries if e['source']=='llm')
            memory=read(Path(td)/'memory.json')
            self.assertEqual(memory['latest_test']['plan_experiment_id'],entry['experiment_id'])
            self.assertEqual(memory['latest_test']['tested_hypothesis'],entry['decision']['hypothesis'])
            saved=ExperimentResult.from_dict(read_rows_last(Path(td)/'results.jsonl'))
            runtime.validate_bound_decision(entry,saved.config,get_registry())
            bad=copy.deepcopy(entry);bad['decision']['change_summary']['attribution']='single_component'
            with self.assertRaises(ValueError):runtime.validate_bound_decision(bad,saved.config,get_registry())
            client2=TypedFixtureClient()
            again=runtime.run_case(self.bundle,client2,td,self.config,resume=True,
                executor=lambda *a,**k:self.fail('Completed session retrained'))
            self.assertEqual(result,again);self.assertFalse(client2.messages)

    def test_all_prior_new_study_costs_counted_once(self):
        self.assertEqual(float(prior_spend(runtime.ROOT,self.config)),.10177675)
        self.assertEqual(len(self.config['prior_ledgers']),2)


def read_rows_last(path):
    return json.loads(path.read_text().splitlines()[-1])


if __name__=='__main__':unittest.main()
