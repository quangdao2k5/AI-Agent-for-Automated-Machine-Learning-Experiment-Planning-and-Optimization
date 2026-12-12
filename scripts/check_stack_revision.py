"""Post-hoc CPU replay. Keep the first shortlist a second time, changing no earlier trial."""
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
import numpy as np
from scipy.special import expit
from threadpoolctl import threadpool_limits

from scripts import study_feedback_stack as study
from scripts.grounded_suite import read,require,sha
from scripts.feedback_threshold_guard import lock

OUT=study.OUT
DETAILS=OUT/'revision_replay'


@threadpool_limits.wrap(limits=1)
def replay(job):
    case,result=job
    cid=case['id']
    folder=OUT/cid
    X,y,dev,test,train,labels,folds=study.data.partitions(case['dataset'],case['seed'])
    actions={a['id']:a for a in case['actions']}
    original=read(folder/'feedback/selection.json')
    trace=original['trace']
    first=trace[0]['plan']['choice']
    last=trace[1]['plan']['choice']
    prefix=original['trial_ids'][:16]
    pending=study.pool.pending_by_family(actions,prefix)
    ids=prefix+[pending[code][i] for i in (0,1) for code in first]
    require(len(ids)==len(set(ids))==24 and (ids==original['trial_ids'])==(first==last),'Invalid replay')
    keys=[k for k in ids if actions[k]['family'] in trace[0]['families']]
    oof={}
    for k in keys:
        path=folder/'oof'/(k+'.npy')
        oof[k]=np.load(path,allow_pickle=False) if path.exists() else study.pool.crossfit(actions[k],train,labels,folds)
    decision=study.agent.fit_combiner(keys,oof,labels)
    observed=read(folder/'test_predictions.json')
    scores=observed['refit']
    require(test.tolist()==observed['indices'],'Test split changed')
    for k in keys:
        if k not in scores:
            cfg=study.old.decode_config(actions[k]['config'],study.old.get_registry())
            scores[k]=study.old.studio.fit(cfg,X,y,dev,test,scores=True).tolist()
    raw=np.column_stack([scores[k] for k in keys])
    probabilities=expit(raw@decision['coef']+decision['intercept'])
    stats=study.pool.studio.metrics(y.iloc[test],probabilities,decision['cutoff'])
    actual=result['arms']['feedback']['test']
    require(first!=last or abs(actual-stats['macro_f1'])<1e-12,'Replay differs on unchanged decision')
    row=dict(case=cid,initial=first,updated=last,revised=first!=last,actual=actual,
             repeat=stats['macro_f1'],gain=actual-stats['macro_f1'])
    if first!=last:
        lock(DETAILS/(cid+'.json'),dict(**row,repeat_plan=ids,combiner=decision,
             repeat_test=stats,test_scores=probabilities.tolist()))
    return row


if __name__=='__main__':
    p=study.frozen()
    study.verify_hashes(OUT,read(OUT/'selection_lock.json')['files'])
    results=read(OUT/'results.json')
    require(sha(OUT/'results.json')==read(OUT/'audit.json')['results_sha'],'Results changed')
    DETAILS.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(replay,zip(p['cases'],results['rows'],strict=True)))
    updated=[r for r in rows if r['revised']]
    summary=dict(post_hoc=True,overall=mean(r['gain'] for r in rows),changed=mean(r['gain'] for r in updated),
        wins=sum(r['gain']>1e-12 for r in updated),losses=sum(r['gain']< -1e-12 for r in updated),revisions=len(updated))
    lock(DETAILS/'summary.json',dict(**summary,rows=rows))
    print(summary)
    for row in updated:
        print(row['case'],round(row['repeat'],6),round(row['actual'],6),round(row['gain'],6))
