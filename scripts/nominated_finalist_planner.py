"""Four-trial decisions and a prospective finalist nomination."""
import json
from dataclasses import replace

from scripts import feedback_direct_batch as previous
from scripts import feedback_allocation_study as source
from scripts.action_changes_v2 import effective_key
from scripts.grounded_suite import require
from src.registry import get_registry
from src.validator import normalize_config,validate_config
from src.llm.integrity import decode_config

# Two targeted contrasts per family, offered to both arms. Keep base preprocessing.
CONTRASTS = {
    'logistic_regression': [dict(C=.001),dict(C=1.,weight='balanced')],
    'decision_tree': [dict(max_depth=5,min_samples_leaf=5),dict(max_depth=5,min_samples_leaf=5,weight='balanced')],
    'random_forest': [dict(max_depth=5,min_samples_leaf=2),dict(max_depth=5,min_samples_leaf=2,weight='balanced')],
    'extra_trees': [dict(max_depth=5,min_samples_leaf=2),dict(max_depth=5,min_samples_leaf=2,weight='balanced')],
    'hist_gradient_boosting': [dict(max_leaf_nodes=7,learning_rate=.05),dict(max_leaf_nodes=7,learning_rate=.05,weight='balanced')],
    'svc': [dict(C=10.,gamma=.1),dict(C=10.,gamma=.001)],
    'knn': [dict(n_neighbors=3,weights='distance'),dict(n_neighbors=31,weights='distance')],
    'gaussian_nb': [dict(var_smoothing=.000001/2),dict(var_smoothing=.000001/5)],
}
CUTOFFS = (.20,.30,.40,.50,.60,.70,.80)


def catalogue(name,seed,meta):
    reg=get_registry()
    items=source.catalogue(name,seed,meta)
    anchors={a['family']:decode_config(a['config'],reg) for a in items[:8]}
    seen={effective_key(decode_config(a['config'],reg),meta) for a in items}
    for family,contrasts in CONTRASTS.items():
        origin=anchors[family]
        for index,contrast in enumerate(contrasts,1):
            params=dict(contrast)
            weight=params.pop('weight',None)
            aid=f'{family}_contrast{index}'
            cfg=normalize_config(replace(origin,experiment_id=aid,class_weight=weight,
                                 hyperparameters={**origin.hyperparameters,**params}),reg)
            require(validate_config(cfg,reg).is_valid,'Invalid contrast')
            key=effective_key(cfg,meta)
            if key not in seen:
                seen.add(key)
                items.append(dict(id=aid,family=family,config=cfg.to_dict()))
    return items


def request(actions,measured,profile,last,visible):
    avail=previous.candidates(actions,measured)
    status='none' if not last else 'hidden'
    if visible and last:
        status=previous.forecast_status(last,measured)
    context=dict(goal='maximize macro-F1',inputs=profile,parameters=previous.describe(actions),
                 tried=list(measured),available=avail,prior_plan=last,prior_forecast=status,
                 cv={a:previous.observation(p) for a,p in measured.items()} if visible else None)
    if last and visible:
        anchor=last['basis']
        challenger=last['probe']
        context['previous_trial_gain']=round(measured[challenger]['values']['macro_f1']-
                                              measured[anchor]['values']['macro_f1'],6)
    else:
        context['previous_trial_gain']=None
    def opts(values):
        return dict(type='string',enum=list(values))
    fields=dict(batch=dict(type='array',minItems=4,maxItems=4,items=opts(avail)),probe=opts(avail),
                cutoff=dict(type='number',enum=list(CUTOFFS)),basis=opts(measured),
                expected_min_score=dict(type='number'),previous_result=opts(['none','hidden','met','missed']),
                reason=dict(type='string'))
    schema=dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
    prompt=('Plan the next 4 of 24 binary ML experiments. All four must be distinct available IDs. '
        'Try credible alternatives early. As trials run out, spend more slots on variants likely to beat your best option. '
        'Initial eight describe full base settings, others list actual differences from the family base. '
        'Use data shape, parameter roles and prior plan. If CV is visible, compare repeated results and positive/negative recalls: '
        'which family works, does a specific change help, what hypothesis failed? Compare meaningful parameter changes and rival families. '
        'Choose one of your four as probe, your strongest new challenger; on the last turn this gets a protected finalist slot even if CV ranks it lower. '
        'Cite a tried basis ID and predict the minimum CV macro-F1 and a plausible classification cutoff for your nominee before training. '
        'Shared selector will consider the CV leader and the final nominee at its own CV cutoff and your suggested cutoff; '
        'it compares these only on a separate selection set. Both arms retain this same strong default. '
        'When measurements are hidden, use domain knowledge of tabular classifiers and the input profile. '
        'Copy prior_forecast to previous_result. In up to two sentences explain the evidence or prior and why your nominee should improve.')
    return [dict(role='system',content=prompt),dict(role='user',content=json.dumps(context,separators=(',',':')))],schema,status


def validate(raw,allowed,measured,status):
    plan=json.loads(raw)
    require(isinstance(plan,dict) and set(plan)=={'batch','probe','cutoff','basis','expected_min_score','previous_result','reason'},'Bad response fields')
    batch=plan['batch']
    require(isinstance(batch,list) and len(batch)==4 and all(isinstance(a,str) and a in allowed for a in batch)
            and len(set(batch))==4 and plan['probe'] in batch,'Invalid trial IDs')
    require(plan['basis'] in measured and plan['previous_result']==status and type(plan['cutoff']) in (float,int)
            and plan['cutoff'] in CUTOFFS and type(plan['expected_min_score']) in (float,int)
            and 0<=plan['expected_min_score']<=1 and isinstance(plan['reason'],str) and plan['reason'].strip(),
            'Invalid evidence, forecast or nomination')
    return batch,plan
