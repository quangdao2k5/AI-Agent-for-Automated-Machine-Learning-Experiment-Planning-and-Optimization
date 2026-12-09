"""Offline diagnostic: best attainable *search CV* in each fixed 40-config menu."""
from concurrent.futures import ProcessPoolExecutor
from statistics import mean

from scripts.study_direct_feedback import (ARMS, OBJECTIVE, OUT, bundle, lock, read, read_protocol,
                                          require, sha, studio, verify_hashes)


def diagnose(case):
    folder=OUT/case['id']
    X,y,split,folds=bundle(case)
    tr=split['dev_indices']
    train, labels=X.iloc[tr].reset_index(drop=True), y.iloc[tr].reset_index(drop=True)
    points={}
    for a in case['actions']:
        aid=a['id']
        path=folder/'cv'/f'{aid}.json'
        if not path.is_file():
            path=OUT/'coverage'/case['id']/f'{aid}.json'
            if not path.exists():
                lock(path,studio.choose_point(studio.curve(a,train,labels,folds),OBJECTIVE))
        points[aid]=read(path)['values']['macro_f1']
    top=max(points.values())
    winners=[a for a,v in points.items() if abs(v-top)<1e-12]
    gap={}
    for arm in ARMS:
        r=read(folder/arm/'selection.json')
        require(r['cv']==max(points[a] for a in r['actions']), 'Selected CV differs')
        gap[arm]=top-r['cv']
    warmup=max(points[a] for a in list(points)[:8])
    return dict(case=case['id'],best_cv=top,winners=winners,gap=gap,warmup_gain_available=top-warmup)


if __name__=='__main__':
    protocol=read_protocol()
    seal=read(OUT/'selection_lock.json')
    require(seal['protocol_sha']==sha(OUT/'protocol.json'),'Wrong study')
    verify_hashes(OUT,seal['files'])
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(diagnose,protocol['cases']))
    result=dict(selection_sha=sha(OUT/'selection_lock.json'),cases=rows,
                mean_cv_gap={a:mean(r['gap'][a] for r in rows) for a in ARMS},
                reached_best_cv={a:sum(r['gap'][a]<1e-12 for r in rows) for a in ARMS})
    lock(OUT/'coverage.json',result)
    print(result['mean_cv_gap'],result['reached_best_cv'])
