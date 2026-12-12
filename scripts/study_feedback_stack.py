"""Prospective stacking experiment. Use frozen 079 and six-arm comparison infrastructure."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean
from unittest.mock import patch
import fcntl

import numpy as np
from scipy.special import expit
from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits

from scripts import study_weighted_feedback as base
from scripts import feedback_stack as agent
from scripts import stack_confirmation_data as data
from scripts.grounded_suite import read, require, sha
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from scripts.feedback_threshold_guard import lock
from scripts.verify_published_targets import split_fingerprint
from scripts.attainable_target_gate import verify_hashes

ROOT,OUT=data.ROOT,data.OUT
old,pool=base.old,base.pool
LLM,ARMS,STAGES=base.LLM,base.ARMS,base.STAGES
MODEL,PROFILE=base.MODEL,base.PROFILE
EPS=1e-12


def freeze():
    require(not (OUT/'protocol.json').exists() and not list(OUT.glob('*/*/*.jsonl')),'Study already started')
    base.frozen()
    cases=[data.case(n,s) for n in data.SOURCES for s in data.legacy.SEEDS]
    for name in data.SOURCES:
        ids=np.concatenate([data.partitions(name,s)[3] for s in data.legacy.SEEDS])
        require(sorted(ids)==list(range(len(data.load(name)[0]))),'Invalid outer test')
    files=[Path(__file__),*[Path(m.__file__) for m in (data,agent,agent.batch,pool,base)],
           ROOT/'scripts/screen_feedback_stack.py',ROOT/'artifacts/feedback_stack_development/screen.json',
           base.OUT/'results.json',base.OUT/'audit.json',*sorted((OUT/'sources').glob('*'))]
    lock(OUT/'protocol.json',dict(date='2026-12-12',cases=cases,arms=list(ARMS),model=MODEL,profile=PROFILE,
        sources={n:dict(url=f'https://media.githubusercontent.com/media/EpistasisLab/pmlb/master/datasets/{n}/{n}.tsv.gz'
                    if n in data.POSITIVE else 'sklearn.datasets',rows=count,positive=data.POSITIVE.get(n,1))
                    for n,count in data.SOURCES.items()},seed=data.SEED,
        endpoint='Mean test macro-F1 across three grouped disjoint outer folds then equal task means. '
                 'Success requires gains >=0.002 versus both blind and Studio, more paired wins than losses, '
                 'positive on >=8/12 datasets for each comparison, 36 complete matched sets under all caps. '
                 'No exclusions. Report PMLB and generated subsets, leave-one-task-out sensitivity and controls. '
                 'Ties within 1e-12. Candidate unchanged after opening test scores.',
        design='All arms share 40 legal configurations, 8 initial trials, 24 trials in total and 3x3 OOF. '
               '079, rule, random, TPE use historical planners with single refit. Both new agents choose four families '
               'twice. Only feedback sees measurements and derived ranks. Final four families, all their tested '
               'variants enter logistic regression C=10 on mean OOF columns. Cutoff expit(0.5 logit(dev prevalence)). '
               'No test data for search, combination or threshold. Refit members once on development. '
               'Controls on each schedule: single CV winner, same stack with top four CV families, swap final '
               'family codes on two fixed schedules. A family always has at least one tested warmup.',
        transport='Two decisions per stack. Three for Studio. 2400 output tokens, up to 2 attempts on invalid output. '
                  'One retry on a timeout without any decision, unchanged prompt, full hold included. No accepted '
                  'decision may be repeated. Unknown receipts other than timeouts stop the run.',
        max_usd=round(sum(c['cap']*3 for c in cases),6),
        files={str(f.relative_to(ROOT)):sha(f) for f in files}))


def frozen():
    base.frozen()
    p=read(OUT/'protocol.json')
    verify_hashes(ROOT,p['files'])
    require(p['model']==MODEL and p['profile']==PROFILE,'Changed model')
    return p


def holds(folder):
    return [r for f in (folder/'timeouts').glob('*.jsonl') for r in read_rows(f)]


def run(case,audit):
    folder=OUT/case['id']
    (folder/'oof').mkdir(parents=True,exist_ok=True)
    with (folder/'.worker.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        search(case,folder,audit)


def search(case,folder,audit):
    _,_,dev,test,train,labels,folds=data.partitions(case['dataset'],case['seed'])
    require(split_fingerprint([dev,test,folds])==case['split'],'Different split')
    actions={a['id']:a for a in case['actions']}
    curves={}
    def curve(key):
        if key not in curves:
            file=folder/'oof'/(key+'.npy')
            if not file.exists():
                require(not audit,'Missing OOF prediction')
                scores=pool.crossfit(actions[key],train,labels,folds)
                tmp=file.with_suffix('.tmp.npy')
                np.save(tmp,scores,allow_pickle=False)
                tmp.replace(file)
            values=np.load(file,allow_pickle=False)
            require(values.shape==(3,len(labels)) and np.isfinite(values).all(),'Invalid OOF data')
            curves[key]=pool.curve(labels,values)
        return curves[key]
    def measure(key):
        return old.studio.choose_point(curve(key),data.legacy.OBJECTIVE)

    original=old.archived.decide
    def transport(cfg,spec,target,stage,messages,schema,*args):
        archive=target/'timeouts'
        file=stage+'.json'
        ledger=stage+'.jsonl'
        def submit():
            repeat=(archive/file).exists()
            if repeat:
                prior_event=read(archive/file)
                require(prior_event['messages']==messages and prior_event['schema']==schema,'Retry differs')
            return original(dict(cfg,output_tokens=2400,attempts_per_stage=1 if repeat else 2),
                            dict(spec,cap_usd=spec['cap_usd']-float(spend(holds(target)))),
                            target,stage,messages,schema,*args)
        event=submit()
        if event['accepted'] is None and not audit and not (archive/file).exists():
            rows=read_rows(target/ledger)
            err=target/'last_api_error.json'
            require(len(rows)==1 and rows[0]['status']=='unknown' and err.exists()
                    and read(err)['type']=='APITimeoutError','Stop on unresolved request')
            archive.mkdir(exist_ok=True)
            err.rename(archive/(stage+'_error.json'))
            for name in (file,ledger):
                (target/name).rename(archive/name)
            event=submit()
        require(event['accepted'] is not None,'Missing decision')
        return event

    records={}
    for arm in ARMS:
        target=folder/arm
        target.mkdir(exist_ok=True)
        if arm in ('feedback','blind'):
            def decide(count,messages,schema):
                event=transport(dict(model=MODEL,profile=PROFILE),dict(id=case['id'],cap_usd=case['cap']),
                    target,STAGES[count//8-1],messages,schema,lambda raw:pool.validate(raw,schema),None,audit)
                return event['accepted']
            record=agent.plan(actions,case['profile'],measure,arm=='feedback',decide)
        else:
            with patch.dict(old.studio.POLICY,model=MODEL,input_profile=PROFILE),patch.object(old.archived,'decide',transport):
                record=old.evaluate_arm(case,'feedback' if arm=='studio' else arm,target,curve,audit)
            require(record['stop']=='complete','Incomplete schedule')
            record['selected']=dict(members=[record['winner']],cutoff=record['product_cutoff'])
        require(len(set(record['trial_ids']))==len(record['trial_ids'])==24,'Incomplete trial count')
        receipts=[rec for stage in STAGES for rec in read_rows(target/(stage+'.jsonl'))]
        required={'studio':3,'blind':2,'feedback':2}.get(arm,0)
        require(required<=len(receipts)<=2*required and all(r['status']=='response'
                and not r.get('budget_anomaly') for r in receipts),'Receipt error')
        record.update(usage=float(spend(receipts,False)),charged=float(spend(receipts+holds(target))))
        require(record['charged']<=case['cap'],'Case exceeded cap')
        records[arm]=record
    for arm,r in records.items():
        ids=r['trial_ids']
        oof={k:np.load(folder/'oof'/(k+'.npy'),allow_pickle=False) for k in ids}
        def combine(families):
            keys=[k for k in ids if actions[k]['family'] in families]
            require(len(set(families))==4 and {actions[k]['family'] for k in keys}==set(families),'Shortlist')
            with threadpool_limits(limits=1):
                return agent.fit_combiner(keys,oof,labels)
        ranked=pool.top_families(actions,{k:measure(k) for k in ids})
        r['automatic']=combine([actions[k]['family'] for k in ranked[:4]])
        r['single']=dict(members=ranked[:1],cutoff=measure(ranked[0])['cutoff'])
        if arm in ('feedback','blind'):
            opposite=records['blind' if arm=='feedback' else 'feedback']
            r['selected']=combine(r['trace'][-1]['families'])
            r['crossed']=combine(opposite['trace'][-1]['families'])
        path=folder/arm/'selection.json'
        require(not audit or path.exists(),'Missing selection')
        lock(path,r)
    print(case['id'],'sealed' if audit else 'complete',flush=True)


def evaluate(case):
    folder=OUT/case['id']
    X,y,dev,test,_,_,folds=data.partitions(case['dataset'],case['seed'])
    require(case['split']==split_fingerprint([dev,test,folds]),'Invalid split')
    actions={a['id']:a for a in case['actions']}
    full={}
    def metric(chosen):
        for key in chosen['members']:
            if key not in full:
                cfg=old.decode_config(actions[key]['config'],old.get_registry())
                full[key]=old.studio.fit(cfg,X,y,dev,test,scores=True)
        columns=np.column_stack([full[k] for k in chosen['members']])
        values=expit(columns@chosen['coef']+chosen['intercept']) if 'coef' in chosen else columns[:,0]
        require(np.isfinite(values).all(),'Non-finite predictions')
        return float(f1_score(y.iloc[test],values>=chosen['cutoff'],average='macro'))
    scores={}
    for arm in ARMS:
        r=read(folder/arm/'selection.json')
        scores[arm]=dict(test=metric(r['selected']),usage=r['usage'],charged=r['charged'],
                         **{k:metric(r[k]) for k in ('automatic','single','crossed') if k in r})
    lock(folder/'test_predictions.json',dict(indices=test.tolist(),labels=y.iloc[test].tolist(),
         refit={k:v.tolist() for k,v in full.items()}))
    return dict(case=case['id'],dataset=case['dataset'],arms=scores)


def score(p):
    seal=read(OUT/'selection_lock.json')
    require(seal['protocol']==sha(OUT/'protocol.json'),'Lock mismatch')
    verify_hashes(OUT,seal['files'])
    with ProcessPoolExecutor(max_workers=5) as executor:
        rows=list(executor.map(evaluate,p['cases']))
    require(len(rows)==36,'Wrong number of cases')
    summary={a:{k:mean(r['arms'][a][k] for r in rows) for k in rows[0]['arms'][a]} for a in ARMS}
    contrasts={}
    for a in ('blind','studio'):
        diffs=[r['arms']['feedback']['test']-r['arms'][a]['test'] for r in rows]
        by={n:mean(d for d,r in zip(diffs,rows,strict=True) if r['dataset']==n) for n in data.SOURCES}
        wins,losses=sum(d>EPS for d in diffs),sum(d< -EPS for d in diffs)
        pos=sum(v>EPS for v in by.values())
        contrasts[a]=dict(delta=mean(by.values()),by_dataset=by,positive=pos,wins=wins,ties=len(rows)-wins-losses,
                          losses=losses,passed=mean(by.values())>=.002 and wins>losses and pos>=8)
    lock(OUT/'results.json',dict(rows=rows,summary=summary,comparisons=contrasts,
         passed=all(v['passed'] for v in contrasts.values()),selection_sha=sha(OUT/'selection_lock.json')))
    print(summary,contrasts)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('phase',choices=['freeze','search','seal','score'])
    args=cli.parse_args()
    if args.phase=='freeze':
        freeze()
    elif args.phase=='score':
        score(frozen())
    else:
        p=frozen()
        require(args.phase=='seal' or not (OUT/'selection_lock.json').exists(),'Already sealed')
        with ProcessPoolExecutor(max_workers=4) as executor:
            jobs=[executor.submit(run,c,args.phase=='seal') for c in p['cases']]
            for job in jobs:
                job.result()
        if args.phase=='seal':
            files=sorted(f for c in p['cases'] for f in (OUT/c['id']).rglob('*')
                         if f.suffix in {'.json','.jsonl','.npy'} and f.name!='test_predictions.json')
            lock(OUT/'selection_lock.json',dict(protocol=sha(OUT/'protocol.json'),
                 files={str(f.relative_to(OUT)):sha(f) for f in files}))
