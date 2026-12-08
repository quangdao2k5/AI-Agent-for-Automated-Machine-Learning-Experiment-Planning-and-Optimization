"""Choose a validated action, not an unbounded free-form configuration.

Candidate construction never reads scores/status. The matched treatments differ
only in the measured feedback and the plans produced from it. Free text is NOT
claimed to be automatically verified reasoning.
"""
import json
import math
import random
from copy import deepcopy
from dataclasses import replace
from scripts.matched_v1.decision import validate_shape
from scripts.quality_v1.feedback import context
from scripts.planning_v5.runtime import effective_signature
from src.registry import get_registry
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.llm.memory import compact_config
from src.validator import normalize_config, validate_config

SYSTEM = '''Choose the next ML experiment to maximize development CV macro-F1.
Select exactly one candidate_id from the supplied menu; Python has validated the
configuration. The menu mixes default settings, controlled one-setting changes
and randomized configurations, and excludes already tried equivalent settings.
First cover all eight families; after coverage, three consecutive trials of one
family trigger one trial of another family. This is the same policy in both arms.
Use supplied measurements when present. Compare competitive families and paired
class-weight settings; do not extrapolate a weighting benefit across families.
Check train-CV gaps and fold variation. Prefer informative controlled comparisons;
more trees alone does not fix excessive model complexity. If improvements stall,
reconsider regularization or another competitive family. Treat small differences
as uncertain and avoid attributing causality to multiple simultaneous changes.
If experiment_feedback is null, there are NO measured outcomes: choose from data
metadata and configuration history, never describe earlier runs as successful or
better. basis_ids refer to tried configurations; with feedback they also link to
measured records. Cite 1-3 relevant supplied IDs. Python resolves exact numbers.
Reflect briefly on the latest trial if its outcome is supplied, otherwise state
that its outcome is unknown. Distinguish hypotheses from observations. Explain
why this candidate is useful, expected observation, and a conditional next plan.
Return one short sentence per text field. Do not invent scores or request test
labels, changed folds/seed, or settings outside this menu. Final selection uses
a fixed shortlist and two further development CV splits, not test results.
'''


def key(config, metadata):
    return effective_signature(config, metadata['n_features'], not metadata.get('missing_values'), get_registry())


def neighbours(parent, registry):
    """One component at a time, including paired weighting and adjacent HP values."""
    spec = registry.get_model_spec(parent.model_id)
    for weight in spec.class_weight_options:
        if weight != parent.class_weight:
            yield replace(parent, class_weight=weight), 'class_weight'
    for name, domain in spec.parameters.items():
        current = parent.hyperparameters[name]
        if domain.choices is not None:
            choices = domain.choices
            idx = next(i for i, v in enumerate(choices) if type(v) is type(current) and v == current)
            values = [choices[i] for i in (idx-1,idx+1) if 0 <= i < len(choices)]
        else:
            values = [max(domain.low, current/10), min(domain.high, current*10)] if domain.log else [domain.low, domain.high]
        for value in values:
            if value != current:
                yield replace(parent, hyperparameters={**parent.hyperparameters, name:value}), name
    for scaling in registry.get_numeric_scaling_options():
        if scaling != parent.preprocessing.numeric_scaling:
            yield replace(parent, preprocessing=replace(parent.preprocessing,numeric_scaling=scaling)), 'numeric_scaling'
    for imputation in registry.get_numeric_imputation_options():
        if imputation != parent.preprocessing.numeric_imputation:
            yield replace(parent, preprocessing=replace(parent.preprocessing,numeric_imputation=imputation)), 'numeric_imputation'


