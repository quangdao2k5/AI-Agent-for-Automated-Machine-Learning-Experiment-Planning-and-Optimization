"""Frozen paired test of feedback-guided search with a protected pre-trial nomination."""
import argparse
import fcntl
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

import numpy as np
from sklearn.metrics import f1_score

from scripts import nominated_finalist_data as data
from scripts import nominated_finalist_planner as planner
from scripts import study_direct_feedback as base
from scripts.grounded_runtime.budget import amount,spend

OUT=data.OUT
ARMS=('blind','feedback')
TURNS=(8,12,16,20)
STAGE=base.transport.STAGES[0]


def case_spec(name,seed):
    X,y,parts,folds=data.partitions(name,seed)
    train=parts['search']
    meta=base.source.make_dataset_summary(name,X.iloc[train],y.iloc[train],list(X.columns),[])
    profile=dict(n_features=X.shape[1],has_categorical=False,missing_fraction=0.,
                 minority_fraction=float(y.iloc[train].value_counts(normalize=True).min()))
    group=base.studio.group_key(base.studio.data_profile(profile),base.OBJECTIVE,0.)
    profile.update(train_rows=len(train),positive_fraction=float(y.iloc[train].mean()))
    actions=planner.catalogue(name,seed,meta)
    base.require(min(len(t) for f in folds for t,_ in f)>=31,'Ineligible KNN configuration')
    return dict(id=f'{name}_{seed}',name=name,seed=seed,profile=profile,group=group,
                cap_usd=base.studio.POLICY['groups'][group]['cap_usd'],actions=actions,
                splits=base.split_fingerprint(parts),folds=base.split_fingerprint(folds),
                rows={k:len(v) for k,v in parts.items()})


def freeze():
    files=[Path(__file__),Path(data.__file__),Path(planner.__file__),Path(planner.previous.__file__),
           Path(base.source.__file__),Path(base.studio.__file__),Path(base.transport.__file__),
           base.ROOT/'scripts/selection_v2/client.py',base.ROOT/'scripts/selection_v2/guard.py',
           base.ROOT/'configs/experiment_space.json',base.ROOT/'configs/grounded_cost_policy_v4.json',
           *sorted((OUT/'sources').glob('*'))]
    cases=[case_spec(n,s) for n in data.SOURCES for s in data.SEEDS]
    for name in data.SOURCES:
        X,_,_,_=data.dataset(name)
        all_test=np.concatenate([data.partitions(name,s)[2]['test'] for s in data.SEEDS])
        base.require(sorted(all_test)==list(range(len(X))),'Outer tests must be disjoint and exhaustive')
    base.lock(OUT/'protocol.json',dict(cases=cases,model=base.studio.POLICY['model'],arms=list(ARMS),
        date='2026-12-10',budget='Existing v4 case cap per arm, four calls, at most one attempt per stage.',
        primary='Mean paired test macro-F1, equal dataset/seed weights. Require >=0.002, positives on >=2 of 3 datasets, more wins than losses and all 72 accepted decisions; failing results remain in the cohort.',
        design='8 common warmups + 4 rounds of 4 chosen by same GPT. Both choose same menu/schema. Only previous measured CV, recalls and forecast outcome differ; blind sees its own prior decisions.',
        finalist='After trial 20 nominate one untried challenger and cutoff before observing its score. Compare CV leader and nominee at their own CV cutoffs, plus nominee at its proposed cutoff, using separate judging rows. Strict improvement only; keep leader on ties. Same rule for both.',
        test='All 18 selections/checkpoints fixed before scoring. Refit on search plus judge rows. Test each row exactly once per dataset/arm. Macro-F1 by fold, secondary pooled confusion and CV-only comparator.',
        data='Climate uses one entire ensemble per test fold, IDs excluded. Other datasets use fixed grouped stratified outer three folds. Identical feature rows stay together. MiniBooNE sampled 2500 rows without using labels, seed 741.',
        sources=data.SOURCES,src=base.source_sha256(),versions={p:base.source.version(p) for p in ('numpy','scipy','pandas','scikit-learn','openai','tiktoken')},
        files={str(p.relative_to(base.ROOT)):base.sha(p) for p in files}))


