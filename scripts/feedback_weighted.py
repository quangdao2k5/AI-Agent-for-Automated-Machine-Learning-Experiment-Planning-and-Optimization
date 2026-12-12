"""Reliability-weighted ensemble with a nominated anchor, evaluated at its weighted cutoff."""
import json
import numpy as np

from scripts import feedback_pair_choice as batch
from scripts import feedback_portfolio as pool
from scripts.grounded_suite import require

TEMPERATURE=.025
VOTES=2.


def blend(actions,points,anchor):
    """Add two votes to the nominee. At the CV leader this triples its initial weight."""
    leaders=pool.group_leaders(actions,points)
    codes=pool.family_codes(actions)
    keys=[leaders[v] for v in codes.values()]
    scores=np.array([points[k]['values']['macro_f1'] for k in keys])
    weights=np.exp((scores-scores.max())/TEMPERATURE)
    if anchor is not None:
        weights[list(codes).index(anchor)]+=VOTES
    weights/=weights.sum()
    cutoff=float(np.dot(weights,[points[k]['cutoff'] for k in keys]))
    return dict(members=keys,weights=weights.tolist(),cutoff=cutoff,anchor=anchor)


def predict(selection,predictions):
    return np.average([predictions[k] for k in selection['members']],axis=0,weights=selection['weights'])


def final_request(actions,points,profile,previous,visible):
    codes=pool.family_codes(actions)
    leaders=pool.group_leaders(actions,points)
    evidence=None
    if visible:
        evidence=dict(measurements={k:pool.direct.observation(p) for k,p in points.items()},
                      leaders={c:leaders[v] for c,v in codes.items()},
                      ranking=sorted(codes,key=lambda c:points[leaders[codes[c]]]['values']['macro_f1'],reverse=True))
    context=dict(profile=profile,families=codes,configs=pool.direct.describe(actions),tried=list(points),
                 last_plan=previous,evidence=evidence)
    fields=dict(choice=dict(type='string',enum=list(codes)),basis=dict(type='string',enum=list(points)),
                reason=dict(type='string'))
    task=('Select the anchor family of a binary classifier to maximize test macro-F1. '
          'Python selects the strongest variant per family using repeated out-of-fold macro-F1. '
          'Each has vote weight exp((CV-best_CV)/0.025), plus two votes for your anchor. '
          'Scores and decision thresholds are averaged using those weights. '
          'When measurements are available choose the leader on repeated CV. Use class recall and stability '
          'to break exact ties. When measurements are hidden, select the most robust anchor based on dataset '
          'shape, prevalence, settings and ML knowledge. Never invent results. initial_lr is logistic regression. '
          'Cite one tried ID and briefly explain your decision in Vietnamese.')
    return [dict(role='system',content=task),
            dict(role='user',content=json.dumps(context,ensure_ascii=False,separators=(',',':')))],dict(
        type='object',properties=fields,required=list(fields),additionalProperties=False)


def plan(actions,profile,measure,visible,decide):
    points={k:measure(k) for k in list(actions)[:8]}
    codes=pool.family_codes(actions)
    trace=[]
    previous=None
    for count in (8,16,24):
        build=final_request if count==24 else batch.request
        messages,schema=build(actions,points,profile,previous,visible)
        current=decide(count,messages,schema)
        choice=current['choice']
        step=dict(after=count,plan=current,families=[codes[c] for c in choice])
        trace.append(step)
        if count==24:
            leader=max(points,key=lambda k:points[k]['values']['macro_f1'])
            auto=next(c for c,f in codes.items() if f==actions[leader]['family'])
            return dict(trial_ids=list(points),trace=trace,selected=blend(actions,points,choice),
                        automatic=blend(actions,points,auto),unanchored=blend(actions,points,None),
                        single=dict(members=[leader],weights=[1.],cutoff=points[leader]['cutoff']))
        pending=pool.pending_by_family(actions,points)
        batch_ids=[pending[c][i] for i in (0,1) for c in choice]
        require(len(set(batch_ids))==8 and not set(batch_ids).intersection(points),'Invalid batch')
        step.update(batch=batch_ids,prior_best=max(p['values']['macro_f1'] for p in points.values()))
        points.update({k:measure(k) for k in batch_ids})
        step.update(batch_best=max(points[k]['values']['macro_f1'] for k in batch_ids))
        previous=current
