"""Choose eight concrete configurations with optional access to measured CV."""
import json
from collections import Counter
from statistics import mean

from scripts.grounded_suite import require


def candidates(actions, measured):
    return [aid for aid in actions if aid not in measured]


def describe(actions):
    anchors = {}
    menu = {}
    for aid, a in actions.items():
        family = a['family']
        cfg = a['config']
        params = dict(cfg['hyperparameters'], class_weight=cfg['class_weight'])
        if family not in anchors:
            anchors[family] = params
            menu[aid] = params
        else:
            menu[aid] = {k:v for k,v in params.items() if v != anchors[family][k]}
    return menu


def observation(point):
    def recall(r, pos, error):
        return r[pos]/max(1, r[pos]+r[error])
    rows = point['repeats']
    return dict(macro_f1=round(point['values']['macro_f1'],6), cutoff=point['cutoff'],
                recall_positive=round(mean(recall(r,'TP','FN') for r in rows),4),
                recall_negative=round(mean(recall(r,'TN','FP') for r in rows),4),
                repeat_macro_f1=[round(r['macro_f1'],5) for r in rows])


def forecast_status(previous, measured):
    if previous is None:
        return 'none'
    actual = measured[previous['probe']]['values']['macro_f1']
    return 'met' if actual >= previous['expected_min_score'] else 'missed'


def request(actions, measured, profile, previous, visible):
    allowed = candidates(actions, measured)
    expected_status = forecast_status(previous, measured) if visible else ('hidden' if previous else 'none')
    context = dict(objective='maximize macro-F1', data=profile, tried=list(measured),
                   configurations=describe(actions), available=allowed, previous=previous,
                   observations=({aid:observation(p) for aid,p in measured.items()} if visible else None),
                   previous_forecast=expected_status)
    fields = dict(batch=dict(type='array', minItems=8, maxItems=8, items=dict(type='string',enum=allowed)),
                  basis=dict(type='string',enum=list(measured)), probe=dict(type='string',enum=allowed),
                  expected_min_score=dict(type='number'), previous_result=dict(type='string',enum=['none','hidden','met','missed']),
                  reason=dict(type='string'))
    schema = dict(type='object', properties=fields,required=list(fields),additionalProperties=False)
    instructions = ('Plan the next 8 experiments. Return 8 different available IDs spanning at least 3 families. '
        'Each ID is directly executable, in any order: no need to try the earlier variants in a family. '
        'initial_lr is logistic regression. First 8 configurations show base hyperparameters, others list changes from the family base. '
        'Use your knowledge of ML, dataset shape and parameters. Where available, use class errors, repeat variability, '
        'past improvements and rival families. Allocate at least two of your choices to exploring plausible alternatives; '
        'the other slots may refine promising models. You can jump directly to a different type of regularization or class balancing. '
        'If the previous forecast missed, explain how you adapt the batch. '
        'When observations are hidden, use only known dataset/parameter facts and your preceding plan. '
        'Cite one tried ID in basis. Choose one of the eight as probe; predict its minimum CV macro-F1 from 0 to 1. '
        'Copy previous_forecast to previous_result. Give a short reason for the changes and exploration, max two sentences.')
    messages = [dict(role='system',content=instructions),
                dict(role='user',content=json.dumps(context,ensure_ascii=False,separators=(',',':')))]
    return messages,schema,expected_status


def validate(raw, actions, allowed, measured, status):
    plan = json.loads(raw)
    if not isinstance(plan, dict) or set(plan)!={'batch','basis','probe','expected_min_score','previous_result','reason'}:
        raise ValueError('Unexpected decision fields')
    batch = plan['batch']
    require(isinstance(batch,list) and len(batch)==8 and all(isinstance(a,str) and a in allowed for a in batch)
            and len(set(batch))==8, 'Invalid or repeated actions')
    require(len({actions[a]['family'] for a in batch})>=3,'Insufficient family coverage')
    require(plan['basis'] in measured and plan['probe'] in batch and plan['previous_result']==status,
            'Evidence, probe or last forecast does not match the observation')
    require(type(plan['expected_min_score']) in (int,float) and 0<=plan['expected_min_score']<=1
            and isinstance(plan['reason'],str) and plan['reason'].strip(), 'Invalid forecast')
    return batch,plan


def rule_batch(actions, measured):
    """Six slots round-robin over the best three families; two for less-tested rivals."""
    remaining = candidates(actions, measured)
    families = list(dict.fromkeys(actions[a]['family'] for a in remaining))
    best = {f:max(p['values']['macro_f1'] for a,p in measured.items() if actions[a]['family']==f) for f in families}
    counts = Counter(actions[a]['family'] for a in measured)
    ranked = sorted(families,key=lambda f:-best[f])
    changes = describe(actions)
    def select(family):
        pool = [aid for aid in remaining if actions[aid]['family']==family]
        if not pool:
            return
        tried = [set(changes[a]) for a in (*measured,*batch) if actions[a]['family']==family and a not in list(actions)[:8]]
        def novelty(aid):
            return min((len(set(changes[aid]) ^ keys) for keys in tried), default=len(changes[aid]))
        aid = max(pool,key=novelty)
        remaining.remove(aid)
        batch.append(aid)
    batch = []
    for family in (ranked[:3]*2):
        select(family)
    rivals = sorted(ranked[3:], key=lambda f:(counts[f],-best[f]))
    for family in rivals:
        if len(batch)>=8:
            break
        select(family)
    while len(batch)<8:
        for family in ranked:
            select(family)
            if len(batch)==8:
                break
    return batch
