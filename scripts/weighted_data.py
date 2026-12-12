"""Original two-class PMLB tasks, with deterministic identifier removal and grouped splits."""
from functools import lru_cache
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from scripts import studio_comparison_protocol as legacy
from scripts.grounded_suite import require, sha
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import validate_cv_folds

ROOT=legacy.ROOT
OUT=ROOT/'artifacts/feedback_weighted'
SOURCES=dict(backache=180,biomed=209,heart_disease_cleveland=303,hepatitis=155,irish=500,monk1=556,
             prnn_crabs=200,prnn_synth=250,saheart=462,threeOf9=512,tokyo1=959,xd6=973)
DROP={'backache':['id'],'biomed':['Observation_number','Hospital_identification_number_for_blood_sample',
      'Date_that_blood_sample_was_taken'],'prnn_crabs':['index']}
PATIENT='Hospital_identification_number_for_blood_sample'


@lru_cache(maxsize=12)
def load(name):
    path=OUT/'sources'/(name+'.tsv.gz')
    require('oid sha256:'+sha(path) in (OUT/'sources'/(name+'.lfs')).read_text().splitlines(),'Wrong PMLB hash')
    frame=pd.read_csv(path,sep='\t')
    target=frame.pop('target')
    require(len(frame)==SOURCES[name] and set(target)==({1,2} if name=='hepatitis' else {0,1}),'Unexpected labels')
    y=target.eq(1).astype(int)
    X=frame.drop(columns=DROP.get(name,[])).astype(float)
    require(np.isfinite(X.dropna()).all().all() and (name=='heart_disease_cleveland' or not X.isna().any().any()),
            'Bad inputs')
    X.columns=[f'x{i}' for i in range(X.shape[1])]
    groups=X.groupby(list(X.columns),dropna=False,sort=False).ngroup().to_numpy()
    if name=='biomed':
        for ids in frame.groupby(PATIENT).indices.values():
            groups[np.isin(groups,groups[ids])]=groups[ids].min()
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