def frozen():
    p=base.read(OUT/'protocol.json')
    base.verify_hashes(base.ROOT,p['files'])
    base.require(p['src']==base.source_sha256() and all(base.source.version(k)==v for k,v in p['versions'].items()),'Runtime changed')
    return p


def bundle(c):
    X,y,parts,folds=data.partitions(c['name'],c['seed'])
    base.require(base.split_fingerprint(parts)==c['splits'] and base.split_fingerprint(folds)==c['folds'],'Split drift')
    return X,y,parts,folds


def choose_finalists(leader,nominee,proposed,points,predict,labels):
    choices=[]
    for aid,cutoff in [(leader,points[leader]['cutoff']), (nominee,points[nominee]['cutoff']), (nominee,proposed)]:
        if any(r['id']==aid and r['cutoff']==cutoff for r in choices):
            continue
        score=float(f1_score(labels,predict(aid)>=cutoff,average='macro'))
        choices.append(dict(id=aid,cutoff=cutoff,judge=score))
    return choices,max(choices,key=lambda r:r['judge'])


def run_case(c,phase):
    folder=OUT/c['id']
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.worker.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        search(c,phase,folder)


def search(c,phase,folder):
    X,y,parts,folds=bundle(c)
    tr,judge=parts['search'],parts['judge']
    train,labels=X.iloc[tr].reset_index(drop=True),y.iloc[tr].reset_index(drop=True)
    actions={a['id']:a for a in c['actions']}
    audit=phase=='seal'
    def point(aid):
        path=folder/'cv'/f'{aid}.json'
        if not path.exists():
            base.require(not audit,'Missing CV evidence')
            base.lock(path,base.studio.choose_point(base.studio.curve(actions[aid],train,labels,folds),base.OBJECTIVE))
        return base.read(path)
    initial={a:point(a) for a in list(actions)[:8]}
    if phase=='warmup':
        print(c['id'],phase,flush=True)
        return
    predictions={}
    def predict(aid):
        if aid not in predictions:
            config=base.decode_config(actions[aid]['config'],base.get_registry())
            predictions[aid]=base.studio.fit(config,X,y,tr,judge,scores=True)
        return predictions[aid]
    for arm in ARMS:
        measured=initial.copy()
        last=None
        trace=[]
        ledger=[]
        for turn in TURNS:
            allowed=planner.previous.candidates(actions,measured)
            msgs,schema,status=planner.request(actions,measured,c['profile'],last,arm=='feedback')
            def check(raw):
                return planner.validate(raw,allowed,measured,status)
            remaining=amount(c['cap_usd'])-spend(ledger)
            directory=folder/arm/f'after_{turn:02}'
            directory.mkdir(exist_ok=True,parents=True)
            cfg=dict(model=base.studio.POLICY['model'],profile=base.studio.POLICY['input_profile'],
                     output_tokens=1250,attempts_per_stage=1)
            event=base.transport.decide(cfg,dict(c,cap_usd=float(remaining)),directory,STAGE,
                                         msgs,schema,check,None,audit)
            rows=base.read_rows(directory/f'{STAGE}.jsonl')
            ledger.extend(rows)
            base.require(len(rows)==1 and rows[0]['status']=='response','Provider receipt unresolved; stop and inspect')
            last=event['accepted']
            valid=last is not None
            if not valid:
                # Prespecified common fallback; the study eligibility check will fail.
                batch=allowed[:4]
                last=dict(batch=batch,probe=batch[0],cutoff=.50,basis=next(iter(measured)),reason='Fallback',
                          expected_min_score=0.,previous_result=status)
            for aid in last['batch']:
                measured[aid]=point(aid)
            trace.append(dict(turn=turn,valid=valid,plan=last,measured_cv=measured[last['probe']]['values']['macro_f1']))
        leader=max(measured,key=lambda a:measured[a]['values']['macro_f1'])
        choices,best=choose_finalists(leader,last['probe'],last['cutoff'],measured,predict,y.iloc[judge])
        base.require(len(measured)==24 and spend(ledger)<=amount(c['cap_usd']),'Trial count or cap exceeded')
        base.lock(folder/arm/'selection.json',dict(trials=list(measured),trace=trace,choices=choices,
                  cv_leader=choices[0],winner=best,usage=float(spend(ledger,False)),charged=float(spend(ledger))))
    base.lock(folder/'judge_predictions.json',dict(rows=judge.tolist(),y=y.iloc[judge].tolist(),scores={a:p.tolist() for a,p in predictions.items()}))
    print(c['id'],phase,flush=True)


