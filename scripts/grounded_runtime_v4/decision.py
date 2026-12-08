"""Change inventory is derived from configurations, never a paid LLM guessing task."""
from copy import deepcopy
import json

from scripts.grounded_runtime_v3 import decision as v3
from src.llm.parsing import LLMProposal

build_memory = v3.build_memory
config_changes = v3.config_changes


def build_response_schema(registry, *, decision_version=2):
    schema = v3.build_response_schema(registry, decision_version=decision_version)
    del schema['properties']['change_summary']
    schema['required'].remove('change_summary')
    return schema


def constrain_evidence_schema(template, memory):
    from src.llm.parsing import constrain_evidence_schema as base
    schema = base(template, memory)
    pid = memory['latest_test']['plan_experiment_id']
    schema['properties']['reflection']['properties']['reviewed_plan_experiment_id'] = (
        {'type':'null'} if pid is None else {'type':'string','enum':[pid]})
    return schema


def parse_wire(text, dataset, seed, *, decision_version=2):
    raw = None
    try:
        raw = json.loads(text)
        if not isinstance(raw, dict) or 'change_summary' in raw:
            raise ValueError('Change summary belongs to Python audit, not LLM output')
        temporary = deepcopy(raw)
        # Compatibility with the frozen parser; placeholder never enters raw output/audit.
        temporary['change_summary'] = {'reference_experiment_id':'parser_only',
                                        'changed_components':[], 'attribution':'no_change'}
        parsed = v3.parse_wire(json.dumps(temporary, allow_nan=False), dataset, seed, decision_version=decision_version)
        parsed.raw_json = raw
        return parsed
    except (ValueError, TypeError) as exc:
        return LLMProposal(raw_json=raw, parse_error='Invalid grounded-v4 decision: '+str(exc))


def validate_evidence(decision, memory):
    evaluated = deepcopy(decision)
    changes = config_changes(memory['proposal_reference']['config'], decision['config'])
    names = [row['component'] for row in changes]
    evaluated['change_summary'] = {
        'reference_experiment_id':memory['proposal_reference']['experiment_id'],
        'changed_components':names,
        'attribution':'no_change' if not names else 'single_component' if len(names)==1 else 'joint_change'}
    checked = v3.validate_evidence(evaluated, memory)
    checked.pop('change_summary_checked')
    return {**checked, 'change_summary_source':'python_derived',
            'reference_experiment_id':memory['proposal_reference']['experiment_id'],
            'llm_change_claim_checked':False}
