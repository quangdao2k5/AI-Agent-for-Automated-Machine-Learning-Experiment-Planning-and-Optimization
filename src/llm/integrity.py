"""Read-only bindings between accepted decisions and persisted ML configurations."""
import json

from src.proposer import INITIAL_CONFIG_KWARGS
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.validator import normalize_config, validate_config


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode_config(payload, registry):
    try:
        fields = dict(payload)
        fields['preprocessing'] = PreprocessingConfig(**fields['preprocessing'])
        config = ExperimentConfig(**fields)
        require(validate_config(config, registry).is_valid, 'Invalid recorded configuration')
        return normalize_config(config, registry)
    except (KeyError, TypeError) as exc:
        raise ValueError('Malformed recorded configuration') from exc


def require_initial_config(config, registry):
    initial = ExperimentConfig(**INITIAL_CONFIG_KWARGS, dataset=config.dataset,
                               seed=config.seed, experiment_id=config.experiment_id)
    require(normalize_config(config, registry) == normalize_config(initial, registry),
            'System initialization differs from the fixed initial configuration')


def validate_decision_config(entry, config, registry, *, initial=False):
    """Compare normalized values and identities, including the original JSON decision."""
    require(entry.get('experiment_id') == config.experiment_id, 'Decision experiment ID mismatch')
    expected = normalize_config(config, registry)
    require(decode_config(entry.get('proposed_config'), registry) == expected,
            'Decision configuration differs from recorded experiment/checkpoint')
    if initial:
        require(entry.get('source') == 'system' and entry.get('initial_config') is True,
                'First experiment must be system initialization')
        require_initial_config(config, registry)
    else:
        require(entry.get('source') == 'llm', 'Noninitial experiment must have an LLM decision')
        raw = (entry.get('decision') or {}).get('config')
        require(isinstance(raw, dict) and set(raw) == {
            'model_id', 'hyperparameters', 'preprocessing', 'class_weight'}, 'Missing original decision configuration')
        payload = {**raw, 'dataset': config.dataset, 'seed': config.seed,
                   'experiment_id': config.experiment_id}
        require(decode_config(payload, registry) == expected,
                'Original decision configuration differs from recorded experiment/checkpoint')
        try:
            raw_decision = json.loads(entry.get('raw_response', ''))
        except (ValueError, TypeError) as exc:
            raise ValueError('Missing or malformed original API response') from exc
        require(raw_decision == entry['decision'], 'Parsed decision differs from API response')
