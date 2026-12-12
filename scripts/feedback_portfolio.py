"""Repeated out-of-fold predictions for single and pooled Studio decisions."""
from itertools import combinations
import json

import numpy as np

from scripts import feedback_direct_batch as direct
from scripts import studio_engine as studio
from scripts.grounded_suite import require
from scripts.studio_comparison_protocol import OBJECTIVE


def crossfit(action, train, labels, folds):
    config = studio.decode_config(action['config'], studio.get_registry())
    predictions = np.full((len(folds), len(labels)), np.nan)
    for output, repeat in zip(predictions, folds, strict=True):
        for tr, va in repeat:
            output[va] = studio.fit(config, train, labels, tr, va, scores=True)
    require(np.isfinite(predictions).all(), 'Invalid cross-fitted predictions')
    return predictions


def curve(labels, predictions):
    points = []
    for threshold in map(float, studio.THRESHOLDS):
        rows = [studio.metrics(labels, p, threshold) for p in predictions]
        points.append(dict(cutoff=threshold, values={k:sum(r[k] for r in rows)/len(rows) for k in studio.METRICS},
                           repeats=rows))
    return points


def average(models, predictions):
    return np.mean([predictions[key] for key in models], axis=0)


def choose(labels, predictions):
    return studio.choose_point(curve(labels, predictions), OBJECTIVE)


def group_leaders(actions, points):
    leaders = {}
    for key, point in points.items():
        family = actions[key]['family']
        if family not in leaders or point['values']['macro_f1'] > points[leaders[family]]['values']['macro_f1']:
            leaders[family] = key
    return leaders


def top_families(actions, points):
    by_family = group_leaders(actions, points)
    return sorted(by_family.values(), key=lambda k: points[k]['values']['macro_f1'], reverse=True)


def pooled_point(keys, predictions, labels):
    point = choose(labels, average(keys, predictions))
    return dict(members=keys, **point)


def forward_selection(keys, predictions, labels):
    """Greedy equal-weight addition with replacement, stopping at the first plateau."""
    current = pooled_point(keys[:1], predictions, labels)
    while len(current['members']) < 8:
        options = [pooled_point(current['members'] + [key], predictions, labels) for key in keys]
        best = max(options, key=lambda p: p['values']['macro_f1'])
        if best['values']['macro_f1'] <= current['values']['macro_f1'] + 1e-12:
            break
        current = best
    return current


def family_codes(actions):
    families = list(dict.fromkeys(a['family'] for a in actions.values()))
    require(len(families)==8, 'This policy needs eight families')
    return dict(zip('ABCDEFGH',families,strict=True))


def pending_by_family(actions, tried):
    return {code:[k for k,a in actions.items() if a['family']==family and k not in tried][:2]
            for code,family in family_codes(actions).items()}


def request(actions, points, profile, previous, visible):
    final = len(points)==24
    families = family_codes(actions)
    pending = pending_by_family(actions,points)
    eligible = list(families) if final else [code for code in families if len(pending[code])==2]
    options = [''.join(x) for x in combinations(eligible,5 if final else 4)]
    notes = None
    if visible:
        notes = {k:direct.observation(p) for k,p in points.items()}
    payload = dict(data=profile,codes=families,configurations=direct.describe(actions),tried=list(points),
                   next_variants=None if final else pending,previous_plan=previous,
                   measurements=notes,stage='combine' if final else 'search')
    task = ('Choose five different families for an equally weighted blend. Python will take the best CV model '
            'per chosen family and optimize the classification threshold on the averaged out-of-fold scores. '
            'A single chosen member can replace the blend if it beats it by more than 0.03 CV macro-F1. '
            'Prioritize reliable high macro-F1 across repeats, then complementary errors. '
            'Prefer the five best families unless there is specific evidence for a substitution.' if final else
            'Choose four different families to try two more variants per family. Consider strong candidates, '
            'potential improvement from new parameters and alternatives. Reconsider your previous plan if its '
            'variants failed to improve. Preserve broad coverage for the eventual five-family blend.')
    instructions = ('Maximize held-out macro-F1 of a binary classifier. '+task+
                    ' initial_lr is logistic regression. First eight have full parameters, subsequent items show changes. '
                    'If measurements are hidden, use dataset shape, ML priors and available settings. Never invent scores. '
                    'Give a concise reason in Vietnamese referencing a tried ID in basis, explaining the trade-off. '
                    'Return the exact permitted code in choice.')
    fields = dict(choice=dict(type='string',enum=options),basis=dict(type='string',enum=list(points)),
                  reason=dict(type='string'))
    schema = dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
    return [dict(role='system',content=instructions),
            dict(role='user',content=json.dumps(payload,separators=(',',':'),ensure_ascii=False))],schema


def validate(raw, schema):
    plan = json.loads(raw)
    fields = schema['properties']
    require(isinstance(plan,dict) and plan.keys()==fields.keys(),'Unexpected plan')
    for key,spec in fields.items():
        value = plan[key]
        require(isinstance(value,str) and value.strip() and ('enum' not in spec or value in spec['enum']),
                'Invalid decision or evidence ID')
    return plan['choice'],plan


def select(keys, predictions, labels, points):
    candidate = pooled_point(keys,predictions,labels)
    leader = max(keys,key=lambda k:points[k]['values']['macro_f1'])
    if points[leader]['values']['macro_f1'] > candidate['values']['macro_f1'] + .03:
        return dict(members=[leader], **points[leader], rejected_blend=candidate)
    return candidate
