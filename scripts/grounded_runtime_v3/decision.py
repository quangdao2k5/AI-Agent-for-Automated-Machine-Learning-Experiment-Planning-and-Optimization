"""Typed future actions, exact change inventory and latest-test plan binding.

These checks do not certify arbitrary prose or scientific causal claims.
"""
from copy import deepcopy
from dataclasses import replace
import json

from scripts.grounded_runtime_v2.runtime import build_memory as memory_v2
from scripts.policy_json_adapter import parse_wire as parse_v2, canonical_hyperparameters
from src.llm.parsing import build_response_schema as schema_v2, constrain_evidence_schema as constrain_v2
from src.llm.parsing import LLMProposal, _object, _build_config
from src.llm.memory import compact_config, validate_evidence as evidence_v2
from src.registry import get_registry
from src.storage import get_best_so_far
from src.validator import normalize_config

PROTOCOL = {
    'task': 'binary_tabular_classification', 'metric': 'mean_cv_macro_f1',
    'evaluation': 'same_fixed_3_fold_development_CV_for_every_experiment',
    'agent_cannot_change': ['data_split', 'cv_folds', 'seed', 'metric', 'target', 'features', 'test_set'],
    'unavailable_operations': ['repeat_cv', 'new_cv_split', 'feature_engineering', 'new_model', 'external_data'],
    'duplicate_configuration': 'rejected; repeating a configuration is not an allowed stability test',
}


def action_catalog(registry=None):
    registry = registry or get_registry()
    actions = []
    for model in registry.get_model_ids():
        actions.append('switch_model:' + model)
        for parameter in registry.get_model_spec(model).parameters:
            actions.append(f'tune_hyperparameters:{model}:{parameter}')
        if len(registry.get_model_spec(model).class_weight_options) > 1:
            actions.append('change_class_weight:' + model)
    actions += ['change_preprocessing:numeric_imputation', 'change_preprocessing:numeric_scaling']
    return sorted(actions)


def normalized_wire(config, registry=None):
    registry = registry or get_registry()
    if isinstance(config, dict):
        config = _build_config(config, 'wire', 0)
    hp = canonical_hyperparameters(config.model_id, config.hyperparameters, registry)
    return compact_config(normalize_config(replace(config, hyperparameters=hp), registry))


def config_changes(before, after, registry=None):
    """Compare to the measured incumbent. Model-specific parameters travel with model.

    Same-model hyperparameters are individual components; when switching families,
    the new family's parameters are intrinsic to the model change, not comparable
    old/new settings. Preprocessing/class_weight remain independently countable.
    """
    before, after = normalized_wire(before, registry), normalized_wire(after, registry)
    changes = []
    if before['model_id'] != after['model_id']:
        changes.append({'component': 'model', 'before': before['model_id'], 'after': after['model_id']})
    else:
        for name in sorted(set(before['hyperparameters']) | set(after['hyperparameters'])):
            old, new = before['hyperparameters'].get(name), after['hyperparameters'].get(name)
            if old != new:
                changes.append({'component': 'hyperparameters.'+name, 'before': old, 'after': new})
    for name in ('numeric_imputation', 'numeric_scaling'):
        old, new = before['preprocessing'][name], after['preprocessing'][name]
        if old != new:
            changes.append({'component': 'preprocessing.'+name, 'before': old, 'after': new})
    if before['class_weight'] != after['class_weight']:
        changes.append({'component': 'class_weight', 'before': before['class_weight'], 'after': after['class_weight']})
    return changes


def build_memory(history, entries, budget_remaining, registry, *, max_chars=24000):
    # Reserve room for explicit protocol/latest-test facts, then enforce the final limit.
    memory = memory_v2(history, entries, budget_remaining, registry, max_chars=max_chars-5000)
    memory['evaluation_protocol'] = PROTOCOL
    memory['allowed_plan_actions'] = action_catalog(registry)
    best = get_best_so_far(history)
    memory['proposal_reference'] = {'experiment_id': best.experiment_id, 'config': compact_config(best.config)} if best else None
    latest = history[-1] if history else None
    previous = get_best_so_far(history[:-1])
    matches = [e for e in entries if latest and e.get('experiment_id') == latest.experiment_id
               and e.get('status') == 'executed' and e.get('decision')]
    if len(matches) > 1:
        raise ValueError('Ambiguous plan for latest experiment')
    entry = matches[0] if matches else None
    decision = entry['decision'] if entry else None
    memory['latest_test'] = {
        'experiment_id': latest.experiment_id if latest else None,
        'plan_experiment_id': latest.experiment_id if entry else None,
        'tested_hypothesis': decision.get('hypothesis') if decision else None,
        'tested_expectation': decision.get('expected_outcome') if decision else None,
        'conditional_plan_recorded_for_this_test': decision.get('conditional_plan') if decision else None,
        'reference_before_test': previous.experiment_id if previous else None,
        'actual_changes_vs_previous_incumbent': config_changes(previous.config, latest.config, registry)
            if previous and latest and latest.config else [],
    }
    if memory['latest_review'] is not None:
        memory['latest_review']['has_previous_agent_plan'] = entry is not None
    if len(json.dumps(memory, ensure_ascii=False, separators=(',', ':'), allow_nan=False)) > max_chars:
        raise ValueError('Protocol-aware memory exceeds limit; no API request')
    return memory


