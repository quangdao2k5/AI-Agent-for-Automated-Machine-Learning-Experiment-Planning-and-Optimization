from copy import deepcopy
from collections import Counter
import json,math
from pathlib import Path
from scripts.grounded_runtime_v4 import runtime as old
from scripts.grounded_runtime_v2.runtime import isolated_module
from src.proposer import ProposerFatalError
from src.validator import normalize_config
ROOT=Path(__file__).resolve().parents[2]

def effective_signature(config,n_features,no_missing,registry):
    d=normalize_config(config,registry).to_dict()
    for key in ['experiment_id','dataset','seed']:d.pop(key,None)
    if no_missing:d['preprocessing']['numeric_imputation']='median'
    if d['model_id'] in ('random_forest','extra_trees'):
        value=d['hyperparameters']['max_features']
        if value=='sqrt':value=max(1,int(math.sqrt(n_features)))
        elif value=='log2':value=max(1,int(math.log2(n_features)))
        elif isinstance(value,float):value=max(1,int(value*n_features))
        d['hyperparameters']['max_features']=value
    return json.dumps(d,sort_keys=True)

class PlanningAgent(old.DerivedFactsAgent):
    def session_metadata(self):return {**super().session_metadata(),'planning_policy':'coverage-v5','equivalence':'no-missing-imputation+forest-feature-count'}
    def _build_messages(self,history,budget_remaining):
        messages=super()._build_messages(history,budget_remaining)
        counts=Counter(r.config.model_id for r in history)
        untried=[m for m in self.registry.get_model_ids() if m not in counts]
        best=-1;stale=0
        for r in history:
            if r.status=='success' and r.mean_cv_macro_f1>best+1e-12:best=r.mean_cv_macro_f1;stale=0
            else:stale+=1
        weights={m:sorted({str(r.config.class_weight) for r in history if r.config.model_id==m}) for m in counts}
        state={'model_counts':dict(counts),'untried_models':untried,'slots_without_improvement':stale,'class_weights_tried_per_model':weights,
               'phase':'explore_untried' if untried else 'compare_and_refine'}
        self._response_schema=deepcopy(self.base_schema)
        branches=self._response_schema['properties']['config']['anyOf']
        if untried:branches[:]=[c for c in branches if c['properties']['model_id']['enum'][0] in untried]
        for c in branches:
            if self.no_missing:c['properties']['preprocessing']['properties']['numeric_imputation']={'type':'string','enum':['median']}
            if c['properties']['model_id']['enum'][0] in ('random_forest','extra_trees'):
                hp=c['properties']['hyperparameters']['properties']['max_features']
                if int(math.sqrt(self.n_features))==int(math.log2(self.n_features)):
                    hp['anyOf'][0]['enum']=['sqrt']
        messages.append({'role':'user','content':'Planning audit (derived only from development history):\n'+json.dumps(state,separators=(',',':'))})
        if sum(len(m['content']) for m in messages)>40000:raise ProposerFatalError('Planning payload too long')
        return messages
    def propose(self,history,budget_remaining):
        c=super().propose(history,budget_remaining)
        if history:
            sig=effective_signature(c,self.n_features,self.no_missing,self.registry)
            if any(effective_signature(r.config,self.n_features,self.no_missing,self.registry)==sig for r in history):
                self.reject(c,'Equivalent configuration already measured (imputation or feature-count alias). Choose a genuinely different configuration.')
                raise ValueError('Equivalent configuration already measured')
        return c

def make_agent(bundle,client):
    previous=old.make_agent(bundle,client);r=bundle.case['request']
    a=PlanningAgent(r['dataset'],r['seed'],llm_client=client,decision_version=2,payload_version=1,dataset_summary=previous._dataset_summary)
    a.n_features=len(bundle.columns);a.no_missing=not bool(bundle.X.isna().any().any());a.base_schema=deepcopy(a._response_schema)
    a._system_prompt=previous._system_prompt+'''
Planning policy v5: First evaluate one configuration from each untried model family;
JSON schema restricts the next model until coverage is complete. You choose its
hyperparameters, class weighting, preprocessing, hypothesis and plan. Then compare
competitive families and refine using measured evidence. If progress stalls, reconsider
family and assumptions rather than repeatedly changing C or forest tree count.
A class_weight improvement for LR is NOT evidence it benefits another family.
When promising models have only one weight setting tested, consider a paired comparison
holding other settings fixed. Small CV differences do not prove improvement in generalization.
No missing values means mean/median imputation is equivalent: use canonical median.
Forest sqrt/log2 aliases with identical feature count are equivalent, not new experiments.
Do not change folds, use test data, or claim a global optimum. Reconcile your future plan
with mandatory untried-model exploration while it is active.
'''
    return a

def sources():
    from scripts.grounded_suite import sha
    return {**old.source_hashes(),**{str(p.relative_to(ROOT)):sha(p) for p in Path(__file__).parent.glob('*.py')}}
runner=isolated_module('scripts.planning_v5._runner',ROOT/'scripts/grounded_runtime/runner.py')
runner.make_agent=make_agent;runner.validate_bound_decision=old.validate_bound_decision;runner.source_hashes=sources
