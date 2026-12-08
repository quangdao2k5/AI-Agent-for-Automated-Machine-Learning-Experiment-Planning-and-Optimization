"""Matched ablation boundary: same prompt/schema, metrics exposed only in one arm.

Not a live proposer yet. Validates structured evidence, never arbitrary free prose.
"""
from copy import deepcopy
import math
from scripts.grounded_runtime_v4.decision import build_response_schema
from src.llm.memory import compact_config
from src.storage import get_best_so_far

SYSTEM = '''Plan the next useful ML experiment within the supplied registry and budget.
Use the common exploration policy and tried configurations. If experiment_feedback is
null, do not invent measured outcomes: return evidence=[] and reflection=null.
If measured feedback is supplied, use it to test assumptions and update the plan;
a small CV increase is not proof of generalization. Keep hypotheses distinct from facts.
Choose only permitted configurations. Never request test data or change folds/seed.
Explain the choice before execution, the expected observation and next plan.
'''
METRICS=('mean_cv_macro_f1','std_cv_macro_f1','mean_train_macro_f1')


def context(history, metadata, budget_remaining, *, feedback):
    allowed=('name','scope','n_samples','n_features','n_numeric','n_categorical','numeric_columns','categorical_columns','class_distribution','missing_values')
    out={'dataset':{k:deepcopy(metadata[k]) for k in allowed if k in metadata},
         'budget_remaining':budget_remaining,
         'tried':[{'experiment_id':r.experiment_id,'config':compact_config(r.config)} for r in history],
         'untried_models':None,'experiment_feedback':None}
    # Same coverage rule for both arms, computed without outcomes.
    from src.registry import get_registry
    out['untried_models']=[m for m in get_registry().get_model_ids() if m not in {r.config.model_id for r in history}]
    if feedback:
        out['experiment_feedback']=[{'experiment_id':r.experiment_id,'status':r.status,
             **{k:getattr(r,k) for k in METRICS},'cv_scores':deepcopy(r.cv_scores)} for r in history]
    return out


def response_schema(registry):
    obj=lambda p:{'type':'object','properties':p,'required':list(p),'additionalProperties':False}
    evidence=obj({'experiment_id':{'type':'string'},'metric':{'type':'string','enum':list(METRICS)},'value':{'type':'number'}})
    reflection=obj({'experiment_id':{'type':'string'},'assessment':{'type':'string'},'next_plan':{'type':'string'}})
    return obj({'hypothesis':{'type':'string'},'rationale':{'type':'string'},'expected_outcome':{'type':'string'},
                'config':build_response_schema(registry)['properties']['config'],
                'evidence':{'type':'array','items':evidence,'maxItems':6},
                'reflection':{'anyOf':[reflection,{'type':'null'}]}})


def validate_evidence(response, supplied):
    evidence=response['evidence'];reflection=response['reflection'];feedback=supplied['experiment_feedback']
    if feedback is None:
        if evidence or reflection is not None:raise ValueError('No measured feedback supplied; evidence/reflection must be empty/null')
        return {'structured_claims_checked':0,'free_text_verified':False}
    byid={r['experiment_id']:r for r in feedback}
    for claim in evidence:
        record=byid.get(claim['experiment_id']);metric=claim['metric'];value=claim['value']
        if record is None or metric not in METRICS:raise ValueError('Unprovided evidence')
        observed=record[metric]
        if type(value) not in (int,float) or not math.isfinite(value) or observed is None or not math.isclose(value,observed,rel_tol=0,abs_tol=1e-8):raise ValueError('Evidence value does not match supplied measurement')
    if reflection is not None and (not feedback or reflection['experiment_id']!=feedback[-1]['experiment_id']):raise ValueError('Reflection must address latest experiment')
    return {'structured_claims_checked':len(evidence),'free_text_verified':False}
