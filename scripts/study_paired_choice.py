"""Precommit all splits, search without test access, seal choices and evaluate once."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
from pathlib import Path
from statistics import mean
from unittest.mock import patch

import numpy as np
from sklearn.metrics import f1_score

from scripts import paired_choice_cache as cache
from scripts import feedback_pair_choice as agent
from scripts import study_feedback_portfolio as previous
from scripts.grounded_suite import read,require,sha
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from scripts.feedback_threshold_guard import lock
from scripts.verify_published_targets import split_fingerprint
from scripts.attainable_target_gate import verify_hashes

data=cache.data
pool=agent.pool
old=previous.old
OUT=data.OUT
ROOT=previous.ROOT
ARMS=previous.ARMS
STAGES=previous.STAGES
MODEL=previous.MODEL
PROFILE=previous.PROFILE
EPS=1e-12
OUTPUT=2400


def freeze():
    require(not (OUT/'protocol.json').exists() and not list(OUT.glob('*/*/*.jsonl')),'Already started')
    previous.frozen()
    cases=[data.case(n,s) for n in data.SOURCES for s in data.legacy.SEEDS]
    for name in data.SOURCES:
        ids=np.concatenate([data.partitions(name,s)[3] for s in data.legacy.SEEDS])
        require(sorted(ids)==list(range(len(data.load(name)[0]))),'Outer split error')
    files=[Path(__file__),*[Path(m.__file__) for m in (cache,data,agent,pool,previous,pool.direct)],
           previous.OUT/'results.json',previous.MODEL_PATH,ROOT/'artifacts/feedback_portfolio_development/pairs.json',
           ROOT/'scripts/paired_choice_screen.py',*sorted((OUT/'sources').glob('*')),
           *sorted(OUT.glob('*/oof/*.npy'))]
    lock(OUT/'protocol.json',dict(date='2026-12-12',cases=cases,arms=list(ARMS),
        sources={k:dict(url='https://archive.ics.uci.edu/static/public/'+v[0]+'.zip',label=v[1],rows=v[2])
                 for k,v in data.SOURCES.items()},model=MODEL,profile=PROFILE,
        design='24 trials, eight warmups shared. Then two batches of eight, followed by a final decision. '
               'All three arms receive 2400 output tokens and one retry only on invalid output. No resampling accepted decisions. '
               '079 uses its original scoring, search and full refit. Both new agents choose four families twice and '
               'one of 36 singles/pairs. Same automatic CV tuning per family and same OOF cutoff. '
               'Only the feedback arm sees validation evidence. Each selected member averages a full refit and '
               'the mean prediction from nine inner-fold fits equally. Pair weights equal. No test labels in selection.',
        endpoint='Equal mean of three disjoint outer fold macro-F1 scores per dataset, then equal dataset weights. '
                 'Success requires both contrasts >=0.002, positive on >=5/8 datasets, more paired wins than losses, '
                 '72 sessions completed within v4 caps. No post-hoc exclusions. Ties within 1e-12.',
        controls='For both new schedules also evaluate: full refit without bagging, automatic single CV winner '
                 'with and without bagging, the best CV alternative with bagging, and the final family code '
                 'of the other arm applied to this schedule. Report sensitivity to omitting one dataset at a time.',
        max_usd=round(sum(c['cap']*3 for c in cases),6),
        files={str(f.relative_to(ROOT)):sha(f) for f in files}))
    print(sha(OUT/'protocol.json'),len(cases))


def frozen():
    previous.frozen()
    p=read(OUT/'protocol.json')
    verify_hashes(ROOT,p['files'])
    require(p['model']==MODEL and p['profile']==PROFILE,'Unexpected model')
    return p


def search(case,audit):
    folder=OUT/case['id']
    with (folder/'.worker.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(case,audit,folder)


def run(case,audit,folder):
    _,_,dev,test,_,labels,folds=data.partitions(case['dataset'],case['seed'])
    require(split_fingerprint([dev,test,folds])==case['split'],'Different split')
    actions={a['id']:a for a in case['actions']}
    predictions,curves={},{}
    def curve(key):
        if key not in curves:
            predictions[key]=cache.predictions(case,actions[key],audit)
            curves[key]=pool.curve(labels,predictions[key])
        return curves[key]
    def measure(key):
        return old.studio.choose_point(curve(key),data.legacy.OBJECTIVE)

    # The identical transport policy also wraps the archived 079 algorithm.
    original=old.archived.decide
    def transport(config,*args):
        return original(dict(config,output_tokens=OUTPUT,attempts_per_stage=2),*args)
    records={}
    for arm in ARMS:
        target=folder/arm
        target.mkdir(exist_ok=True)
        if arm=='studio':
            with patch.dict(old.studio.POLICY,model=MODEL,input_profile=PROFILE),patch.object(old.archived,'decide',transport):
                r=old.evaluate_arm(case,'feedback',target,curve,audit)
            require(r['stop']=='complete','Incomplete Studio')
            r['selected']=dict(members=[r['winner']],cutoff=r['product_cutoff'])
        else:
            def decide(count,messages,schema):
                event=transport(dict(model=MODEL,profile=PROFILE),dict(id=case['id'],cap_usd=case['cap']),
                    target,STAGES[count//8-1],messages,schema,lambda raw:pool.validate(raw,schema),None,audit)
                require(event['accepted'] is not None,'Incomplete decision')
                return event['accepted']
            r=agent.plan(actions,case['profile'],measure,predictions,labels,arm=='feedback',decide)
            keys=r['alternatives']
            value=lambda k:keys[k]['values']['macro_f1']
            r['auto']=keys[max(keys,key=value)]
            r['single']=keys[max((k for k in keys if len(k)==1),key=value)]
        require(len(set(r['trial_ids']))==len(r['trial_ids'])==24,'Invalid trial count')
        receipts=[rec for stage in STAGES for rec in read_rows(target/(stage+'.jsonl'))]
        require(3<=len(receipts)<=6 and all(rec['status']=='response' and not rec.get('budget_anomaly')
                for rec in receipts) and float(spend(receipts))<=case['cap'],'Invalid costs')
        r.update(usage=float(spend(receipts,False)),charged=float(spend(receipts)))
        records[arm]=r
        print(case['id'],arm,'replay' if audit else 'search',flush=True)
    for arm,r in records.items():
        if arm!='studio':
            other=records['feedback' if arm=='blind' else 'blind']
            r['crossed']=r['alternatives'][other['trace'][-1]['plan']['choice']]
        path=folder/arm/'selection.json'
        require(not audit or path.exists(),'Missing record')
        lock(path,r)


def seal(p):
    files=sorted(f for c in p['cases'] for f in (OUT/c['id']).rglob('*')
                 if f.suffix in {'.json','.jsonl','.npy'} and f.name!='test_predictions.json')
    lock(OUT/'selection_lock.json',dict(protocol=sha(OUT/'protocol.json'),
        files={str(f.relative_to(OUT)):sha(f) for f in files}))


def evaluate(case):
    folder=OUT/case['id']
    X,y,dev,test,_,_,folds=data.partitions(case['dataset'],case['seed'])
    require(case['split']==split_fingerprint([dev,test,folds]),'Invalid split')
    actions={a['id']:a for a in case['actions']}
    full,bag={},{}
    def metric(chosen,combine):
        for key in chosen['members']:
            cfg=old.decode_config(actions[key]['config'],old.get_registry())
            if key not in full:
                full[key]=old.studio.fit(cfg,X,y,dev,test,scores=True)
            if combine and key not in bag:
                bag[key]=np.mean([old.studio.fit(cfg,X,y,dev[tr],test,scores=True) for repeat in folds for tr,_ in repeat],axis=0)
        values=pool.average(chosen['members'],full)
        if combine:
            values=(values+pool.average(chosen['members'],bag))*.5
        require(np.isfinite(values).all(),'Non-finite test predictions')
        return float(f1_score(y.iloc[test],values>=chosen['cutoff'],average='macro'))
    scores={}
    for arm in ARMS:
        r=read(folder/arm/'selection.json')
        scores[arm]=dict(test=metric(r['selected'],arm!='studio'),usage=r['usage'],charged=r['charged'])
        if arm!='studio':
            scores[arm].update(refit=metric(r['selected'],False),single_refit=metric(r['single'],False),
                               **{key:metric(r[key],True) for key in ('single','auto','crossed')})
    lock(folder/'test_predictions.json',dict(indices=test.tolist(),labels=y.iloc[test].tolist(),
         refit={k:v.tolist() for k,v in full.items()},fold_mean={k:v.tolist() for k,v in bag.items()}))
    return dict(case=case['id'],dataset=case['dataset'],arms=scores)


def contrast(rows,arm,key='test',ref='test'):
    diffs=[r['arms']['feedback'][ref]-r['arms'][arm][key] for r in rows]
    by_data={n:mean(d for r,d in zip(rows,diffs,strict=True) if r['dataset']==n) for n in data.SOURCES}
    pos=sum(d>EPS for d in by_data.values())
    wins=sum(d>EPS for d in diffs)
    losses=sum(d< -EPS for d in diffs)
    delta=mean(by_data.values())
    return dict(delta=delta,positive=pos,by_dataset=by_data,wins=wins,ties=len(rows)-wins-losses,losses=losses,
                passed=delta>=.002 and pos>=5 and wins>losses)


def score(p):
    seal_record=read(OUT/'selection_lock.json')
    require(seal_record['protocol']==sha(OUT/'protocol.json'),'Different protocol')
    verify_hashes(OUT,seal_record['files'])
    with ProcessPoolExecutor(max_workers=5) as executor:
        rows=list(executor.map(evaluate,p['cases']))
    require(len(rows)==24,'Incomplete set')
    summary={arm:{k:mean(r['arms'][arm][k] for r in rows) for k in rows[0]['arms'][arm]} for arm in ARMS}
    comparisons={arm:contrast(rows,arm) for arm in ('blind','studio')}
    lock(OUT/'results.json',dict(summary=summary,rows=rows,comparisons=comparisons,
        passed=all(v['passed'] for v in comparisons.values()),selection_sha=sha(OUT/'selection_lock.json')))
    print(summary,comparisons)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['freeze','search','seal','score'])
    args=parser.parse_args()
    if args.phase=='freeze':
        freeze()
    elif args.phase=='score':
        score(frozen())
    else:
        p=frozen()
        require(args.phase=='seal' or not (OUT/'selection_lock.json').exists(),'Already sealed')
        with ProcessPoolExecutor(max_workers=6) as executor:
            jobs=[executor.submit(search,c,args.phase=='seal') for c in p['cases']]
            for job in jobs:
                job.result()
        if args.phase=='seal':
            seal(p)
