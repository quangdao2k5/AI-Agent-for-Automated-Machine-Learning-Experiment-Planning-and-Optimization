"""Prevent predictable metadata/feature-count errors before requesting an output.

This is an offline candidate, not a claim of improved ML performance. It retains
the v1 validator and all distinct executable feature-count choices.
"""
import json
import math
from scripts.matched_v1.decision import build_request as original_request


def feature_count(choice, n_features):
    if choice == 'sqrt':
        return max(1, int(math.sqrt(n_features)))
    if choice == 'log2':
        return max(1, int(math.log2(n_features)))
    return max(1, int(choice*n_features))


def canonical_feature_schema(schema, n_features):
    seen = set()
    kept = []
    for branch in schema['anyOf']:
        choices = []
        for value in branch['enum']:
            count = feature_count(value, n_features)
            if count not in seen:
                seen.add(count)
                choices.append(value)
        if choices:
            kept.append({**branch, 'enum': choices})
    return {'anyOf': kept}


def build_request(history, metadata, *, feedback, previous_plans=(), validation_errors=()):
    messages, schema, supplied = original_request(history, metadata, feedback=feedback,
                      previous_plans=previous_plans, validation_errors=validation_errors)
    if history:
        latest_id = history[-1].experiment_id
        supplied['latest_experiment_id'] = latest_id
        # An identifier is known from the tried configs in both arms; no metric leaks.
        schema['properties']['reflection']['anyOf'][0]['properties']['experiment_id'] = {
            'type':'string', 'enum':[latest_id]}
    for branch in schema['properties']['config']['anyOf']:
        model = branch['properties']['model_id']['enum'][0]
        if model in ('random_forest','extra_trees'):
            hp = branch['properties']['hyperparameters']['properties']
            hp['max_features'] = canonical_feature_schema(hp['max_features'],metadata['n_features'])
    messages[-1]['content'] = json.dumps(supplied,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    return messages,schema,supplied
