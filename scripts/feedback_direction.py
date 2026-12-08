"""Describe whether previous results support refining or comparing families."""
from collections import Counter
import json
from statistics import mean

from scripts.planning_v9 import decision as v9

EPSILON = 1e-12
SYSTEM = v9.SYSTEM + """
Use search_direction when present. Compare the incumbent and the most competitive
other measured family before choosing. A trial count is not evidence of failure.
If two or more attempts in the incumbent's family since its best result have
not raised the best score, consider a different direction. An alternative
winning a repeat is a reason to compare, not proof of superiority. You may stay
with the incumbent if the proposed change tests a distinct supported hypothesis.
If search_direction is null, judge using configuration coverage and dataset
metadata, and say that you have no scores. Keep the response concise.
"""


def repeat_means(result):
    scores = (result.cv_scores or {}).get('macro_f1', [])
    if len(scores) != 9:
        raise ValueError('Expected nine ordered macro-F1 folds')
    return [mean(scores[i:i+3]) for i in (0,3,6)]


def delta_by_repeat(result, reference):
    return [a-b for a,b in zip(repeat_means(result),repeat_means(reference))]


def direction(history):
    successful = [result for result in history if result.status=='success']
    if not successful:
        raise ValueError('Expected a successful initialization')
    incumbent = max(successful, key=lambda result:result.mean_cv_macro_f1)
    incumbent_family = incumbent.config.model_id
    tried = Counter(result.config.model_id for result in history)
    best_by_family = {}
    for result in successful:
        family = result.config.model_id
        if family not in best_by_family or result.mean_cv_macro_f1>best_by_family[family].mean_cv_macro_f1:
            best_by_family[family] = result
    alternative = max((r for family,r in best_by_family.items() if family!=incumbent_family),
                      key=lambda result:result.mean_cv_macro_f1, default=None)
    later = [r.experiment_id for r in history[history.index(incumbent)+1:]
             if r.config.model_id==incumbent_family]
    deltas = delta_by_repeat(alternative,incumbent) if alternative else []
    return {'incumbent_id':incumbent.experiment_id,'incumbent_family':incumbent_family,
            'family_trial_counts':dict(tried),'incumbent_family_trials_without_new_best':later,
            'closest_other_family':None if alternative is None else {
                'id':alternative.experiment_id,'family':alternative.config.model_id,
                'cv_delta':round(alternative.mean_cv_macro_f1-incumbent.mean_cv_macro_f1,6),
                'repeat_deltas':[round(v,6) for v in deltas]},
            'consider_switch':len(later)>=2 and any(v>EPSILON for v in deltas)}


def build_request(history,metadata,*,feedback,previous_plans=(),validation_errors=()):
    _,schema,context=v9.build_request(history,metadata,feedback=feedback,previous_plans=previous_plans,
                                     validation_errors=validation_errors)
    context['search_direction']=direction(history) if feedback else None
    messages=[{'role':'system','content':SYSTEM},
              {'role':'user','content':json.dumps(context,separators=(',',':'),ensure_ascii=False,allow_nan=False)}]
    return messages,schema,context


pool = v9.pool
validate_response = v9.validate_response
