"""Strict decision shape plus registry-derived schema for OpenAI Structured Outputs."""
from __future__ import annotations

import json
from copy import deepcopy
import re
from dataclasses import dataclass, field

from src.registry import Registry
from src.schemas import ExperimentConfig, PreprocessingConfig

ACTIONS = ("switch_model", "tune_hyperparameters", "change_preprocessing", "change_class_weight")
TEXT_FIELDS = ("observation", "hypothesis", "action_type", "rationale", "expected_outcome", "conditional_plan")


@dataclass
class LLMProposal:
    observation: str = ""
    hypothesis: str = ""
    action_type: str = ""
    rationale: str = ""
    expected_outcome: str = ""
    conditional_plan: str = ""
    evidence_ids: list[str] = field(default_factory=list)
    config: ExperimentConfig | None = None
    raw_json: dict | None = None
    parse_error: str | None = None


def _object(properties):
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


def _choices(values):
    # JSON has a shared numeric domain; the Python validator also checks exact
    # types (e.g. max_features=1.0 is a fraction; 1 is a feature count).
    variants = []
    for typ, json_type in ((str, "string"), (int, "integer"), (float, "number"), (type(None), "null")):
        choices = [v for v in values if type(v) is typ]
        if choices:
            variants.append({"type": json_type, "enum": choices})
    return variants[0] if len(variants) == 1 else {"anyOf": variants}


def build_response_schema(registry: Registry, *, decision_version=1) -> dict:
    pp = _object({"numeric_imputation": _choices(registry.get_numeric_imputation_options()),
                  "numeric_scaling": _choices(registry.get_numeric_scaling_options())})
    configs = []
    for model_id in registry.get_model_ids():
        spec = registry.get_model_spec(model_id)
        hp = {name: _choices(d.choices) if d.choices is not None else {"type": "number"}
              for name, d in spec.parameters.items()}
        configs.append(_object({"model_id": {"type": "string", "enum": [model_id]},
                                "hyperparameters": _object(hp), "preprocessing": pp,
                                "class_weight": _choices(spec.class_weight_options)}))
    properties = {name: {"type": "string"} for name in TEXT_FIELDS}
    properties["action_type"] = {"type": "string", "enum": list(ACTIONS)}
    properties["evidence_ids"] = {"type": "array", "items": {"type": "string"}}
    if decision_version == 3:
        del properties['evidence_ids']
    properties["config"] = {"anyOf": configs}
    if decision_version == 2:
        properties['evidence'] = {'type': 'array', 'minItems': 1, 'maxItems': 6, 'items': _object({
            'experiment_id': {'type': 'string'}, 'metric': {'type': 'string'}, 'value': {'type': 'number'}})}
        properties['reflection'] = _object({'last_experiment_id': {'type': 'string'},
            'result_vs_incumbent': {'type': 'string', 'enum': ['improved', 'not_improved', 'failed']},
            'plan_update': {'type': 'string'}})
    return _object(properties)


def parse_llm_response(text: str, dataset: str, seed: int, *, decision_version=1) -> LLMProposal:
    proposal = LLMProposal()
    try:
        def bad_number(value):
            raise ValueError(f"Non-finite JSON number: {value}")
        data = json.loads(_strip_code_fences(text), parse_constant=bad_number)
        if not isinstance(data, dict):
            raise ValueError("Expected JSON object")
        proposal.raw_json = data
        if "config" not in data:
            raise ValueError("Missing 'config' field in response")
        expected = {*TEXT_FIELDS, "evidence_ids", "config"}
        if decision_version == 3:
            expected.remove('evidence_ids')
        if decision_version == 2:
            expected |= {'evidence', 'reflection'}
        if set(data) != expected:
            raise ValueError(f"Decision fields mismatch; missing={sorted(expected-set(data))}, extra={sorted(set(data)-expected)}")
        for key in TEXT_FIELDS:
            if not isinstance(data[key], str) or not data[key].strip():
                raise ValueError(f"{key} must be a nonempty string")
            setattr(proposal, key, data[key])
        if proposal.action_type not in ACTIONS:
            raise ValueError("Unknown action_type")
        refs = data.get("evidence_ids", [])
        if not isinstance(refs, list) or (decision_version != 3 and not refs) or any(type(r) is not str or not r for r in refs):
            raise ValueError("evidence_ids must contain experiment IDs from supplied history")
        proposal.evidence_ids = refs
        proposal.config = _build_config(data["config"], dataset, seed)
    except (ValueError, TypeError, KeyError) as exc:
        proposal.parse_error = f"Invalid JSON decision: {exc}"
    return proposal


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    return match.group(1).strip() if match else text


def _build_config(data, dataset, seed):
    if not isinstance(data, dict):
        raise ValueError("config must be an object")
    if set(data) != {"model_id", "hyperparameters", "preprocessing", "class_weight"}:
        raise ValueError("config must contain only model_id, hyperparameters, preprocessing, class_weight")
    if type(data["model_id"]) is not str or not data["model_id"]:
        raise ValueError("Missing/invalid model_id")
    if not isinstance(data["hyperparameters"], dict):
        raise ValueError("hyperparameters must be an object")
    pp = data["preprocessing"]
    if not isinstance(pp, dict) or set(pp) != {"numeric_imputation", "numeric_scaling"}:
        raise ValueError("Invalid preprocessing object")
    cw = data["class_weight"]
    if cw is not None and cw != "balanced":
        raise ValueError("class_weight must be null or balanced")
    return ExperimentConfig(model_id=data["model_id"], hyperparameters=data["hyperparameters"],
                            preprocessing=PreprocessingConfig(**pp), class_weight=cw,
                            dataset=dataset, seed=seed)


def constrain_evidence_schema(template, memory):
    """Expose only facts the current memory actually provides to the model."""
    schema = deepcopy(template)
    diagnostics = memory['diagnostics']
    ids = [row['experiment_id'] for row in diagnostics]
    schema['properties']['evidence_ids']['items'] = {'type': 'string', 'enum': ids}
    schema['properties']['evidence_ids']['minItems'] = 1
    schema['properties']['evidence_ids']['maxItems'] = 6
    schema['properties']['evidence']['items'] = {'anyOf': [
        _object({'experiment_id': {'type': 'string', 'enum': [row['experiment_id']]},
                 'metric': {'type': 'string', 'enum': sorted(row['metrics'])},
                 'value': {'type': 'number'}})
        for row in diagnostics if row['metrics']]}
    review = memory['latest_review']
    reflection = schema['properties']['reflection']['properties']
    reflection['last_experiment_id'] = {'type': 'string', 'enum': [review['last_experiment_id']]}
    reflection['result_vs_incumbent'] = {'type': 'string', 'enum': [review['result_vs_incumbent']]}
    return schema
