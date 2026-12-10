"""Exploratory development-only check of finalist selection on new CV fold assignments."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

from scripts.study_direct_feedback import (ARMS, OUT, SEEDS, bundle, decode_config, get_registry, lock,
    read, read_protocol, require, sha, source, studio, validate_cv_folds, verify_hashes)
from src.data_manager import create_splits


DEST=OUT/'finalists'
REPEATS=(1601,2659,3571)


def confirm(case):
    folder=OUT/case['id']
    X,y,split,_=bundle(case)
    tr=split['dev_indices']
    train=X.iloc[tr].reset_index(drop=True)
    labels=y.iloc[tr].reset_index(drop=True)
    raw,raw_y,groups,_=source.load_data(case['name'])
    old_dev=create_splits(raw,raw_y,groups,case['seed'])['dev_indices']
    groups=groups[old_dev][tr]
    folds=[]
    for seed in REPEATS:
        repeat=list(StratifiedGroupKFold(3,shuffle=True,random_state=seed).split(train,labels,groups))
        validate_cv_folds(repeat,len(train),labels.to_numpy(),groups)
        folds.append(repeat)
    actions={a['id']:a for a in case['actions']}
    output={}
    for arm in ARMS:
        historical=read(folder/arm/'selection.json')
        points={a:read(folder/'cv'/f'{a}.json') for a in historical['actions']}
        shortlist=sorted(points,key=lambda a:-points[a]['values']['macro_f1'])[:3]
        confirmed={}
        for aid in shortlist:
            cutoff=points[aid]['cutoff']
            p=DEST/case['id']/f'{aid}.json'
            if not p.exists():
                curve=studio.curve(actions[aid],train,labels,folds)
                selected=next(r for r in curve if r['cutoff']==cutoff)
                lock(p,selected)
            record=read(p)
            require(record['cutoff']==cutoff,'Original configuration cutoff changed')
            confirmed[aid]=record['values']['macro_f1']
        # Rank on the three further repetitions, keeping every cutoff fixed.
        best=max(confirmed,key=confirmed.get)
        output[arm]=dict(shortlist=shortlist,cv=confirmed,winner=best,cutoff=points[best]['cutoff'])
    lock(DEST/case['id']/'selections.json',output)


def run(phase):
    cases=read_protocol()['cases']
    protocol=dict(scope='exploratory only: the original development validation outcomes informed the question',
                  original_results=sha(OUT/'results.json'),source=sha(Path(__file__)),repeats=list(REPEATS),
                  policy='top 3 unique configs by original CV, frozen candidate cutoffs, rank solely by mean of 3 further grouped 3-fold CV repetitions. Same for all arms. No re-prompt.')
    lock(DEST/'protocol.json',protocol)
    seal=read(OUT/'selection_lock.json')
    verify_hashes(OUT,seal['files'])
    if phase=='select':
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(confirm,cases))
        files={str(p.relative_to(DEST)):sha(p) for case in cases for p in (DEST/case['id']).glob('*.json')}
        lock(DEST/'selection_lock.json',dict(protocol_sha=sha(DEST/'protocol.json'),files=files))
        return
    sealed=read(DEST/'selection_lock.json')
    require(sealed['protocol_sha']==sha(DEST/'protocol.json'),'Unexpected finalist protocol')
    verify_hashes(DEST,sealed['files'])
    rows=[]
    for case in cases:
        X,y,split,_=bundle(case)
        tr,va=split['dev_indices'],split['test_indices']
        actions={a['id']:a for a in case['actions']}
        choices=read(DEST/case['id']/'selections.json')
        fitted={}
        scores={}
        for arm in ARMS:
            r=choices[arm]
            aid=r['winner']
            if aid not in fitted:
                fitted[aid]=studio.fit(decode_config(actions[aid]['config'],get_registry()),X,y,tr,va,scores=True)
            scores[arm]=float(f1_score(y.iloc[va],fitted[aid]>=r['cutoff'],average='macro'))
        rows.append(dict(case=case['id'],name=case['name'],scores=scores))
    means={arm:mean(r['scores'][arm] for r in rows) for arm in ARMS}
    differences=[r['scores']['feedback']-r['scores']['blind'] for r in rows]
    result=dict(scope=protocol['scope'],rows=rows,means=means,difference=mean(differences),
                wins=sum(d>1e-12 for d in differences),ties=sum(abs(d)<=1e-12 for d in differences),losses=sum(d< -1e-12 for d in differences),
                selection_sha=sha(DEST/'selection_lock.json'))
    lock(DEST/'results.json',result)
    print(means,result['difference'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=('select','score'))
    run(parser.parse_args().phase)
