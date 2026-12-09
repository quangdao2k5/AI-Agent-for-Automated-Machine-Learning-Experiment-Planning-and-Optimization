"""Development gate for direct action selection. Never opens the earlier study test partition."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
from pathlib import Path
from statistics import mean

import numpy as np
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

from scripts import feedback_allocation_study as source
from scripts import feedback_full_session as transport
from scripts import feedback_direct_batch as planner
from scripts import studio_engine as studio
from scripts.attainable_target_gate import verify_hashes
from scripts.feedback_threshold_guard import lock
from scripts.grounded_suite import read, require, sha
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from scripts.studio_comparison_protocol import OBJECTIVE
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits, validate_cv_folds
from src.llm.integrity import decode_config
from src.registry import get_registry
from src.storage import write_json_atomic
from src.versioning import source_sha256

ROOT = studio.ROOT
OUT = ROOT/'artifacts/direct_feedback_development'
NAMES = ('rice','htru2','grid')
SEEDS = (42,137,2026)
ARMS = ('greedy','exploration_rule','blind','feedback')


def development(name, seed):
    X,y,groups,_ = source.load_data(name)
    # Discard the previous study's outer test for this seed. The validation for
    # this experiment is nested inside its remaining development partition.
    dev = create_splits(X,y,groups,seed)['dev_indices']
    X,y,groups = X.iloc[dev].reset_index(drop=True),y.iloc[dev].reset_index(drop=True),groups[dev]
    split = create_splits(X,y,groups,seed+117)
    train = split['dev_indices']
    folds = [split['cv_folds']]
    for repeat in (731,991):
        cv = list(StratifiedGroupKFold(3,shuffle=True,random_state=repeat).split(X.iloc[train],y.iloc[train],groups[train]))
        validate_cv_folds(cv,len(train),y.iloc[train].to_numpy(),groups[train])
        folds.append(cv)
    return X,y,split,folds


def freeze():
    require(not (OUT/'protocol.json').exists(),'Protocol already exists')
    cases=[]
    for name in NAMES:
        for seed in SEEDS:
            X,y,split,folds = development(name,seed)
            idx = split['dev_indices']
            metadata = source.make_dataset_summary(name,X.iloc[idx],y.iloc[idx],list(X.columns),[])
            minority = float(y.iloc[idx].value_counts(normalize=True).min())
            profile = dict(n_features=X.shape[1],minority_fraction=minority,
                           missing_fraction=float(X.iloc[idx].isna().to_numpy().mean()),has_categorical=False)
            group = studio.group_key(studio.data_profile(profile),OBJECTIVE,0.)
            case = dict(id=f'{name}_{seed}',name=name,seed=seed,profile=dict(train_rows=len(idx),**profile),
                        cap_usd=studio.POLICY['groups'][group]['cap_usd'],group=group,
                        actions=source.catalogue(name,seed,metadata), split_hash=split_fingerprint(split), folds_hash=split_fingerprint(folds))
            cases.append(case)
    files=[Path(__file__),Path(planner.__file__),Path(source.__file__),Path(studio.__file__),Path(transport.__file__),
           ROOT/'scripts/studio_feedback.py',ROOT/'scripts/selection_v2/client.py',ROOT/'scripts/selection_v2/guard.py',
           ROOT/'configs/grounded_cost_policy_v4.json',ROOT/'configs/experiment_space.json',
           *[source.BASE/'sources'/f'{n}.zip' for n in NAMES]]
    write_json_atomic(OUT/'protocol.json',dict(cases=cases,arm_names=ARMS,
        goal='Development validation: paired mean feedback minus blind >=0.002, positive means on >=2/3 datasets; all decisions valid. Compare against same-action rule and former greedy scheduler.',
        stop='If gate fails, do not release or collect fresh confirmation data for this version.',
        common='8 shared warm-ups + two choices of 8 distinct untried configurations. Blind and feedback use identical schema, menu and per-case cap. Common cutoff by repeated CV. Mask observations in blind. Lock all winners before any validation scores.',
        validation='Secondary split inside the historical development portion for that seed; these known datasets cannot certify a release.',
        model=studio.POLICY['model'],output_tokens=1200,files={str(p.relative_to(ROOT)):sha(p) for p in files},
        core=source_sha256(),versions={p:source.version(p) for p in ('numpy','scipy','pandas','scikit-learn','openai','tiktoken')}))


def read_protocol():
    p=read(OUT/'protocol.json')
    verify_hashes(ROOT,p['files'])
    require(source_sha256()==p['core'] and all(source.version(k)==v for k,v in p['versions'].items()),'Runtime changed')
    return p


def bundle(case):
    X,y,s,f=development(case['name'],case['seed'])
    require(split_fingerprint(s)==case['split_hash'] and split_fingerprint(f)==case['folds_hash'],'Partition mismatch')
    return X,y,s,f


def run(case, audit=False):
    folder=OUT/case['id']
    X,y,split,folds=bundle(case)
    idx=split['dev_indices']
    train,labels=X.iloc[idx].reset_index(drop=True),y.iloc[idx].reset_index(drop=True)
    actions={a['id']:a for a in case['actions']}
    def point(aid):
        path=folder/'cv'/f'{aid}.json'
        if not path.exists():
            require(not audit,'Missing CV evidence')
            write_json_atomic(path,studio.choose_point(studio.curve(actions[aid],train,labels,folds),OBJECTIVE))
        return read(path)
    for arm in ARMS:
        directory=folder/arm
        directory.mkdir(exist_ok=True,parents=True)
        receipt=directory/'selection.json'
        measured={a:point(a) for a in list(actions)[:8]}
        previous=None
        outcomes=[]
        for turn in (8,16):
            allowed=planner.candidates(actions,measured)
            if arm=='greedy':
                families={actions[a]['family'] for a in allowed}
                ranked=sorted((a for a in measured if actions[a]['family'] in families),
                              key=lambda a:-measured[a]['values']['macro_f1'])
                batch=[a['id'] for a in studio.next_family_batch(actions,[actions[a] for a in allowed],ranked[0],ranked)]
            elif arm=='exploration_rule':
                batch=planner.rule_batch(actions,measured)
            else:
                messages,schema,status=planner.request(actions,measured,case['profile'],previous,arm=='feedback')
                def check(raw):
                    return planner.validate(raw,actions,allowed,measured,status)
                cfg=dict(model=studio.POLICY['model'],profile=studio.POLICY['input_profile'],
                         output_tokens=1200,attempts_per_stage=1)
                event=transport.decide(cfg,case,directory,f'search_after_{turn}',messages,schema,check,None,audit or receipt.exists())
                previous=event['accepted']
                if previous is None:
                    break
                batch=previous['batch']
            require(len(batch)==len(set(batch))==8 and set(batch)<=set(allowed),'Invalid batch')
            measured.update((a,point(a)) for a in batch)
            if previous:
                outcomes.append(dict(probe=previous['probe'],forecast=previous['expected_min_score'],
                                     cv=measured[previous['probe']]['values']['macro_f1'],
                                     outcome=planner.forecast_status(previous,measured)))
        winner=max(measured,key=lambda a:measured[a]['values']['macro_f1'])
        rows=[r for stage in transport.STAGES[:2] for r in read_rows(directory/f'{stage}.jsonl')]
        require(float(spend(rows))<=case['cap_usd'],'Session cap exceeded')
        result=dict(actions=list(measured),winner=winner,cutoff=measured[winner]['cutoff'],cv=measured[winner]['values']['macro_f1'],
                    outcomes=outcomes,requests=len(rows),usage_usd=float(spend(rows,False)),charged_usd=float(spend(rows)))
        require(not audit or receipt.exists(),'Missing selection')
        lock(receipt,result)
    print(case['id'],'verified' if audit else 'ready',flush=True)


def analysis(cases):
    results=[]
    for case in cases:
        X,y,split,_=bundle(case)
        train,valid=split['dev_indices'],split['test_indices']
        actions={a['id']:a for a in case['actions']}
        folder=OUT/case['id']
        scores={}
        methods={}
        for arm in ARMS:
            row=read(folder/arm/'selection.json')
            aid=row['winner']
            if aid not in scores:
                config=decode_config(actions[aid]['config'],get_registry())
                scores[aid]=studio.fit(config,X,y,train,valid,scores=True)
            value=float(f1_score(y.iloc[valid],scores[aid]>=row['cutoff'],average='macro'))
            require(abs(value-studio.metrics(y.iloc[valid],scores[aid],row['cutoff'])['macro_f1'])<1e-12,'Metric mismatch')
            methods[arm]=dict(winner=aid,cv=row['cv'],validation=value,trials=len(row['actions']),
                              usage=row['usage_usd'],charged=row['charged_usd'],calls=row['requests'])
        lock(folder/'validation.json',dict(rows=valid.tolist(),labels=y.iloc[valid].tolist(),scores={a:s.tolist() for a,s in scores.items()}))
        results.append(dict(id=case['id'],name=case['name'],methods=methods))
    averages={n:{a:mean(r['methods'][a]['validation'] for r in results if r['name']==n) for a in ARMS} for n in NAMES}
    deltas=[r['methods']['feedback']['validation']-r['methods']['blind']['validation'] for r in results]
    ok=all(m['trials']==24 for r in results for m in r['methods'].values())
    summary=dict(results=results,by_dataset=averages,mean_delta=mean(deltas),
                 wins=sum(d>1e-12 for d in deltas),ties=sum(abs(d)<=1e-12 for d in deltas),losses=sum(d< -1e-12 for d in deltas),
                 gate=ok and mean(deltas)>=.002 and sum(v['feedback']>v['blind']+1e-12 for v in averages.values())>=2,
                 complete=ok,protocol_sha=sha(OUT/'protocol.json'),selection_sha=sha(OUT/'selection_lock.json'))
    lock(OUT/'results.json',summary)
    print({k:v for k,v in summary.items() if k not in ('results','by_dataset')},flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['freeze','search','seal','evaluate'])
    parser.add_argument('--case')
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with (OUT/'.study.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.phase=='freeze':
            freeze()
            return
        cases=read_protocol()['cases']
        if args.case:
            require(args.phase=='search','Case selection only during search')
            cases=[c for c in cases if c['id']==args.case]
            require(len(cases)==1,'Unknown case')
        if args.phase in ('search','seal'):
            if args.phase=='search':
                require(not (OUT/'selection_lock.json').exists(),'Search already locked')
            with ProcessPoolExecutor(max_workers=min(len(cases),3)) as pool:
                jobs=[pool.submit(run,c,args.phase=='seal') for c in cases]
                for job in jobs:
                    job.result()
            if args.phase=='seal':
                files=[f for c in cases for f in (OUT/c['id']).rglob('*') if f.is_file() and f.name!='validation.json']
                lock(OUT/'selection_lock.json',dict(protocol_sha=sha(OUT/'protocol.json'),files={str(f.relative_to(OUT)):sha(f) for f in files}))
        else:
            seal=read(OUT/'selection_lock.json')
            require(seal['protocol_sha']==sha(OUT/'protocol.json'),'Wrong protocol')
            required={f"{c['id']}/{a}/selection.json" for c in cases for a in ARMS}
            require(len(required)==36 and required<=seal['files'].keys(),'Missing choices')
            verify_hashes(OUT,seal['files'])
            analysis(cases)


if __name__=='__main__':
    main()
