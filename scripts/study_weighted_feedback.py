"""Locked weighted-ensemble study with five contemporaneous comparators."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
from pathlib import Path
from statistics import mean
from unittest.mock import patch

import numpy as np
from sklearn.metrics import f1_score

from scripts import weighted_data as data
from scripts import feedback_weighted as agent
from scripts import study_paired_choice as prior
from scripts.grounded_suite import read, require, sha
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from scripts.feedback_threshold_guard import lock
from scripts.verify_published_targets import split_fingerprint
from scripts.attainable_target_gate import verify_hashes

ROOT,OUT=data.ROOT,data.OUT
old,pool=prior.old,agent.pool
STAGES=prior.STAGES
MODEL,PROFILE=prior.MODEL,prior.PROFILE
LLM=('studio','feedback','blind')
ARMS=LLM+('rule','random','tpe')
EPS=1e-12


def freeze():
    require(not (OUT/'protocol.json').exists() and not list(OUT.glob('*/*/*.jsonl')),'Study already started')
    prior.frozen()
    cases=[data.case(n,s) for n in data.SOURCES for s in data.legacy.SEEDS]
    for name in data.SOURCES:
        ids=np.concatenate([data.partitions(name,s)[3] for s in data.legacy.SEEDS])
        require(sorted(ids)==list(range(len(data.load(name)[0]))),'Invalid outer test')
    files=[Path(__file__),*[Path(m.__file__) for m in (data,agent,agent.batch,pool,prior)],
           ROOT/'scripts/screen_adaptive_blend.py',ROOT/'artifacts/feedback_portfolio_development/adaptive.json',
           prior.OUT/'results.json',prior.OUT/'audit.json',prior.previous.MODEL_PATH,*sorted((OUT/'sources').glob('*'))]
    lock(OUT/'protocol.json',dict(date='2026-12-12',cases=cases,arms=list(ARMS),model=MODEL,profile=PROFILE,
        sources={n:dict(url=f'https://media.githubusercontent.com/media/EpistasisLab/pmlb/master/datasets/{n}/{n}.tsv.gz',
                        rows=count,drop=data.DROP.get(n,[])) for n,count in data.SOURCES.items()},
        endpoint='Mean test macro-F1 across three grouped disjoint outer folds then equal task means. '
                 'Success requires gains >=0.002 versus both blind and Studio, more paired wins than losses, '
                 'positive on >=8/12 datasets for each comparison, 36 complete matched sets under all caps. '
                 'No exclusions. Ties within 1e-12. Leave one dataset out and vary automatic selector as diagnostics.',
        design='All arms share 40 legal configurations, 8 initial trials and 24 trials in total. Same 3x3 OOF. '
               '079, rule, random, TPE: historical planners with single refit. Agent arms select four families '
               'twice then an anchor. Only measured results and derived ranks are hidden in blind. '
               'Eight refits. One CV winner per family, scores and cutoffs weighted by exp((cv-best)/0.025) '
               'plus 2 votes for nominee. No tuning on the 12 evaluation tasks. '
               'Controls: single, automatic CV anchor, no anchor, swap GPT anchor on both fixed schedules. '
               'All CPU baselines and 079 also receive the automatic weighted readout for comparison.',
        transport='Each LLM gets 3 decisions with 2400 output tokens, up to 2 attempts on invalid output. '
                  'For an API timeout without any decision, keep the full hold and retry once on the identical prompt. '
                  'Other unknown receipts stop the run. No replays of valid decisions.',
        max_usd=round(sum(c['cap']*3 for c in cases),6),
        files={str(f.relative_to(ROOT)):sha(f) for f in files}))
    print('frozen',sha(OUT/'protocol.json'),len(cases))


def frozen():
    prior.frozen()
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
            record['selected']=dict(members=[record['winner']],weights=[1.],cutoff=record['product_cutoff'])
            points={k:measure(k) for k in record['trial_ids']}
            codes=pool.family_codes(actions)
            leader=next(c for c,f in codes.items() if f==actions[record['winner']]['family'])
            record['automatic']=agent.blend(actions,points,leader)
        require(len(set(record['trial_ids']))==len(record['trial_ids'])==24,'Incomplete trial count')
        receipts=[rec for stage in STAGES for rec in read_rows(target/(stage+'.jsonl'))]
        require((3<=len(receipts)<=6 if arm in LLM else not receipts) and
                all(r['status']=='response' and not r.get('budget_anomaly') for r in receipts),'Receipt error')
        record.update(usage=float(spend(receipts,False)),charged=float(spend(receipts+holds(target))))
        require(record['charged']<=case['cap'],'Case exceeded cap')
        records[arm]=record
    for arm,r in records.items():
        if arm in ('feedback','blind'):
            opposite=records['blind' if arm=='feedback' else 'feedback']
            r['crossed']=agent.blend(actions,{k:measure(k) for k in r['trial_ids']},opposite['selected']['anchor'])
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
        values=agent.predict(chosen,full)
        require(np.isfinite(values).all(),'Non-finite score')
        return float(f1_score(y.iloc[test],values>=chosen['cutoff'],average='macro'))
    scores={}
    for arm in ARMS:
        r=read(folder/arm/'selection.json')
        scores[arm]=dict(test=metric(r['selected']),usage=r['usage'],charged=r['charged'],
                         **{k:metric(r[k]) for k in ('automatic','single','crossed','unanchored') if k in r})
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
