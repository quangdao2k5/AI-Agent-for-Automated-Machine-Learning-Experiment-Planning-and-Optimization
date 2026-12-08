"""Deterministic, bounded development-only memory and checkable metric evidence."""
from __future__ import annotations

import json
import math

from src.storage import get_best_so_far

MEMORY_MAX_CHARS = 24000
SCORE_TOLERANCE = 0.000051  # Accept values rounded to four decimal places.


def metric_catalog(result):
    """Only facts actually measured; confusion matrices use labels [0, 1]."""
    facts = {}
    for key in ('mean_cv_macro_f1', 'mean_train_macro_f1', 'std_cv_macro_f1',
                'mean_cv_balanced_accuracy', 'elapsed_seconds'):
        value = getattr(result, key)
        if value is not None and math.isfinite(value):
            facts[key] = value
    if result.mean_train_macro_f1 is not None and result.mean_cv_macro_f1 is not None:
        facts['train_cv_gap'] = result.mean_train_macro_f1 - result.mean_cv_macro_f1
    for group in ('cv_scores', 'train_scores'):
        for metric, scores in (getattr(result, group) or {}).items():
            for i, value in enumerate(scores, 1):
                facts[f'{group}.{metric}.fold_{i}'] = value
    for i, cm in enumerate(result.confusion_matrices or [], 1):
        for name, value in zip(('tn', 'fp', 'fn', 'tp'), (cm[0][0], cm[0][1], cm[1][0], cm[1][1])):
            facts[f'confusion.fold_{i}.{name}'] = value
    return facts


def review_latest(history):
    if not history:
        return None
    last = history[-1]
    previous_best = get_best_so_far(history[:-1])
    verdict = ('failed' if last.status != 'success' else
               'improved' if previous_best is None or last.mean_cv_macro_f1 > previous_best.mean_cv_macro_f1
               else 'not_improved')
    return {'last_experiment_id': last.experiment_id, 'result_vs_incumbent': verdict,
            'previous_best_id': previous_best.experiment_id if previous_best else None,
            'cv_delta_from_previous_best': (last.mean_cv_macro_f1 - previous_best.mean_cv_macro_f1
                if last.mean_cv_macro_f1 is not None and previous_best else None)}


def compact_config(config):
    if config is None:
        return None
    return {k: v for k, v in config.to_dict().items() if k not in ('dataset', 'seed', 'experiment_id')}


def build_memory(history, entries, budget_remaining, registry, *, max_chars=MEMORY_MAX_CHARS):
    best = get_best_so_far(history)
    recent = history[-3:]
    selected = list({r.experiment_id: r for r in ([best] if best else []) + recent}.values())
    memory = {'scope': 'development_only', 'completed_slots': len(history),
              'budget_remaining': budget_remaining, 'best_experiment_id': best.experiment_id if best else None,
              'latest_review': review_latest(history),
              'confusion_matrix_convention': 'rows=true [0,1], columns=predicted [0,1]; fn=true 1 predicted 0',
              'diagnostics': [{'experiment_id': r.experiment_id, 'status': r.status,
                               'config': compact_config(r.config), 'metrics': metric_catalog(r),
                               'error': (r.error_message or '')[:500]} for r in selected],
              'tried_configs': [{'experiment_id': r.experiment_id, 'config': compact_config(r.config)}
                                for r in history if r.config],
              'recent_hypotheses': [
                  {'experiment_id': e.get('experiment_id'),
                   **{k: e['decision'].get(k) for k in ('hypothesis', 'expected_outcome', 'conditional_plan')},
                   'outcome': e.get('outcome')}
                  for e in entries if e.get('status') == 'executed' and e.get('decision')][-3:],
              'recent_errors': [{'experiment_id': r.experiment_id, 'stage': r.failure_stage,
                                 'error': (r.error_message or '')[:500]} for r in history if r.status != 'success'][-3:],
              'proposal_rejections': [
                  {'status': e['status'], 'reason': (e.get('rejection_reason') or e.get('error') or '')[:800]}
                  for e in entries if e.get('status') in ('rejected', 'invalid_output')][-3:],
              'duplicate_proposals': sum('Duplicate configuration' in e.get('rejection_reason', '') for e in entries),
              'untried_models': sorted(set(registry.get_model_ids()) - {r.config.model_id for r in history if r.config}),
              'omitted_tried_configs': 0, 'omitted_hypotheses': 0}
    encode = lambda: json.dumps(memory, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    # Keep best/latest diagnostics intact; discard oldest low-priority material
    # explicitly instead of slicing invalid JSON or silently dropping facts.
    while len(encode()) > max_chars and memory['tried_configs']:
        memory['tried_configs'].pop(0)
        memory['omitted_tried_configs'] += 1
    while len(encode()) > max_chars and memory['recent_hypotheses']:
        memory['recent_hypotheses'].pop(0)
        memory['omitted_hypotheses'] += 1
    if len(encode()) > max_chars:
        raise ValueError('Memory core exceeds input limit; refuse an oversized API request')
    return memory


def validate_evidence(decision, memory):
    """Validate structured facts, not unrestricted scientific prose."""
    refs = decision.get('evidence_ids')
    facts = {r['experiment_id']: r['metrics'] for r in memory['diagnostics']}
    if not isinstance(refs, list) or not refs or not set(refs) <= set(facts):
        raise ValueError('evidence_ids absent from supplied memory diagnostics')
    claims = decision.get('evidence')
    if not isinstance(claims, list) or not 1 <= len(claims) <= 6:
        raise ValueError('Provide 1 to 6 structured measured evidence claims')
    for claim in claims:
        if not isinstance(claim, dict) or set(claim) != {'experiment_id', 'metric', 'value'}:
            raise ValueError('Evidence requires experiment_id, metric, value')
        eid, metric, value = claim['experiment_id'], claim['metric'], claim['value']
        if type(eid) is not str or type(metric) is not str or eid not in refs or metric not in facts.get(eid, {}):
            raise ValueError(f'Evidence unavailable: experiment={eid!r}, metric={metric!r}; use exact catalogue keys from supplied diagnostics')
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError('Evidence value must be a finite number')
        expected = facts[eid][metric]
        tolerance = 0 if metric.startswith('confusion.') else SCORE_TOLERANCE
        if abs(value - expected) > tolerance:
            raise ValueError(f'Evidence mismatch: {eid} {metric}; expected {expected}, received {value}')
    if set(refs) != {c['experiment_id'] for c in claims}:
        raise ValueError('Every evidence_id must have a validated metric claim')
    reflection = decision.get('reflection')
    expected = memory['latest_review']
    if not isinstance(reflection, dict) or set(reflection) != {'last_experiment_id', 'result_vs_incumbent', 'plan_update'}:
        raise ValueError('Missing structured reflection on the last experiment')
    for key in ('last_experiment_id', 'result_vs_incumbent'):
        if reflection[key] != expected[key]:
            raise ValueError(f'Reflection mismatch: {key} must be {expected[key]}')
    if not isinstance(reflection['plan_update'], str) or not reflection['plan_update'].strip():
        raise ValueError('reflection.plan_update must explain how the next plan uses feedback')
    return {'claims_checked': len(claims), 'reflection_checked': True,
            'tolerance': SCORE_TOLERANCE, 'free_text_semantics_verified': False}
