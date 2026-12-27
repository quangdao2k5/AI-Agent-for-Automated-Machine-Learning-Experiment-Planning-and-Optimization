"""CPU-only matched final-cutoff experiment. No search step, GPT call or held-out data in choose()."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import mean
import argparse
import json

import numpy as np
from threadpoolctl import threadpool_limits
from scripts import stack_confirmation_data as archive, feedback_portfolio as pool
from scripts.studio_hypothesis_study import dataset, engine, EVIDENCE, require, h, web, write_json_atomic
from scripts.verify_published_targets import split_fingerprint

DEST = EVIDENCE/'096-cutoffs.json'
LOCK = web.DATA/'assessment096'/'locked.json'
NAMES = ('phoneme','pumpkin','pc4','bankruptcy')
METRIC = 'macro_f1'


def read(path):
    return json.loads(path.read_text())


def choose(labels, scores, start):
    """Improve at least two CV repeats with no loss in any. Tie: nearest to original then lower."""
    require(scores.shape==(3,len(labels)) and np.isfinite(scores).all(), 'Bad OOF scores')
    def evaluate(cut):
        return [engine.metrics(labels,row,cut)[METRIC] for row in scores]
    base = evaluate(start)
    candidates = []
    for i in range(1,100):
        cutoff = i/100
        vals = evaluate(cutoff)
        changes = [a-b for a,b in zip(vals,base,strict=True)]
        if min(changes)>=0 and sum(v>0 for v in changes)>=2:
            candidates.append((mean(vals),-abs(cutoff-start),-cutoff,vals))
    best = max(candidates,default=None)
    return dict(start=start, selected=start if best is None else -best[2], base=base,
                refined=base if best is None else best[3], eligible=len(candidates))


def source(name, path=None):
    if name=='phoneme':
        info = read(EVIDENCE/'092-phoneme.json')
        if path is None:
            request = next((web.DATA/'hypothesis-review').glob('*/request.json'))
            path = web.DATA/'uploads'/read(request)['upload']
        data = Path(path).read_bytes()
        require(sha256(data).hexdigest()==info['csv_sha256'], 'Wrong Phoneme data')
        prepared = engine.prepare(web.upload_frame(data),info['options'])
        result = info['runs'][h.VERSION]['result']
    else:
        meta,prepared,_,_=dataset(name)
        info = read(EVIDENCE/'093-three-datasets.json')
        require(meta==info['protocol']['cases'][name], 'Input mismatch')
        result = info['runs'][name][h.VERSION]['result']
    return prepared,result


def current(task):
    name,path = task
    (X,y,split,folds,_),result = source(name,path)
    dev = split['dev_indices']
    train,labels = X.iloc[dev].reset_index(drop=True),y.iloc[dev].reset_index(drop=True)
    with threadpool_limits(limits=1):
        pred = pool.crossfit(dict(config=result['config']),train,labels,folds)
    decision = choose(labels,pred,result['cutoff'])
    require(abs(mean(decision['base'])-result['cv'][METRIC])<1e-12,'Different CV result')
    print(name,'locked from CV',decision['start'],decision['selected'],flush=True)
    return name,decision


def historical():
    out = {}
    cases = read(archive.OUT/'protocol.json')['cases']
    require(len(cases)==36, 'Missing paired cases')
    for case in cases:
        folder = archive.OUT/case['id']
        _,_,dev,test,_,labels,folds = archive.partitions(case['dataset'],case['seed'])
        require(split_fingerprint([dev,test,folds])==case['split'],'Different partition')
        selection = read(folder/'studio'/'selection.json')
        winner = selection['winner']
        scores = np.load(folder/'oof'/(winner+'.npy'),allow_pickle=False)
        decision = choose(labels,scores,selection['product_cutoff'])
        require(abs(mean(decision['base'])-selection['scores'][winner])<1e-12, 'Different archived CV')
        out[case['id']] = dict(**decision,winner=winner,dataset=case['dataset'],seed=case['seed'])
    return out


def lock(path):
    require(not LOCK.exists(),'Selection already locked')
    with ProcessPoolExecutor(3) as pool_exec:
        choices = dict(pool_exec.map(current,[(name,path) for name in NAMES]))
    write_json_atomic(LOCK,dict(current=choices,archive=historical(), method=sha256(Path(__file__).read_bytes()).hexdigest(),
        gate='higher mean and no loss on the four V1 datasets, higher mean and more wins than losses in 36 older cases'))


def score(labels,pred,decision,expected):
    old,new = [engine.metrics(labels,pred,decision[k]) for k in ('start','selected')]
    require(abs(old[METRIC]-expected)<1e-12, 'Did not reproduce original test')
    return dict(**decision, original_test=old, revised_test=new, delta=new[METRIC]-old[METRIC])


def stats(rows):
    return dict(changed=sum(r['start']!=r['selected'] for r in rows),
                wins=sum(r['delta']>0 for r in rows), losses=sum(r['delta']<0 for r in rows),
                ties=sum(r['delta']==0 for r in rows), original=mean(r['original_test'][METRIC] for r in rows),
                revised=mean(r['revised_test'][METRIC] for r in rows), delta=mean(r['delta'] for r in rows))


def evaluate(path):
    locked = read(LOCK)
    require(sha256(Path(__file__).read_bytes()).hexdigest()==locked['method'],'Changed method')
    for name,decision in list(locked['current'].items()):
        (X,y,split,_,_),result = source(name,path)
        test = split['test_indices']
        cfg = engine.decode_config(result['config'],engine.get_registry())
        with threadpool_limits(limits=1):
            pred = engine.fit(cfg,X,y,split['dev_indices'],test,scores=True)
        locked['current'][name] = score(y.iloc[test],pred,decision,result['test'][METRIC])
        require(locked['current'][name]['original_test']==result['test'],'Different predictions')
    expected = {r['case']:r['arms']['studio']['test'] for r in read(archive.OUT/'results.json')['rows']}
    for cid,d in list(locked['archive'].items()):
        raw = read(archive.OUT/cid/'test_predictions.json')
        _,y,_,test,*_ = archive.partitions(d['dataset'],d['seed'])
        require(raw['indices']==test.tolist() and raw['labels']==y.iloc[test].tolist(), 'Test order')
        locked['archive'][cid] = score(raw['labels'],np.array(raw['refit'][d['winner']]),d,expected[cid])
    a,b = (stats(locked[k].values()) for k in ('current','archive'))
    locked.update(current_stats=a, archive_stats=b, passed=a['delta']>0 and not a['losses']
                  and b['delta']>0 and b['wins']>b['losses'])
    write_json_atomic(DEST,locked)
    print(a,b,locked['passed'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('lock','score'))
    parser.add_argument('--phoneme',type=Path)
    args=parser.parse_args()
    (lock if args.mode=='lock' else evaluate)(args.phoneme)
