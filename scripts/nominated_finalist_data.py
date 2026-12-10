"""Prepare the public data snapshots and the three disjoint test folds."""
import argparse
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from scripts.grounded_suite import read, require, sha
from scripts.feedback_threshold_guard import lock
from scripts import studio_engine as studio
from src.data_manager import create_splits, validate_cv_folds

OUT = studio.ROOT/'artifacts/feedback_nominated_finalist'
SOURCES = {'german':'144/statlog+german+credit+data', 'climate':'252/climate+model+simulation+crashes',
           'miniboone':'199/miniboone+particle+identification'}
SEEDS = (42,137,2026)


def snapshot(name, archive):
    with ZipFile(archive) as z:
        if name == 'german':
            data = pd.read_csv(z.open('german.data-numeric'),sep=r'\s+',header=None)
            X, label = data.iloc[:,:-1], data.iloc[:,-1]
            require(X.shape==(1000,24) and set(label)=={1,2},'German Credit format changed')
            y = label.eq(2).astype(int)
            group = np.zeros(len(y),int)
        elif name == 'climate':
            data = pd.read_csv(z.open('pop_failures.dat'),sep=r'\s+')
            group = data.pop('Study').to_numpy()
            run = data.pop('Run')
            y = data.pop('outcome').eq(0).astype(int)
            X = data
            require(X.shape==(540,18) and len(set(zip(group,run)))==540 and set(group)=={1,2,3},'Climate format changed')
        else:
            with z.open('MiniBooNE_PID.txt') as stream:
                signal, background = map(int,stream.readline().split())
                X = pd.read_csv(stream,sep=r'\s+',header=None)
            require(X.shape==(signal+background,50),'MiniBooNE format changed')
            y = pd.Series((np.arange(len(X))<signal).astype(int))
            group = np.zeros(len(y),int)
        idx = np.arange(len(y))
        if name == 'miniboone':
            idx = np.sort(np.random.default_rng(741).choice(len(y),2500,replace=False))
        path = OUT/'sources'/f'{name}.npz'
        payload = dict(features=X.to_numpy(dtype=float)[idx],labels=y.to_numpy()[idx],
                       source_rows=idx,study=group[idx])
        require(np.isfinite(payload['features']).all() and set(payload['labels'])=={0,1},'Invalid source data')
        if path.exists():
            with np.load(path,allow_pickle=False) as old:
                require(all(np.array_equal(old[k],v) for k,v in payload.items()),'Snapshot drift')
        else:
            np.savez_compressed(path,**payload)
        lock(path.with_suffix('.json'),dict(url=f'https://archive.ics.uci.edu/static/public/{SOURCES[name]}.zip',
             archive_sha256=sha(archive),source_rows=len(y),used=len(idx),archive_member=z.namelist(),
             features=X.shape[1],sample_sha256=sha(path)))


def dataset(name):
    path=OUT/'sources'/f'{name}.npz'
    require(sha(path)==read(path.with_suffix('.json'))['sample_sha256'],'Source snapshot changed')
    with np.load(path,allow_pickle=False) as rec:
        X = pd.DataFrame(rec['features'])
        y = pd.Series(rec['labels'])
        study = rec['study']
    X.columns = [f'x{i}' for i in range(X.shape[1])]
    groups = X.groupby(list(X.columns),sort=False,dropna=False).ngroup().to_numpy()
    return X,y,groups,study


def partitions(name, seed):
    X,y,groups,study = dataset(name)
    fold = SEEDS.index(seed)
    if name=='climate':
        test = np.flatnonzero(study==fold+1)
        other = np.flatnonzero(study!=fold+1)
    else:
        outer=list(StratifiedGroupKFold(3,shuffle=True,random_state=2903).split(X,y,groups))
        other,test = outer[fold]
    inner=create_splits(X.iloc[other],y.iloc[other],groups[other],seed)
    search,judge = other[inner['dev_indices']],other[inner['test_indices']]
    for a,b in ((search,judge),(search,test),(judge,test)):
        require(set(groups[a]).isdisjoint(groups[b]) and not np.intersect1d(a,b).size,'Overlapping groups')
    require(sorted(np.concatenate([search,judge,test]))==list(range(len(y))) and
            all(set(y.iloc[a])=={0,1} for a in (search,judge,test)),'Invalid partition')
    folds=[inner['cv_folds']]
    for repeat in (731,991):
        r=list(StratifiedGroupKFold(3,shuffle=True,random_state=repeat).split(X.iloc[search],y.iloc[search],groups[search]))
        validate_cv_folds(r,len(search),y.iloc[search].to_numpy(),groups[search])
        folds.append(r)
    return X,y,dict(search=search,judge=judge,test=test),folds


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name',choices=list(SOURCES))
    parser.add_argument('archive',type=Path)
    args=parser.parse_args()
    (OUT/'sources').mkdir(parents=True,exist_ok=True)
    snapshot(args.name,args.archive)
