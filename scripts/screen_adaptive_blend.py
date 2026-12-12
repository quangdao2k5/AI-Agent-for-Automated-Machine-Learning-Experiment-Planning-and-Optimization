"""Use only already opened tasks to choose a stable combination rule."""
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
import numpy as np
from scripts import study_paired_choice as second
from scripts import study_feedback_portfolio as first
from scripts.grounded_suite import read
from src.storage import write_json_atomic

pool=first.policy
OUT=first.ROOT/'artifacts/feedback_portfolio_development'


def replay(job):
    run,case=job
    study=(first,second)[run]
    folder=study.OUT/case['id']
    X,y,dev,test,_,labels,folds=study.data.partitions(case['dataset'],case['seed'])
    actions={a['id']:a for a in case['actions']}
    r=read(folder/'feedback/selection.json')
    keys=r['trial_ids']
    oof={k:np.load(folder/'oof'/(k+'.npy'),allow_pickle=False) for k in keys}
    points={k:pool.choose(labels,p) for k,p in oof.items()}
    rank=pool.top_families(actions,points)
    refit=read(folder/'test_predictions.json')['refit' if run else 'scores']
    for k in keys:
        if k not in refit:
            cfg=second.old.decode_config(actions[k]['config'],second.old.get_registry())
            refit[k]=second.old.studio.fit(cfg,X,y,dev,test,scores=True)
    def cv(k):
        return points[k]['values']['macro_f1']
    scores={}
    def measure(keys,temp,boost):
        weights=np.array([np.exp((cv(k)-cv(keys[0]))/temp) for k in keys])
        weights[0]*=boost
        tag=f'{which}_{temp}_{boost}'
        tr=np.average([oof[k] for k in keys],axis=0,weights=weights)
        te=np.average([refit[k] for k in keys],axis=0,weights=weights)
        cutoff=pool.choose(labels,tr)['cutoff']
        scores[tag+'_grid']=pool.studio.metrics(y.iloc[test],te,cutoff)['macro_f1']
        threshold=np.average([points[k]['cutoff'] for k in keys],weights=weights)
        scores[tag+'_margin']=pool.studio.metrics(y.iloc[test],te,threshold)['macro_f1']
    scores['single']=pool.studio.metrics(y.iloc[test],np.array(refit[rank[0]]),points[rank[0]]['cutoff'])['macro_f1']
    for which,ks in [('family',rank),('variants',sorted(keys,key=cv,reverse=True))]:
        for temp in (.01,.025,.05):
            for boost in (1,3):
                measure(ks,temp,boost)
    return case['id'],scores


if __name__=='__main__':
    studies=[first,second]
    jobs=[(idx,c) for idx,s in enumerate(studies) for c in s.frozen()['cases']]
    with ProcessPoolExecutor(max_workers=5) as executor:
        results=dict(executor.map(replay,jobs))
    summary={}
    for k in next(iter(results.values())):
        summary[k]=[mean(results[c['id']][k]-results[c['id']]['single'] for idx,c in jobs if idx==n) for n in (0,1)]
    write_json_atomic(OUT/'adaptive.json',dict(summary=summary,cases=results))
    for k,v in sorted(summary.items(),key=lambda t:mean(t[1]),reverse=True)[:10]:
        print(k,v)