def candidates(history, metadata, per_model=6):
    registry = get_registry()
    models = registry.get_model_ids()
    untried = [m for m in models if m not in {r.config.model_id for r in history}]
    allowed = untried or models
    if not untried and len(history) >= 3 and len({r.config.model_id for r in history[-3:]}) == 1:
        allowed = [m for m in models if m != history[-1].config.model_id]
    seed = history[0].config.seed
    rng = random.Random(seed*1009+len(history)*9176)
    seen = {key(r.config,metadata) for r in history}
    out=[]
    for model in allowed:
        spec=registry.get_model_spec(model)
        base=ExperimentConfig(model,spec.defaults,PreprocessingConfig(),dataset=history[0].config.dataset,seed=seed,experiment_id='candidate')
        proposals=[]
        # Include both untried default weight settings, not the empirically best one.
        proposals += [(replace(base,class_weight=w),'default',None) for w in spec.class_weight_options]
        parents=[r for r in reversed(history) if r.config.model_id == model]
        local=[]
        for parent in parents:
            local.extend((cfg,'change_'+name,parent.experiment_id) for cfg,name in neighbours(parent.config,registry))
        rng.shuffle(local)
        # Reserve two places for global random exploration; remaining local/default.
        count=0
        def add(cfg,kind,parent_id):
            nonlocal count
            cfg=normalize_config(cfg,registry)
            if not metadata.get('missing_values'):
                cfg=replace(cfg,preprocessing=replace(cfg.preprocessing,numeric_imputation='median'))
            signature=key(cfg,metadata)
            if signature in seen or not validate_config(cfg,registry).is_valid:
                return
            seen.add(signature);count+=1
            out.append({'candidate_id':f'c{len(out)+1:02d}','kind':kind,'parent_id':parent_id,'config':compact_config(cfg)})
        for cfg,kind,parent_id in proposals+local:
            if count >= per_model-2:break
            add(cfg,kind,parent_id)
        for _ in range(200):
            if count >= per_model:break
            hp={name:(rng.choice(d.choices) if d.choices is not None else float(math.exp(rng.uniform(math.log(d.low),math.log(d.high))) if d.log else rng.uniform(d.low,d.high))) for name,d in spec.parameters.items()}
            add(replace(base,hyperparameters=hp,class_weight=rng.choice(spec.class_weight_options),preprocessing=PreprocessingConfig(rng.choice(registry.get_numeric_imputation_options()),rng.choice(registry.get_numeric_scaling_options()))),'global_random',None)
    if not out:raise ValueError('No new legal action remains')
    return out


def build_request(history, metadata, *, feedback, previous_plans=(), validation_errors=()):
    supplied=context(history,metadata,24-len(history),feedback=feedback)
    supplied['latest_experiment_id']=history[-1].experiment_id
    supplied['candidates']=candidates(history,metadata)
    supplied['previous_plans']=deepcopy(list(previous_plans)[-2:])
    supplied['validation_errors']=list(validation_errors)[-2:]
    props={k:{'type':'string'} for k in ('hypothesis','rationale','expected_outcome','reflection','next_plan')}
    props['candidate_id']={'type':'string','enum':[c['candidate_id'] for c in supplied['candidates']]}
    props['basis_ids']={'type':'array','minItems':1,'maxItems':3,'items':{'type':'string','enum':[r.experiment_id for r in history]}}
    schema={'type':'object','properties':props,'required':list(props),'additionalProperties':False}
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(supplied,separators=(',',':'),ensure_ascii=False,allow_nan=False)}]
    return messages,schema,supplied


def validate_response(raw,schema,supplied,history,*,dataset,seed,experiment_id):
    decision=json.loads(raw);validate_shape(decision,schema)
    candidate=next(c for c in supplied['candidates'] if c['candidate_id']==decision['candidate_id'])
    c=candidate['config']
    cfg=ExperimentConfig(c['model_id'],c['hyperparameters'],PreprocessingConfig(**c['preprocessing']),c['class_weight'],dataset,seed,experiment_id)
    verdict=validate_config(cfg,get_registry())
    if not verdict.is_valid:raise ValueError('; '.join(verdict.errors))
    if key(cfg,supplied['dataset']) in {key(r.config,supplied['dataset']) for r in history}:
        raise ValueError('Equivalent candidate already attempted')
    # Bind references to exactly what the LLM saw; no generated copies of metrics.
    tried={r['experiment_id']:r for r in supplied['tried']}
    records={r['experiment_id']:r for r in supplied['experiment_feedback'] or []}
    audit={'basis':[{'tried':tried[i],'measurement':records.get(i)} for i in decision['basis_ids']],
           'latest_experiment_id':supplied['latest_experiment_id'],'candidate':candidate,
           'free_text_verified':False,'automatic_validation':'candidate membership, registry, duplicate and reference binding only'}
    return cfg,decision,audit