def build_response_schema(registry, *, decision_version=2):
    if decision_version != 2:
        raise ValueError('Grounded v3 extends feedback schema v2 only')
    schema = schema_v2(registry, decision_version=2)
    props = schema['properties']
    props['reflection']['properties']['result_vs_incumbent']['enum'].append('initial_baseline')
    props['reflection']['properties']['reviewed_plan_experiment_id'] = {'type': ['string', 'null']}
    props['reflection']['required'].append('reviewed_plan_experiment_id')
    actions = {'type': 'string', 'enum': action_catalog(registry)}
    props['conditional_plan'] = _object({'if_improved': deepcopy(actions), 'otherwise': deepcopy(actions)})
    components = ['model', 'class_weight', 'preprocessing.numeric_imputation', 'preprocessing.numeric_scaling']
    components += sorted({'hyperparameters.'+name for model in registry.get_model_ids()
                          for name in registry.get_model_spec(model).parameters})
    props['change_summary'] = _object({
        'reference_experiment_id': {'type': 'string'},
        'changed_components': {'type': 'array', 'items': {'type': 'string', 'enum': components}},
        'attribution': {'type': 'string', 'enum': ['single_component', 'joint_change', 'no_change']},
    })
    schema['required'].append('change_summary')
    return schema


def constrain_evidence_schema(template, memory):
    schema = constrain_v2(template, memory)
    plan_id = memory['latest_test']['plan_experiment_id']
    schema['properties']['reflection']['properties']['reviewed_plan_experiment_id'] = (
        {'type': 'null'} if plan_id is None else {'type': 'string', 'enum': [plan_id]})
    schema['properties']['change_summary']['properties']['reference_experiment_id'] = {
        'type': 'string', 'enum': [memory['proposal_reference']['experiment_id']]}
    return schema


def parse_wire(text, dataset, seed, *, decision_version=2):
    data = None
    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError('Decision must be an object')
        plan = data.get('conditional_plan')
        if not isinstance(plan, dict) or set(plan) != {'if_improved', 'otherwise'}:
            raise ValueError('conditional_plan requires two registry actions')
        if any(type(v) is not str or v not in action_catalog() for v in plan.values()):
            raise ValueError('Conditional plan contains unavailable action')
        reflection = data.get('reflection')
        if not isinstance(reflection, dict) or set(reflection) != {
            'last_experiment_id', 'result_vs_incumbent', 'plan_update', 'reviewed_plan_experiment_id'}:
            raise ValueError('Reflection must bind to the latest tested plan')
        plan_id = reflection['reviewed_plan_experiment_id']
        if plan_id is not None and (type(plan_id) is not str or not plan_id):
            raise ValueError('Invalid reviewed plan ID')
        change = data.get('change_summary')
        if not isinstance(change, dict) or set(change) != {'reference_experiment_id', 'changed_components', 'attribution'}:
            raise ValueError('Missing change summary')
        if type(change['reference_experiment_id']) is not str or not change['reference_experiment_id']:
            raise ValueError('Invalid reference experiment')
        if not isinstance(change['changed_components'], list) or any(type(v) is not str for v in change['changed_components']):
            raise ValueError('Invalid changed components')
        wire = deepcopy(data)
        del wire['change_summary']
        del wire['reflection']['reviewed_plan_experiment_id']
        wire['conditional_plan'] = json.dumps(plan, sort_keys=True)
        parsed = parse_v2(json.dumps(wire, allow_nan=False), dataset, seed, decision_version=2)
        parsed.raw_json = data  # retain exactly the original response for audit and binding
        return parsed
    except (TypeError, KeyError, ValueError) as exc:
        return LLMProposal(raw_json=data, parse_error='Invalid grounded-v3 decision: '+str(exc))


def validate_evidence(decision, memory):
    wire = deepcopy(decision)
    reviewed = wire['reflection'].pop('reviewed_plan_experiment_id')
    result = evidence_v2(wire, memory)
    if reviewed != memory['latest_test']['plan_experiment_id']:
        raise ValueError('Reflection refers to a different tested plan')
    reference = memory['proposal_reference']
    summary = decision['change_summary']
    if summary['reference_experiment_id'] != reference['experiment_id']:
        raise ValueError('Change summary must compare with the incumbent')
    actual = config_changes(reference['config'], decision['config'])
    names = [item['component'] for item in actual]
    if sorted(summary['changed_components']) != sorted(names):
        raise ValueError('Changed components mismatch; actual='+json.dumps(names))
    attribution = 'no_change' if not names else 'single_component' if len(names) == 1 else 'joint_change'
    if summary['attribution'] != attribution:
        raise ValueError('Attribution mismatch; actual='+attribution)
    possible = set()
    if 'model' in names:
        possible.add('switch_model')
    if any(n.startswith('hyperparameters.') for n in names):
        possible.add('tune_hyperparameters')
    if any(n.startswith('preprocessing.') for n in names):
        possible.add('change_preprocessing')
    if 'class_weight' in names:
        possible.add('change_class_weight')
    if names and decision['action_type'] not in possible:
        raise ValueError('Action type does not match actual configuration changes')
    if any(v not in memory['allowed_plan_actions'] for v in decision['conditional_plan'].values()):
        raise ValueError('Plan action outside supplied protocol')
    return {**result, 'latest_plan_binding_checked': True, 'conditional_plan_actions_checked': True,
            'actual_changes': actual, 'attribution': attribution, 'change_summary_checked': True}
