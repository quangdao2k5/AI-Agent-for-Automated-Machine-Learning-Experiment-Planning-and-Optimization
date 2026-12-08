"""Keep observations deterministic and distinguish them from ML hypotheses."""
import json
from copy import deepcopy

from scripts.planning_v7 import decision as v7
from scripts.matched_v1.decision import validate_shape
from scripts.planning_v6.decision import key
from scripts.policy_json_adapter import canonical_hyperparameters
from src.llm.memory import compact_config
from src.registry import get_registry
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.validator import normalize_config, validate_config

GUIDE = {
    'logistic_regression.C / svc.C': 'Larger C means weaker regularization, not stronger.',
    'hist_gradient_boosting.l2_regularization': 'Larger value increases L2 regularization.',
    'tree depth / leaf size': 'Greater max_depth permits more complexity; larger min_samples_leaf constrains leaves. None is unlimited depth.',
    'n_estimators': 'More trees alone does not establish a remedy for a train-CV gap.',
    'diagnosis': 'A positive train-CV gap does not establish underfitting. Recall alone omits false-positive costs in macro-F1.',
}
SYSTEM = v7.SYSTEM + '''
decision_state contains Python-computed observations, not model hypotheses.
latest_result is the last executed trial; incumbent is the best so far. They are
different roles. observation must classify latest_result against the incumbent
BEFORE that trial, exactly as supplied. With no feedback, outcome=unknown and
previous_incumbent_id=null; never infer outcomes from configuration order.
Use paired_repeat_deltas and class precision/recall when available. A gain on one
split is not established progress across splits. Interpretations remain hypotheses.
Prefer testing a specific explanation by changing an effective setting; if several
settings change, do not attribute the result to just one. Avoid repeating the same
failed adjustment without new evidence. Follow parameter_semantics. Reflection
must discuss the latest result; discussing the incumbent is not a substitute.
On duplicate rejection, inspect matching_experiment_ids and effective_config,
then change an effective setting rather than an ignored field or an alias.
'''


def best(history):
    successful = [r for r in history if r.status == 'success' and r.mean_cv_macro_f1 is not None]
    return max(successful, key=lambda r: r.mean_cv_macro_f1) if successful else None


def metrics(result):
    if result is None:
        return None
    cm = result.confusion_matrices or []
    tn, fp, fn, tp = [sum(c[i][j] for c in cm) for i, j in ((0, 0), (0, 1), (1, 0), (1, 1))]
    ratio = lambda a, b: a / b if b else None
    scores = (result.cv_scores or {}).get('macro_f1', [])
    return {
        'experiment_id': result.experiment_id, 'status': result.status,
        'config': compact_config(result.config), 'cv_macro_f1': result.mean_cv_macro_f1,
        'train_cv_gap': (result.mean_train_macro_f1 - result.mean_cv_macro_f1
                         if result.mean_train_macro_f1 is not None and result.mean_cv_macro_f1 is not None else None),
        'repeat_means': [sum(scores[i:i+3])/3 for i in range(0, len(scores), 3)] if len(scores) == 9 else [],
        'pooled_repeated_confusion': {'tn': tn, 'fp': fp, 'fn': fn, 'tp': tp},
        'confusion_scope': 'sum of CV validation predictions; each row occurs once per repetition, not independent new samples',
        'class_precision': [ratio(tn, tn+fn), ratio(tp, tp+fp)],
        'class_recall': [ratio(tn, tn+fp), ratio(tp, tp+fn)],
    }


def observation(history, feedback):
    latest = history[-1]
    previous = best(history[:-1]) if feedback else None
    if not feedback:
        outcome = 'unknown'
    elif latest.status != 'success':
        outcome = 'failed'
    elif previous is None:
        outcome = 'initial'
    else:
        delta = latest.mean_cv_macro_f1 - previous.mean_cv_macro_f1
        outcome = 'improved' if delta > 1e-12 else 'worse' if delta < -1e-12 else 'tied'
    return {'latest_id': latest.experiment_id,
            'previous_incumbent_id': previous.experiment_id if previous else None,
            'outcome': outcome}


def decision_state(history):
    latest, previous = metrics(history[-1]), metrics(best(history[:-1]))
    deltas = ([a-b for a, b in zip(latest['repeat_means'], previous['repeat_means'])]
              if previous and len(latest['repeat_means']) == len(previous['repeat_means']) == 3 else [])
    return {'latest_result': latest, 'incumbent': metrics(best(history)),
            'previous_incumbent': previous, 'latest_vs_previous_incumbent': observation(history, True),
            'paired_repeat_deltas': deltas,
            'repeat_delta_note': 'descriptive paired differences on shared partitions; not independent samples or a significance test'}


def build_request(history, metadata, *, feedback, previous_plans=(), validation_errors=()):
    _, schema, ctx = v7.build_request(history, metadata, feedback=feedback,
                                     previous_plans=previous_plans, validation_errors=validation_errors)
    ctx['decision_state'] = v7.rounded(decision_state(history)) if feedback else None
    ctx['parameter_semantics'] = deepcopy(GUIDE)
    ids = [r.experiment_id for r in history]
    props = {
        'latest_id': {'type': 'string', 'enum': ids},
        'previous_incumbent_id': {'anyOf': [{'type': 'string', 'enum': ids}, {'type': 'null'}]},
        'outcome': {'type': 'string', 'enum': ['improved', 'tied', 'worse', 'failed', 'initial', 'unknown']},
    }
    schema['properties']['observation'] = {'type': 'object', 'properties': props,
                                         'required': list(props), 'additionalProperties': False}
    schema['required'] = list(schema['properties'])
    messages = [{'role': 'system', 'content': SYSTEM},
                {'role': 'user', 'content': json.dumps(ctx, ensure_ascii=False, separators=(',', ':'), allow_nan=False)}]
    return messages, schema, ctx


def validate_response(raw, schema, supplied, history, *, dataset, seed, experiment_id):
    decision = json.loads(raw)
    validate_shape(decision, schema)
    expected = observation(history, supplied['experiment_feedback'] is not None)
    if decision['observation'] != expected:
        raise ValueError('Observation contradicts supplied facts: expected ' + json.dumps(expected))
    c = decision['config']; reg = get_registry()
    cfg = ExperimentConfig(c['model_id'], canonical_hyperparameters(c['model_id'], c['hyperparameters'], reg),
                           PreprocessingConfig(**c['preprocessing']), c['class_weight'], dataset, seed, experiment_id)
    valid = validate_config(cfg, reg)
    if not valid.is_valid:
        raise ValueError('; '.join(valid.errors))
    cfg = normalize_config(cfg, reg)
    signature = key(cfg, supplied['dataset'])
    duplicates = [r.experiment_id for r in history if key(r.config, supplied['dataset']) == signature]
    if duplicates:
        raise ValueError(json.dumps({'error': 'equivalent_configuration', 'matching_experiment_ids': duplicates,
                                     'effective_config': json.loads(signature),
                                     'instruction': 'Change an effective setting; alias/ignored preprocessing changes do not create a new experiment.'}))
    records = {r['experiment_id']: r for r in supplied['experiment_feedback'] or []}
    tried = {r['experiment_id']: r for r in supplied['tried']}
    return cfg, decision, {'basis': [{'tried': tried[i], 'measurement': records.get(i)} for i in decision['basis_ids']],
                           'verified_observation': expected, 'latest_experiment_id': history[-1].experiment_id,
                           'free_text_verified': False,
                           'scope': 'observation fields, configuration and ID binding checked; free prose and causal hypotheses not verified'}
