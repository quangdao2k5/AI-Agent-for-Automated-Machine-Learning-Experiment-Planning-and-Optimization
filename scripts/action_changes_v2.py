"""Typed identity correction for continuous domains; historical keys stay frozen."""
from dataclasses import replace
from scripts.action_changes_v1 import build_actions as original_actions
from scripts.planning_v6.decision import key as historical_key
from src.registry import get_registry
from src.validator import normalize_config,validate_config
from src.llm.integrity import decode_config


def effective_key(config,metadata):
    reg=get_registry();config=normalize_config(config,reg)
    if not validate_config(config,reg).is_valid:raise ValueError('Invalid configuration for semantic identity')
    spec=reg.get_model_spec(config.model_id);hp=dict(config.hyperparameters)
    for name,domain in spec.parameters.items():
        if domain.choices is None and domain.param_type=='float':
            hp[name]=float(hp[name])
            if hp[name]==0:hp[name]=0.0
    # Discrete choices retain Python types: max_features=1 is not max_features=1.0.
    return historical_key(replace(config,hyperparameters=hp),metadata)


def build_actions(history,metadata,min_train_size):
    original=original_actions(history,metadata,min_train_size)
    seen={effective_key(r.config,metadata):r.experiment_id for r in history}
    kept=[];removed=[]
    for action in original['actions']:
        cfg=decode_config(action['config'],get_registry());signature=effective_key(cfg,metadata)
        if signature in seen:
            removed.append({'action_id':action['action_id'],'equivalent_to':seen[signature],
                            'reason':'same executable configuration after continuous-number canonicalization'})
        else:
            kept.append({**action,'canonical_signature':signature});seen[signature]=action['action_id']
    return {**original,'actions':kept,'excluded_numeric_aliases':removed}
