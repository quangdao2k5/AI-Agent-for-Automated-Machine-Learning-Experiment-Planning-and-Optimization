"""Deterministic executable edits for a diagnostic; not an LLM policy or oracle input."""
from copy import deepcopy
from dataclasses import replace
from scripts.planning_v6.decision import key
from scripts.planning_v7.decision import build_request
from src.llm.memory import compact_config
from src.registry import get_registry
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.validator import normalize_config, validate_config


def differences(parent, candidate):
    a,b=compact_config(parent),compact_config(candidate)
    out=[]
    for field in sorted(set(a)|set(b)):
        if isinstance(a.get(field),dict) and isinstance(b.get(field),dict):
            for sub in sorted(set(a[field])|set(b[field])):
                x,y=a[field].get(sub),b[field].get(sub)
                if type(x) is not type(y) or x!=y:out.append({'field':field+'.'+sub,'before':x,'after':y})
        elif type(a.get(field)) is not type(b.get(field)) or a.get(field)!=b.get(field):
            out.append({'field':field,'before':a.get(field),'after':b.get(field)})
    return out


def build_actions(history, metadata, min_train_size):
    """All categorical alternatives, continuous x0.5/x2; other-family defaults.

    Incumbent selection reads supplied prefix scores only. Never read future scores,
    current probe outcomes, or test data. This finite set is not the full registry.
    """
    reg=get_registry()
    parent=max((r for r in history if r.status=='success'),key=lambda r:r.mean_cv_macro_f1)
    _,schema,_=build_request(history,metadata,feedback=False)
    allowed={b['properties']['model_id']['enum'][0] for b in schema['properties']['config']['anyOf']}
    seen={key(r.config,metadata) for r in history};actions=[]
    def add(cfg,kind):
        cfg=normalize_config(cfg,reg)
        if not metadata.get('missing_values'):
            cfg=replace(cfg,preprocessing=replace(cfg.preprocessing,numeric_imputation='median'))
        signature=key(cfg,metadata)
        if cfg.model_id not in allowed or signature in seen or not validate_config(cfg,reg,min_train_size).is_valid:return
        changes=differences(parent.config,cfg)
        if not changes:return
        if kind=='single_setting' and len(changes)!=1:raise AssertionError('Not a one-setting edit')
        seen.add(signature)
        aid=f'action_{len(actions)+1:03d}'
        cfg=replace(cfg,experiment_id=aid)
        actions.append({'action_id':aid,'kind':kind,'reference_id':parent.experiment_id,
                        'changes':changes,'effective_signature':signature,'config':cfg.to_dict()})
    spec=reg.get_model_spec(parent.config.model_id)
    for name,domain in spec.parameters.items():
        value=parent.config.hyperparameters[name]
        choices=domain.choices if domain.choices is not None else [max(domain.low,value/2),min(domain.high,value*2)]
        for choice in choices:
            add(replace(parent.config,hyperparameters={**parent.config.hyperparameters,name:choice}),'single_setting')
    for weight in spec.class_weight_options:add(replace(parent.config,class_weight=weight),'single_setting')
    for scaling in reg.get_numeric_scaling_options():
        add(replace(parent.config,preprocessing=replace(parent.config.preprocessing,numeric_scaling=scaling)),'single_setting')
    for imp in reg.get_numeric_imputation_options():
        add(replace(parent.config,preprocessing=replace(parent.config.preprocessing,numeric_imputation=imp)),'single_setting')
    for model in reg.get_model_ids():
        if model==parent.config.model_id:continue
        other=reg.get_model_spec(model)
        for weight in other.class_weight_options:
            cfg=ExperimentConfig(model,deepcopy(other.defaults),PreprocessingConfig('median','standard'),weight,
                                 parent.config.dataset,parent.config.seed,'template')
            add(cfg,'switch_family_default')
    return {'incumbent_id':parent.experiment_id,'incumbent_cv':parent.mean_cv_macro_f1,
            'incumbent_config':parent.config.to_dict(),'allowed_models':sorted(allowed),'actions':actions}
