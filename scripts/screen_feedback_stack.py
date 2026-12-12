"""Post-hoc development only. Cache full refits for existing feedback and blind schedules."""
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
import numpy as np
from sklearn.linear_model import LogisticRegression
from scipy.special import expit
from threadpoolctl import threadpool_limits

from scripts import study_weighted_feedback as last
from scripts.grounded_suite import read
from src.storage import write_json_atomic

STUDIES=[last.prior.previous,last.prior,last]
OUT=last.ROOT/'artifacts/feedback_stack_development'


@threadpool_limits.wrap(limits=1)
def replay(job):
    idx,case=job
    study=STUDIES[idx]
    folder=study.OUT/case['id']
    saved=OUT/(case['id']+'.npz')
    actions={a['id']:a for a in case['actions']}
    if not saved.exists():
        X,y,dev,test,_,labels,folds=study.data.partitions(case['dataset'],case['seed'])
        ids=list(dict.fromkeys(k for a in ('feedback','blind') for k in read(folder/a/'selection.json')['trial_ids']))
        refit=read(folder/'test_predictions.json')['refit' if idx else 'scores']
        oof=[]
        for k in ids:
            oof.append(np.load(folder/'oof'/(k+'.npy'),allow_pickle=False))
            if k not in refit:
                cfg=last.old.decode_config(actions[k]['config'],last.old.get_registry())
                refit[k]=last.old.studio.fit(cfg,X,y,dev,test,scores=True)
        np.savez_compressed(saved,ids=ids,labels=labels.to_numpy(),y=y.iloc[test].to_numpy(),oof=oof,refit=[refit[k] for k in ids])
    with np.load(saved,allow_pickle=False) as f:
        keys=f['ids'].tolist()
        labels,y=f['labels'],f['y']
        oof,refit=({k:v for k,v in zip(keys,f[n],strict=True)} for n in ('oof','refit'))
    points={k:last.pool.choose(labels,v) for k,v in oof.items()}
    def test(ids):
        train=np.stack([oof[k].mean(axis=0) for k in ids],axis=1)
        pred=np.stack([refit[k] for k in ids],axis=1)
        result={}
        for C in (.1,1.,10.):
            clf=LogisticRegression(C=C,max_iter=2000).fit(train,labels)
            scores=clf.predict_proba(pred)[:,1]
            p=labels.mean()
            for power in (0.,.5,1.):
                threshold=expit(power*np.log(p/(1-p)))
                result[f'{C}_{power}']=last.pool.studio.metrics(y,scores,threshold)['macro_f1']
        return result
    arms={}
    for arm in ('feedback','blind'):
        r=read(folder/arm/'selection.json')
        rank=last.pool.top_families(actions,{k:points[k] for k in r['trial_ids']})
        groups=[set(r['trace'][j]['families']) for j in (0,1)]
        schedules={'all':r['trial_ids'],'eight':rank,'top3':rank[:3],
                   'last4':[k for k in rank if actions[k]['family'] in groups[1]],
                   'first4':[k for k in rank if actions[k]['family'] in groups[0]],
                   'last_variants':[k for k in r['trial_ids'] if actions[k]['family'] in groups[1]]}
        arms[arm]={n+'_'+m:score for n,ids in schedules.items() for m,score in test(ids).items()}
    return case['id'],arms


def run():
    OUT.mkdir(exist_ok=True,parents=True)
    jobs=[(i,c) for i,s in enumerate(STUDIES) for c in s.frozen()['cases']]
    base={r['case']:r['arms']['studio']['test'] for s in STUDIES for r in read(s.OUT/'results.json')['rows']}
    with ProcessPoolExecutor(max_workers=5) as executor:
        cases=dict(executor.map(replay,jobs))
    summary={}
    for method in next(iter(cases.values()))['feedback']:
        entries=[]
        for idx in range(3):
            keys=[case['id'] for i,case in jobs if i==idx]
            entries.append([mean(cases[k]['feedback'][method]-(base[k] if a=='studio' else cases[k]['blind'][method]) for k in keys)
                            for a in ('studio','blind')])
        summary[method]=entries
    write_json_atomic(OUT/'screen.json',dict(summary=summary,cases=cases))
    for k,v in sorted(summary.items(),key=lambda t:min(np.mean(t[1],axis=0)),reverse=True)[:12]:
        print(k,np.round(v,4).tolist(),np.round(np.mean(v,axis=0),4))
    print('Best vs Studio')
    for k,v in sorted(summary.items(),key=lambda t:np.mean(t[1],axis=0)[0],reverse=True)[:6]:
        print(k,np.round(v,4).tolist(),np.round(np.mean(v,axis=0),4))


if __name__=='__main__':
    run()
