"""Fresh tasks for the final stacking study. No input from earlier score tables."""
from functools import lru_cache
import numpy as np
import pandas as pd
from sklearn.datasets import make_classification, make_hastie_10_2, make_moons, make_circles
from sklearn.model_selection import StratifiedGroupKFold
from scripts import studio_comparison_protocol as legacy
from scripts.grounded_suite import require,sha
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import validate_cv_folds

ROOT=legacy.ROOT
OUT=ROOT/'artifacts/feedback_stack_validation'
POSITIVE={'analcatdata_authorship':0,'churn':1,'mfeat_fourier':0,'page_blocks':1,
          'satimage':1,'segmentation':0,'texture':2,'twonorm':1}
SOURCES={**{name:841 if name=='analcatdata_authorship' else 1500 for name in POSITIVE},
         'noisy_linear':1500,'radial':1500,'moons':1500,'circles':1500}
SEED=29172


@lru_cache(maxsize=12)
def load(name):
    if name in POSITIVE:
        path=OUT/'sources'/(name+'.tsv.gz')
        require('oid sha256:'+sha(path) in (OUT/'sources'/(name+'.lfs')).read_text().splitlines(),'Integrity')
        frame=pd.read_csv(path,sep='\t')
        if len(frame)>1500:
            frame=frame.sample(1500,random_state=SEED).sort_index().reset_index(drop=True)
        target=frame.pop('target')
        require(target.notna().all(),'Unknown class')
        if name=='churn':
            frame=frame.drop(columns=['phone number','state','area code'])
        X=frame.astype(float)
        y=target.eq(POSITIVE[name]).astype(int)
    else:
        kwargs=dict(n_samples=SOURCES[name],random_state=SEED)
        if name=='radial':
            features,labels=make_hastie_10_2(**kwargs)
        elif name=='noisy_linear':
            features,labels=make_classification(**kwargs,n_features=40,n_informative=12,n_redundant=8,
                weights=[.7,.3],n_clusters_per_class=1,flip_y=.08)
        elif name=='circles':
            features,labels=make_circles(**kwargs,factor=.5,noise=.18)
        else:
            features,labels=make_moons(**kwargs,noise=.28)
        X,y=pd.DataFrame(features),pd.Series((labels==1).astype(int))
    X.columns=[f'x{i}' for i in range(X.shape[1])]
    require(set(y)=={0,1} and len(X)==SOURCES[name] and np.isfinite(X).all().all(),'Invalid data')
    groups=X.groupby(list(X.columns),dropna=False,sort=False).ngroup().to_numpy()
    return X,y,groups
@lru_cache(maxsize=36)
def partitions(name,seed):
    X,y,groups=load(name)
    dev,test=list(StratifiedGroupKFold(3,shuffle=True,random_state=2903).split(X,y,groups))[legacy.SEEDS.index(seed)]
    require(set(groups[dev]).isdisjoint(groups[test]) and set(y.iloc[test])=={0,1},'Invalid test split')
    train=X.iloc[dev].reset_index(drop=True)
    labels=y.iloc[dev].reset_index(drop=True)
    folds=[]
    for s in (seed,731,991):
        repeat=list(StratifiedGroupKFold(3,shuffle=True,random_state=s).split(train,labels,groups[dev]))
        validate_cv_folds(repeat,len(dev),labels.to_numpy(),groups[dev])
        folds.append(repeat)
    return X,y,dev,test,train,labels,folds


def case(name,seed):
    _,_,dev,test,train,labels,folds=partitions(name,seed)
    info=dict(n_features=train.shape[1],minority_fraction=float(labels.value_counts(normalize=True).min()),
              missing_fraction=float(train.isna().to_numpy().mean()),has_categorical=False)
    group=legacy.studio.group_key(legacy.studio.data_profile(info),legacy.OBJECTIVE,0.)
    profile=dict(rows=len(dev),columns=train.shape[1],positive_fraction=round(float(labels.mean()),4),
                 missing=round(info['missing_fraction'],4),binary_columns=int((train.nunique()<=2).sum()))
    metadata=legacy.studio.base.make_dataset_summary(name,train,labels,list(train.columns),[])
    actions=legacy.studio.base.catalogue(name,seed,metadata)
    require(len(actions)==40 and min(len(t) for f in folds for t,_ in f)>=31,'Catalogue not applicable')
    return dict(id=f'{name}_{seed}',dataset=name,seed=seed,actions=actions,group=group,profile=profile,
                cap=legacy.studio.POLICY['groups'][group]['cap_usd'],split=split_fingerprint([dev,test,folds]))
