"""Canonical Python types for unambiguous JSON numeric enum values.

JSON Schema considers 1 and 1.0 the same numeric value; sklearn does not.
Only the LLM wire boundary is adapted. The registry/runtime validator is unchanged.
"""
from dataclasses import replace
from src.registry import get_registry
from src.llm.parsing import parse_llm_response as original_parse


def canonical_hyperparameters(model_id, parameters, registry=None):
    reg=registry or get_registry();spec=reg.get_model_spec(model_id);out=dict(parameters)
    for name,value in parameters.items():
        domain=spec.parameters.get(name)
        if domain is None or domain.choices is None or type(value) not in (int,float):continue
        matches=[choice for choice in domain.choices if type(choice) in (int,float) and choice==value]
        if len(matches)>1:raise ValueError('Ambiguous JSON numeric enum: '+name)
        if len(matches)==1:out[name]=matches[0]
    return out


def parse_wire(text,dataset,seed,*,decision_version=1):
    proposal=original_parse(text,dataset,seed,decision_version=decision_version)
    if proposal.config is not None and proposal.parse_error is None:
        try:
            hp=canonical_hyperparameters(proposal.config.model_id,proposal.config.hyperparameters)
            proposal.config=replace(proposal.config,hyperparameters=hp)
        except (KeyError,ValueError) as exc:
            proposal.parse_error='Invalid registry wire config: '+str(exc)
    # Preserve raw_json and raw_response exactly; only execution config gets canonical types.
    return proposal


def install():
    import src.proposers.llm_agent as module
    module.parse_llm_response=parse_wire
