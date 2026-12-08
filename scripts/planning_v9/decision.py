"""Select a legal edit from configuration history, without ranking by hidden outcomes."""
import json
from copy import deepcopy
from dataclasses import replace
from scripts.planning_v8 import decision as v8
from scripts.action_changes_v1 import differences
from scripts.action_changes_v2 import effective_key
from scripts.matched_v1.decision import validate_shape
from src.registry import get_registry
from src.schemas import ExperimentConfig,PreprocessingConfig
from src.llm.integrity import decode_config
from src.llm.memory import compact_config
from src.validator import normalize_config,validate_config

SYSTEM='''Select one executable action to maximize development repeated-CV macro-F1.
The action pool is built from tried configurations only, identically for both arms;
it contains one-setting edits of all prior configs and other-family default templates.
Each action has a reference_id and a precise diff; Python compiles it to a full config.
Scores for these proposed actions are NOT supplied. Never claim an unrun action works.
If experiment_feedback is null, measured outcomes are unknown; observation.outcome
must be unknown and observation.previous_incumbent_id null. Use metadata and configs.
With feedback, compare supplied repeated scores and class precision/recall. Distinguish
latest_result from incumbent, reflect on the actual latest trial, and use measurements
to choose a testable change. Prefer a controlled comparison that addresses a concrete
observed weakness; do not assume more capacity or stronger regularization always helps.
A train-CV gap does not prove underfitting. Follow parameter_semantics. Treat small
differences and fold variability as uncertain, not significance. Compare weight effects
within a family. Remain willing to try a different competitive family.
Return action_id, 1-3 basis_ids, observation and one brief sentence in each text field:
hypothesis, rationale, expected_outcome, reflection, next_plan. State the actual field
change shown by the chosen action. Cite the reference configuration in basis_ids when
the action has one. Do not fabricate metric values or rewrite execution configs.
Keep conditional next plans; no test labels or changes to folds/seed. Numeric evidence
and configuration diffs are bound by Python; causal interpretations are hypotheses.
'''


def pool(history,metadata):
    reg=get_registry()
    # This call takes the blind branch: all constraints depend on configs, not outcomes.
    _,base,_=v8.build_request(history,metadata,feedback=False)
    allowed={b['properties']['model_id']['enum'][0] for b in base['properties']['config']['anyOf']}
    seen={effective_key(r.config,metadata) for r in history};out=[]
    def add(cfg,reference,kind):
        cfg=normalize_config(cfg,reg)
        if not metadata.get('missing_values'):
            cfg=replace(cfg,preprocessing=replace(cfg.preprocessing,numeric_imputation='median'))
        if cfg.model_id not in allowed or not validate_config(cfg,reg).is_valid:return
        signature=effective_key(cfg,metadata)
        if signature in seen:return
        seen.add(signature);aid=f'a{len(out)+1:03d}'
        out.append({'action_id':aid,'kind':kind,'reference_id':reference.experiment_id if reference else None,
                    'changes':differences(reference.config,cfg) if reference else [],
                    'config':compact_config(cfg)})
    # All supplied parents, not only the best or most recent successful trial.
    for r in history:
        cfg=r.config;spec=reg.get_model_spec(cfg.model_id)
        for name,d in spec.parameters.items():
            val=cfg.hyperparameters[name]
            choices=d.choices if d.choices is not None else [max(d.low,val/2),min(d.high,val*2)]
            for v in choices:add(replace(cfg,hyperparameters={**cfg.hyperparameters,name:v}),r,'single_setting')
        for w in spec.class_weight_options:add(replace(cfg,class_weight=w),r,'single_setting')
        for s in reg.get_numeric_scaling_options():add(replace(cfg,preprocessing=replace(cfg.preprocessing,numeric_scaling=s)),r,'single_setting')
        for i in reg.get_numeric_imputation_options():add(replace(cfg,preprocessing=replace(cfg.preprocessing,numeric_imputation=i)),r,'single_setting')
    for model in reg.get_model_ids():
        spec=reg.get_model_spec(model)
        for weight in spec.class_weight_options:
            cfg=ExperimentConfig(model,deepcopy(spec.defaults),PreprocessingConfig('median','standard'),weight,
                                 history[0].config.dataset,history[0].config.seed,'template')
            add(cfg,None,'family_default')
    if not out:raise ValueError('No untried action in finite pool')
    return out


def build_request(history,metadata,*,feedback,previous_plans=(),validation_errors=()):
    _,schema,ctx=v8.build_request(history,metadata,feedback=feedback,previous_plans=previous_plans,validation_errors=validation_errors)
    actions=pool(history,metadata)
    # Full configs can be reconstructed from parent+diff; default actions carry their template.
    ctx['actions']=[{k:v for k,v in a.items() if k!='config'} | ({'template':a['config']} if a['reference_id'] is None else {}) for a in actions]
    del schema['properties']['config']
    schema['properties']['action_id']={'type':'string','enum':[a['action_id'] for a in actions]}
    schema['required']=list(schema['properties'])
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(ctx,separators=(',',':'),ensure_ascii=False,allow_nan=False)}]
    return messages,schema,ctx


def validate_response(raw,schema,supplied,history,*,dataset,seed,experiment_id):
    d=json.loads(raw);validate_shape(d,schema)
    expected=v8.observation(history,supplied['experiment_feedback'] is not None)
    if d['observation']!=expected:raise ValueError('Observation contradicts supplied facts: '+json.dumps(expected))
    actions=pool(history,supplied['dataset']);a=next(x for x in actions if x['action_id']==d['action_id'])
    visible={k:v for k,v in a.items() if k!='config'} | ({'template':a['config']} if a['reference_id'] is None else {})
    if visible not in supplied['actions']:raise ValueError('Action differs from supplied pool')
    if a['reference_id'] is not None and a['reference_id'] not in d['basis_ids']:
        raise ValueError('Include action reference_id in basis_ids: '+a['reference_id'])
    cfg=decode_config({**a['config'],'dataset':dataset,'seed':seed,'experiment_id':experiment_id},get_registry())
    if effective_key(cfg,supplied['dataset']) in {effective_key(r.config,supplied['dataset']) for r in history}:
        raise ValueError('Action is equivalent to a tried configuration')
    records={x['experiment_id']:x for x in supplied['experiment_feedback'] or []}
    tried={x['experiment_id']:x for x in supplied['tried']}
    return cfg,d,{'verified_observation':expected,'action':a,
                  'basis':[{'tried':tried[i],'measurement':records.get(i)} for i in d['basis_ids']],
                  'free_text_verified':False,'scope':'action membership, actual diff, observations and references checked; prose not verified'}
