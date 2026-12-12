"""Exploration on previously scored tasks only. Compare refit vs CV bagging and vote sizes."""
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from statistics import mean
import numpy as np

from scripts import study_feedback_portfolio as prior
from scripts.grounded_suite import read
from src.storage import write_json_atomic

P=prior.policy
OUT=prior.ROOT/'artifacts/feedback_portfolio_development'


def replay(case):
    name=case['id']
    X,y,dev,test,_,labels,folds=prior.data.partitions(case['dataset'],case['seed'])
    actions={a['id']:a for a in case['actions']}
    folder=prior.OUT/name
    ids=read(folder/'studio/selection.json')['trial_ids']
    oof={k:np.load(folder/'oof'/(k+'.npy'),allow_pickle=False) for k in ids}
    ranked=P.top_families(actions,{k:P.choose(labels,v) for k,v in oof.items()})
    options={k:P.pooled_point(list(k),oof,labels) for i in (1,2) for k in combinations(ranked,i)}
    def score(k):
        return options[k]['values']['macro_f1']
    best=max(options,key=score)
    rules={'single':(ranked[0],),'pair':tuple(ranked[:2]),'choice':best,
           'prefer_single':best if score(best)-score((ranked[0],))>.003 else (ranked[0],)}
    refit,bag={},{}
    for key in sorted(set(k for ids in rules.values() for k in ids)):
        cfg=prior.old.decode_config(actions[key]['config'],prior.old.get_registry())
        refit[key]=P.studio.fit(cfg,X,y,dev,test,scores=True)
        bag[key]=np.mean([P.studio.fit(cfg,X,y,dev[tr],test,scores=True) for repeat in folds for tr,_ in repeat],axis=0)
    results={}
    for method,keys in rules.items():
        for blend in (0.,.5,1.):
            scores=(1-blend)*P.average(keys,refit)+blend*P.average(keys,bag)
            results[f'{method}_{blend}']=P.studio.metrics(y.iloc[test],scores,options[keys]['cutoff'])['macro_f1']
    return name,results


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        cases=dict(pool.map(replay,prior.frozen()['cases']))
    summary={k:mean(r[k] for r in cases.values()) for k in next(iter(cases.values()))}
    write_json_atomic(OUT/'pairs.json',dict(summary=summary,cases=cases))
    print(summary)
