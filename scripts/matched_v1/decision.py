"""Same prompt, schema and exploration policy in both feedback treatments."""
import json
from copy import deepcopy
import math
from scripts.quality_v1.feedback import SYSTEM, context, response_schema, validate_evidence
from scripts.planning_v5.runtime import effective_signature
from scripts.policy_json_adapter import canonical_hyperparameters
from src.registry import get_registry
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.validator import normalize_config, validate_config

POLICY = '''Objective: maximize development CV macro-F1. The evaluator chooses the
final configuration from a fixed shortlist using two additional development CV
splits; no test feedback is available. Initialization is LR and counts toward the
24-experiment limit. First try every untried model family (enforced by schema),
then compare and refine promising configurations. Hyperparameters with continuous
domains must respect supplied bounds. The schema enumerates all other choices.
Class weighting helpful for one family need not help another. Consider controlled
comparisons and robustness rather than treating tiny CV differences as certainty.
When measured feedback exists, cite at least one supplied successful measurement
and reflect on the latest experiment. Do not infer causes from one score difference.
When feedback is absent, plan using metadata and tried configurations only.
Return concise explanations. Never claim an unexecuted experiment succeeded.
'''


def build_request(history, metadata, *, feedback, previous_plans=(), validation_errors=()):
    registry = get_registry()
    supplied = context(history, metadata, 24-len(history), feedback=feedback)
    # Previous plans belong to this session only; no replay from the other arm.
    supplied['previous_plans'] = deepcopy(list(previous_plans)[-3:])
    supplied['validation_errors'] = list(validation_errors)[-2:]
    supplied['continuous_bounds'] = {
        model: {name: {'low': d.low, 'high': d.high, 'log': d.log}
                for name, d in registry.get_model_spec(model).parameters.items() if d.choices is None}
        for model in registry.get_model_ids()}
    schema = deepcopy(response_schema(registry))
    branches = schema['properties']['config']['anyOf']
    untried = supplied['untried_models']
    if untried:
        branches[:] = [b for b in branches if b['properties']['model_id']['enum'][0] in untried]
    if not metadata.get('missing_values'):
        for branch in branches:
            branch['properties']['preprocessing']['properties']['numeric_imputation'] = {'type': 'string', 'enum': ['median']}
    messages = [{'role': 'system', 'content': SYSTEM+POLICY},
                {'role': 'user', 'content': json.dumps(supplied, ensure_ascii=False, separators=(',', ':'), allow_nan=False)}]
    return messages, schema, supplied


def validate_shape(value, schema):
    """Validate only the closed schema vocabulary emitted here; fail on new keywords."""
    if set(schema) - {'anyOf', 'type', 'enum', 'properties', 'required', 'additionalProperties', 'items', 'minItems', 'maxItems'}:
        raise ValueError('Unsupported schema keyword')
    if 'anyOf' in schema:
        for branch in schema['anyOf']:
            try:
                validate_shape(value, branch)
                return
            except ValueError:
                pass
        raise ValueError('Value matches no permitted schema branch')
    checks = {'object': type(value) is dict, 'array': type(value) is list,
              'string': type(value) is str, 'null': value is None,
              'integer': type(value) in (int, float) and math.isfinite(value) and int(value) == value,
              'number': type(value) in (int, float) and math.isfinite(value)}
    if not checks.get(schema.get('type'), False):
        raise ValueError('Wrong output type')
    if 'enum' in schema and value not in schema['enum']:
        raise ValueError('Value outside permitted choices')
    if schema['type'] == 'object':
        if set(value) != set(schema['required']) or schema.get('additionalProperties') is not False:
            raise ValueError('Unexpected or missing output field')
        for name, child in schema['properties'].items():
            validate_shape(value[name], child)
    if schema['type'] == 'array':
        if not schema.get('minItems', 0) <= len(value) <= schema.get('maxItems', len(value)):
            raise ValueError('Invalid array length')
        for item in value:
            validate_shape(item, schema['items'])


def validate_response(raw, schema, supplied, history, *, dataset, seed, experiment_id):
    decision = json.loads(raw)
    validate_shape(decision, schema)
    audit = validate_evidence(decision, supplied)
    records = supplied['experiment_feedback']
    if records is not None:
        if any(r['mean_cv_macro_f1'] is not None for r in records) and not decision['evidence']:
            raise ValueError('Cite a supplied measurement')
        if records and decision['reflection'] is None:
            raise ValueError('Reflect on latest supplied outcome')
    registry = get_registry()
    cfg = decision['config']
    config = ExperimentConfig(model_id=cfg['model_id'],
                              hyperparameters=canonical_hyperparameters(cfg['model_id'], cfg['hyperparameters'], registry),
                              preprocessing=PreprocessingConfig(**cfg['preprocessing']), class_weight=cfg['class_weight'],
                              dataset=dataset, seed=seed, experiment_id=experiment_id)
    verdict = validate_config(config, registry)
    if not verdict.is_valid:
        raise ValueError('; '.join(verdict.errors))
    config = normalize_config(config, registry)
    metadata = supplied['dataset']
    key = effective_signature(config, metadata['n_features'], not metadata.get('missing_values'), registry)
    if any(effective_signature(r.config, metadata['n_features'], not metadata.get('missing_values'), registry) == key for r in history):
        raise ValueError('Equivalent configuration already attempted')
    return config, decision, audit
