from dataclasses import replace
from types import SimpleNamespace
from scripts.planning_v5.runtime import effective_signature,make_agent,old
from src.registry import get_registry
from src.schemas import ExperimentConfig,PreprocessingConfig

def config(features='sqrt',imputation='median',weight=None):
 return ExperimentConfig(model_id='random_forest',hyperparameters={'n_estimators':100,'max_depth':5,'min_samples_leaf':2,'max_features':features},preprocessing=PreprocessingConfig(numeric_imputation=imputation,numeric_scaling='none'),class_weight=weight,dataset='x',seed=42)

def test_equivalence_is_metadata_sensitive():
 reg=get_registry();a=config();b=config('log2','mean')
 assert effective_signature(a,4,True,reg)==effective_signature(b,4,True,reg)
 assert effective_signature(a,4,False,reg)!=effective_signature(b,4,False,reg)
 assert effective_signature(a,64,True,reg)!=effective_signature(b,64,True,reg)
 assert effective_signature(a,4,True,reg)!=effective_signature(config(weight='balanced'),4,True,reg)

def test_schema_excludes_visited_model_and_alias_without_mutating_old():
 bundle=old.load_case('case_1464_42_maximize');client=SimpleNamespace(settings=lambda:{})
 agent=make_agent(bundle,client);history=[bundle.baseline]
 messages=agent._build_messages(history,23)
 branches=agent._response_schema['properties']['config']['anyOf']
 assert len(branches)==7 and all(b['properties']['model_id']['enum']!=['logistic_regression'] for b in branches)
 forest=next(b for b in branches if b['properties']['model_id']['enum']==['random_forest'])
 assert forest['properties']['hyperparameters']['properties']['max_features']['anyOf'][0]['enum']==['sqrt']
 assert len(agent.base_schema['properties']['config']['anyOf'])==8
 assert 'test_macro_f1' not in messages[-1]['content']

import unittest

class PlanningPolicyTests(unittest.TestCase):
 def test_equivalence(self):test_equivalence_is_metadata_sensitive()
 def test_schema(self):test_schema_excludes_visited_model_and_alias_without_mutating_old()

if __name__=='__main__':unittest.main()