def seal(p):
    files=[f for c in p['cases'] for f in (OUT/c['id']).rglob('*') if f.suffix in {'.json','.jsonl'} and f.name!='test_predictions.json']
    base.require(all((OUT/c['id']/arm/'selection.json') in files for c in p['cases'] for arm in ARMS),'Missing selections')
    base.lock(OUT/'selection_lock.json',dict(protocol=base.sha(OUT/'protocol.json'),files={str(f.relative_to(OUT)):base.sha(f) for f in files}))


def score(p):
    seal_record=base.read(OUT/'selection_lock.json')
    base.require(base.sha(OUT/'protocol.json')==seal_record['protocol'],'Protocol changed')
    base.verify_hashes(OUT,seal_record['files'])
    rows=[]
    for c in p['cases']:
        X,y,parts,_=bundle(c)
        dev=np.sort(np.r_[parts['search'],parts['judge']])
        test=parts['test']
        actions={a['id']:a for a in c['actions']}
        prob={}
        def evaluate(choice):
            aid=choice['id']
            if aid not in prob:
                cfg=base.decode_config(actions[aid]['config'],base.get_registry())
                prob[aid]=base.studio.fit(cfg,X,y,dev,test,scores=True)
            return float(f1_score(y.iloc[test],prob[aid]>=choice['cutoff'],average='macro'))
        methods={}
        for arm in ARMS:
            record=base.read(OUT/c['id']/arm/'selection.json')
            methods[arm]=dict(test=evaluate(record['winner']),cv_only=evaluate(record['cv_leader']),
                              winner=record['winner'],usage=record['usage'],charged=record['charged'],
                              accepted=sum(t['valid'] for t in record['trace']))
        lr=evaluate(dict(id='initial_lr',cutoff=.50))
        base.lock(OUT/c['id']/'test_predictions.json',dict(indices=test.tolist(),labels=y.iloc[test].tolist(),probabilities={a:v.tolist() for a,v in prob.items()}))
        rows.append(dict(case=c['id'],dataset=c['name'],lr=lr,arms=methods))
    deltas=[r['arms']['feedback']['test']-r['arms']['blind']['test'] for r in rows]
    means={n:{a:mean(r['arms'][a]['test'] for r in rows if r['dataset']==n) for a in ARMS} for n in data.SOURCES}
    pos=sum(m['feedback']>m['blind']+1e-12 for m in means.values())
    wins=sum(d>1e-12 for d in deltas)
    losses=sum(d< -1e-12 for d in deltas)
    accepted=sum(a['accepted'] for r in rows for a in r['arms'].values())
    summary=dict(mean_delta=mean(deltas),means=means,wins=wins,ties=len(rows)-wins-losses,losses=losses,positive_datasets=pos,
                 accepted=accepted,usage=sum(a['usage'] for r in rows for a in r['arms'].values()),
                 charged=sum(a['charged'] for r in rows for a in r['arms'].values()),
                 gate=accepted==72 and mean(deltas)>=.002 and pos>=2 and wins>losses)
    base.lock(OUT/'results.json',dict(rows=rows,summary=summary,selection_sha=base.sha(OUT/'selection_lock.json')))
    print(summary,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['freeze','warmup','search','seal','score'])
    parser.add_argument('--case')
    args=parser.parse_args()
    if args.phase=='freeze':
        freeze()
    else:
        p=frozen()
        if args.phase=='score':
            score(p)
        else:
            cases=p['cases']
            if args.case:
                base.require(args.phase in ('warmup','search'),'Unsupported subset')
                cases=[c for c in cases if c['id']==args.case]
                base.require(len(cases)==1,'Unknown case')
            if args.phase in ('warmup','search'):
                base.require(not (OUT/'selection_lock.json').exists(),'Already locked')
            with ProcessPoolExecutor(max_workers=min(len(cases),3)) as pool:
                jobs=[pool.submit(run_case,c,args.phase) for c in cases]
                for job in jobs:
                    job.result()
            if args.phase=='seal':
                seal(p)
