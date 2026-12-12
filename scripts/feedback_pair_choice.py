"""Agent chooses which families to test, then a single family or an equal-weight pair."""
from itertools import combinations
import json

from scripts import feedback_portfolio as pool


def menu(actions, points, predictions, labels):
    families=pool.family_codes(actions)
    leaders=pool.group_leaders(actions,points)
    return {code:pool.pooled_point([leaders[families[c]] for c in code],predictions,labels)
            for code in final_codes(families)}


def final_codes(families):
    return list(families)+[''.join(pair) for pair in combinations(families,2)]


def request(actions, points, profile, previous, visible, options=None):
    """No rank, scores, winners, cutoff or validation-dependent IDs in the hidden prompt."""
    codes=pool.family_codes(actions)
    final=len(points)==24
    pending=pool.pending_by_family(actions,points)
    legal=(final_codes(codes) if final else
           [''.join(t) for t in combinations([c for c,v in pending.items() if len(v)==2],4)])
    evidence=None
    if visible:
        evidence=dict(measurements={k:pool.direct.observation(p) for k,p in points.items()})
        if final:
            evidence['alternatives']={code:dict(members=p['members'],cv=round(p['values']['macro_f1'],6),
                repeats=[round(r['macro_f1'],5) for r in p['repeats']]) for code,p in options.items()}
            evidence['ranked']=sorted(legal,key=lambda c:options[c]['values']['macro_f1'],reverse=True)
        else:
            evidence['ranked']=sorted(points,key=lambda k:points[k]['values']['macro_f1'],reverse=True)
    payload=dict(profile=profile,families=codes,configs=pool.direct.describe(actions),tried=list(points),
                 pending=None if final else pending,last_plan=previous,evidence=evidence)
    purpose=('Choose one family or an equal-weight pair of families as final predictor. Each uses its own '
             'highest CV macro-F1 variant. Python tunes the cutoff using out-of-fold (OOF) predictions. '
             'Compare the actual OOF macro-F1 for each available alternative when given. Prefer the strongest '
             'single family unless a pair improves mean CV by at least 0.01 and appears stable across repeats. '
             'When results are hidden, choose a robust single or complementary pair using ML knowledge.' if final else
             'Select four different families to test the next two configurations each. If available use '
             'repeat scores, both class recalls and the result of your last plan. Focus on strong families, '
             'but consider which new variants could fix weaknesses. You can revise or retain your choices.')
    instruction=('Maximize binary test macro-F1. '+purpose+' You may only use the supplied data summary and history. '
                 'The first eight IDs give base hyperparameters, the others show changes. initial_lr is logistic regression. '
                 'When feedback is hidden, use sound ML priors for this profile and never invent scores. '
                 'Select a legal code, cite a tried ID as basis and briefly justify your decision in Vietnamese in one sentence.')
    props=dict(choice=dict(type='string',enum=legal),basis=dict(type='string',enum=list(points)),reason=dict(type='string'))
    return [dict(role='system',content=instruction),dict(role='user',content=json.dumps(payload,ensure_ascii=False,separators=(',',':')))],dict(
        type='object',properties=props,required=list(props),additionalProperties=False)


def plan(actions,profile,measure,predictions,labels,visible,decide):
    points={key:measure(key) for key in list(actions)[:8]}
    codes=pool.family_codes(actions)
    previous=None
    trace=[]
    for count in (8,16,24):
        choices=menu(actions,points,predictions,labels) if count==24 else None
        messages,schema=request(actions,points,profile,previous,visible,choices)
        selected=decide(count,messages,schema)
        code=selected['choice']
        step=dict(after=count,plan=selected,families=[codes[c] for c in code])
        trace.append(step)
        if choices is not None:
            step['members']=choices[code]['members']
            return dict(trial_ids=list(points),trace=trace,selected=choices[code],alternatives=choices)
        pending=pool.pending_by_family(actions,points)
        batch=[pending[c][i] for i in (0,1) for c in code]
        pool.require(len(set(batch))==8 and not set(batch).intersection(points),'Invalid batch')
        step.update(batch=batch,prior_best=max(p['values']['macro_f1'] for p in points.values()))
        points.update({k:measure(k) for k in batch})
        step.update(batch_best=max(points[k]['values']['macro_f1'] for k in batch))
        previous=selected
