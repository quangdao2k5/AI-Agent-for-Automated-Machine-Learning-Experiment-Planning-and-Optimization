"""Independent binary tasks for the Studio portfolio comparison."""
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from scripts import studio_comparison_protocol as legacy
from scripts.grounded_suite import require
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import validate_cv_folds

OUT = legacy.ROOT/'artifacts/feedback_portfolio_confirmation'
SOURCES = {
    'votes': ('105/congressional+voting+records', 'democrat vs republican', 435),
    'glass': ('42/glass+identification', 'non-window types 5,6,7 vs window', 214),
    'spectf': ('96/spectf+heart', 'first column, label 1 vs 0', 267),
    'vehicle': ('149/statlog+vehicle+silhouettes', 'saab vs other vehicles', 846),
    'yeast': ('110/yeast', 'CYT vs other locations', 1484),
    'tictactoe': ('101/tic+tac+toe+endgame', 'positive vs negative, rotations and reflections grouped', 958),
}


def archive(name):
    return OUT/'sources'/(SOURCES[name][0].split('/')[0]+'.zip')


def symmetry_key(row):
    board = np.asarray(row).reshape(3, 3)
    return min(''.join(np.rot90(b,k).ravel()) for b in (board, board.T) for k in range(4))


def load(name):
    groups = None
    with ZipFile(archive(name)) as z:
        def table(path, sep=','):
            with z.open(path) as stream:
                return pd.read_csv(stream, header=None, sep=sep)
        if name == 'votes':
            frame = table('house-votes-84.data')
            y = frame.pop(0).eq('democrat')
            X = frame.apply(lambda col: col.map({'y':1.,'n':0.,'?':np.nan}))
        elif name == 'glass':
            frame = table('glass.data')
            y = frame.pop(10).isin([5,6,7])
            X = frame.drop(columns=[0])
        elif name == 'spectf':
            X = pd.concat([table('SPECTF.train'),table('SPECTF.test')], ignore_index=True)
            y = X.pop(0)
        elif name == 'vehicle':
            X = pd.concat([table(f,r'\s+') for f in sorted(z.namelist()) if f.endswith('.dat')],ignore_index=True)
            y = X.pop(18).eq('saab')
        elif name == 'yeast':
            frame = table('yeast.data',r'\s+')
            y = frame.pop(9).eq('CYT')
            X = frame.drop(columns=[0])
        else:
            frame = table('tic-tac-toe.data')
            y = frame.pop(9).eq('positive')
            groups = pd.factorize(np.array([symmetry_key(r) for r in frame.to_numpy()]))[0]
            X = pd.DataFrame({f'{pos}_{v}':frame[pos].eq(v) for pos in frame for v in ('x','o','b')})
    X = X.astype(float)
    X.columns = [f'x{i}' for i in range(X.shape[1])]
    require(len(X)==SOURCES[name][2] and set(y)=={0,1}, 'Unexpected data or label count')
    require(not X.isna().all().any() and (name=='votes' or not X.isna().any().any()),'Invalid features')
    if groups is None:
        groups = X.groupby(list(X.columns),dropna=False,sort=False).ngroup().to_numpy()
    return X, y.astype(int), groups


def partitions(name, seed):
    X,y,groups = load(name)
    outer = StratifiedGroupKFold(3, shuffle=True, random_state=2903)
    dev, test = list(outer.split(X,y,groups))[legacy.SEEDS.index(seed)]
    require(set(groups[dev]).isdisjoint(groups[test]) and set(y.iloc[test])=={0,1},'Invalid outer partition')
    train = X.iloc[dev].reset_index(drop=True)
    labels = y.iloc[dev].reset_index(drop=True)
    repeats = []
    for s in (seed,731,991):
        cv = StratifiedGroupKFold(3, shuffle=True, random_state=s)
        folds = list(cv.split(train,labels,groups[dev]))
        validate_cv_folds(folds,len(dev),labels.to_numpy(),groups[dev])
        repeats.append(folds)
    return X,y,dev,test,train,labels,repeats


def case(name, seed):
    _,_,dev,test,train,labels,folds = partitions(name,seed)
    info = dict(n_features=train.shape[1], minority_fraction=float(labels.value_counts(normalize=True).min()),
                missing_fraction=float(train.isna().to_numpy().mean()), has_categorical=False)
    group = legacy.studio.group_key(legacy.studio.data_profile(info),legacy.OBJECTIVE,0.)
    profile = dict(rows=len(dev),columns=train.shape[1],positive_fraction=round(float(labels.mean()),4),
                   missing=round(info['missing_fraction'],4),binary_columns=int((train.nunique()<=2).sum()))
    metadata = legacy.studio.base.make_dataset_summary(name,train,labels,list(train.columns),[])
    actions = legacy.studio.base.catalogue(name,seed,metadata)
    require(len(actions)==40 and min(len(t) for f in folds for t,_ in f)>=31,'Catalogue not applicable')
    return dict(id=f'{name}_{seed}',dataset=name,seed=seed,actions=actions,group=group,profile=profile,
                cap=legacy.studio.POLICY['groups'][group]['cap_usd'],split=split_fingerprint([dev,test,folds]))
