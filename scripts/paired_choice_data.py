"""UCI binary tasks, with three disjoint outer tests and repeated grouped OOF."""
from functools import lru_cache
from io import StringIO
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from scripts import studio_comparison_protocol as legacy
from scripts.grounded_suite import require, sha
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import validate_cv_folds

OUT = legacy.ROOT/'artifacts/feedback_pair_selection'
SOURCES = {
    'balance': ('12/balance+scale','R vs L or B',625),
    'car': ('19/car+evaluation','unacceptable vs rest',1728),
    'vertebral': ('212/vertebral+column','abnormal vs normal',310),
    'cmc': ('30/contraceptive+method+choice','class 2 vs rest',1473),
    'dermatology': ('33/dermatology','class 1 vs rest',366),
    'coimbra': ('451/breast+cancer+coimbra','class 2 vs 1',116),
    'seismic': ('266/seismic+bumps','class 1 vs 0',2584),
    'waveform': ('107/waveform+database+generator+version+1','class 0 vs rest, 21 features',5000),
}


def archive(name):
    return OUT/'sources'/(SOURCES[name][0].split('/')[0]+'.zip')


@lru_cache(maxsize=8)
def load(name):
    with ZipFile(archive(name)) as z:
        def table(path, sep=','):
            with z.open(path) as stream:
                return pd.read_csv(stream, header=None, sep=sep, na_values=['?'])
        if name=='balance':
            X=table('balance-scale.data')
            y=X.pop(0).eq('R')
        elif name=='car':
            X=table('car.data')
            y=X.pop(6).eq('unacc')
            prices=['low','med','high','vhigh']
            for i,options in enumerate([prices,prices,['2','3','4','5more'],['2','4','more'],
                                        ['small','med','big'],['low','med','high']]):
                X[i]=X[i].map({k:j for j,k in enumerate(options)})
        elif name=='vertebral':
            X=table('column_2C.dat',r'\s+')
            y=X.pop(6).eq('AB')
        elif name=='cmc':
            X=table('cmc.data')
            y=X.pop(9).eq(2)
            X=pd.get_dummies(X,columns=[6])
        elif name=='dermatology':
            X=table('dermatology.data')
            y=X.pop(34).eq(1)
        elif name=='coimbra':
            with z.open('dataR2.csv') as stream:
                X=pd.read_csv(stream)
            y=X.pop('Classification').eq(2)
        elif name=='seismic':
            X=pd.read_csv(StringIO(z.read('seismic-bumps.arff').decode().split('@data')[-1]),header=None)
            y=X.pop(18).eq(1)
            X=pd.get_dummies(X,columns=[0,1,2,7])
        elif name=='waveform':
            X=pd.read_csv(OUT/'sources/waveform.data',header=None)
            y=X.pop(21).eq(0)
    X=X.astype(float)
    X.columns=[f'x{i}' for i in range(X.shape[1])]
    require(len(X)==SOURCES[name][2] and set(y)=={0,1},'Incorrect binary data')
    require(not X.isna().all().any() and (name=='dermatology' or not X.isna().any().any()),'Unexpected NaNs')
    groups=X.groupby(list(X.columns),dropna=False,sort=False).ngroup().to_numpy()
    return X,y.astype(int),groups


@lru_cache(maxsize=24)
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
