"""Development-only CPU screening of a pre-sampled, larger registry menu."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from statistics import mean

from sklearn.metrics import f1_score

from scripts.action_changes_v2 import effective_key
from scripts.study_direct_feedback import (OBJECTIVE, OUT, bundle, decode_config, get_registry, lock, read,
    read_protocol, require, sha, source, studio, verify_hashes)
from src.proposers.random_search import RandomSearchProposer
from src.validator import normalize_config,validate_config

DEST=OUT/'registry_screen'


def draw(case):
    X,y,split,folds=bundle(case)
    tr=split['dev_indices']
    meta=source.make_dataset_summary(case['name'],X.iloc[tr],y.iloc[tr],list(X.columns),[])
    registry=get_registry()
    seen={effective_key(decode_config(a['config'],registry),meta) for a in case['actions']}
    proposer=RandomSearchProposer(case['name'],case['seed']+5101,registry)
    min_train=min(len(train) for repeat in folds for train,_ in repeat)
    counts=Counter()
    extras=[]
    # Trigger the sampler's post-initial phase; it uses only the history length.
    for _ in range(2000):
        cfg=proposer.propose([None],24)
        fam=cfg.model_id
        if counts[fam]>=2:
            continue
        aid=f'extra_{fam}_{counts[fam]+1}'
        cfg=normalize_config(replace(cfg,seed=case['seed'],experiment_id=aid),registry)
        require(validate_config(cfg,registry).is_valid,'Invalid sampled configuration')
        key=effective_key(cfg,meta)
        if key in seen or cfg.hyperparameters.get('n_neighbors',1)>min_train:
            continue
        seen.add(key)
        counts[fam]+=1
        extras.append(dict(id=aid,family=fam,config=cfg.to_dict()))
        if len(extras)==16:
            break
    require(len(counts)==8 and set(counts.values())=={2},'Insufficient family coverage')
    return extras


def measure(item):
    case,extras=item
    X,y,split,folds=bundle(case)
    tr=split['dev_indices']
    train,labels=X.iloc[tr].reset_index(drop=True),y.iloc[tr].reset_index(drop=True)
    points={}
    for a in case['actions']:
        path=OUT/case['id']/'cv'/f"{a['id']}.json"
        if not path.exists():
            path=OUT/'coverage'/case['id']/f"{a['id']}.json"
        points[a['id']]=read(path)
    best=lambda: max(points,key=lambda aid:points[aid]['values']['macro_f1'])
    old=best()
    for a in extras:
        path=DEST/case['id']/f"{a['id']}.json"
        if not path.exists():
            lock(path,studio.choose_point(studio.curve(a,train,labels,folds),OBJECTIVE))
        points[a['id']]=read(path)
    new=best()
    lock(DEST/case['id']/'selection.json',{k:dict(id=aid,cv=points[aid]['values']['macro_f1'],cutoff=points[aid]['cutoff'])
                                            for k,aid in [('original',old),('expanded',new)]})


def main(phase):
    cases=read_protocol()['cases']
    if phase=='freeze':
        protocol=dict(files={str(Path(__file__).name):sha(Path(__file__))},development_sha=sha(OUT/'protocol.json'),
            metric='best CV among original 40 vs same 40 plus 16 stratified registry draws, two per family; freeze winners before nested validation, no API',
            extras={c['id']:draw(c) for c in cases})
        lock(DEST/'protocol.json',protocol)
        return
    p=read(DEST/'protocol.json')
    require(p['development_sha']==sha(OUT/'protocol.json') and p['files'][Path(__file__).name]==sha(Path(__file__)),'Protocol changed')
    if phase=='select':
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(measure,[(c,p['extras'][c['id']]) for c in cases]))
        paths=[f for c in cases for f in (DEST/c['id']).glob('*.json')]
        lock(DEST/'lock.json',dict(protocol=sha(DEST/'protocol.json'),files={str(f.relative_to(DEST)):sha(f) for f in paths}))
        return
    seal=read(DEST/'lock.json')
    require(seal['protocol']==sha(DEST/'protocol.json'),'Menu changed')
    verify_hashes(DEST,seal['files'])
    rows=[]
    for c in cases:
        X,y,split,_=bundle(c)
        tr,va=split['dev_indices'],split['test_indices']
        actions={a['id']:a for a in c['actions']+p['extras'][c['id']]}
        choices=read(DEST/c['id']/'selection.json')
        fitted={}
        for r in choices.values():
            aid=r['id']
            if aid not in fitted:
                cfg=decode_config(actions[aid]['config'],get_registry())
                fitted[aid]=studio.fit(cfg,X,y,tr,va,scores=True)
            r['validation']=float(f1_score(y.iloc[va],fitted[aid]>=r['cutoff'],average='macro'))
        rows.append(dict(case=c['id'],**choices))
    summary=dict(rows=rows,improved_cv=sum(r['expanded']['cv']>r['original']['cv'] for r in rows),
                 cv_delta=mean(r['expanded']['cv']-r['original']['cv'] for r in rows),
                 validation_delta=mean(r['expanded']['validation']-r['original']['validation'] for r in rows))
    lock(DEST/'results.json',summary)
    print({k:v for k,v in summary.items() if k!='rows'})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['freeze','select','score'])
    main(parser.parse_args().phase)
