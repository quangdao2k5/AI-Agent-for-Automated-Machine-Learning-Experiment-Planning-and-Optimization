"""Cache only development-fold predictions, shared by all schedules for a given split."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scripts import paired_choice_data as data
from scripts import feedback_portfolio as pool
from scripts.grounded_suite import require


def predictions(case, action, audit=False):
    path=data.OUT/case['id']/'oof'/(action['id']+'.npy')
    path.parent.mkdir(parents=True,exist_ok=True)
    _,_,_,_,train,labels,folds=data.partitions(case['dataset'],case['seed'])
    if not path.exists():
        require(not audit,'Missing prediction file')
        values=pool.crossfit(action,train,labels,folds)
        tmp=path.with_suffix('.tmp.npy')
        np.save(tmp,values,allow_pickle=False)
        tmp.replace(path)
    scores=np.load(path,allow_pickle=False)
    require(scores.shape==(3,len(labels)) and np.isfinite(scores).all(),'Invalid OOF predictions')
    return scores


def warmup(args):
    case=data.case(*args)
    for action in case['actions'][:8]:
        predictions(case,action)
    print(case['id'],flush=True)


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as executor:
        list(executor.map(warmup,[(n,s) for n in data.SOURCES for s in data.legacy.SEEDS]))
