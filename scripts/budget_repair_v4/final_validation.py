"""One bounded prospective check after preserving the failed v4 holdout.

Old confirmation becomes development only for the three revised caps. Never
relabel its outcomes as independent confirmation. No repeated cap tuning here.
"""
import argparse
import copy
import fcntl
import json
from dataclasses import replace
from pathlib import Path
from importlib.metadata import version
from scripts.budget_repair_v4 import study, completion as cp, analysis, references as refs
from scripts import grounded_suite as source
from scripts.grounded_suite import read, sha, require
from scripts.attainable_target_gate import verify_hashes
from scripts.verify_published_targets import split_fingerprint
from scripts.grounded_groups import data_profile
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from src.schemas import ExperimentResult
from src.storage import write_json_atomic

ROOT=study.ROOT
OLD=cp.BASE
BASE=refs.BASE/'final_validation'
SOURCES=BASE/'sources'
PLAN={37:{'role':'confirmation','runs':[10588022]},
      53:{'role':'confirmation','runs':[]},
      1467:{'role':'confirmation','runs':[]}}
CAP=.104
TOTAL=4.680


def compile_reference(did,rid,X,seed):
    require(did==37 and rid==10588022,'Undeclared source')
    previous=source.SOURCES
    try:
        source.SOURCES=SOURCES
        return source.compile_reference(rid,did,list(X.columns),seed)
    finally:source.SOURCES=previous


def configure_references():
    refs.BASE=BASE;refs.SOURCES=SOURCES;refs.PLAN=PLAN
    refs.compile_reference=compile_reference


def prepare_references():
    configure_references();refs.prepare()
    path=BASE/'additional_reference_contract.json';c=read(path)
    c['files'][str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__))
    c['confirmation_use']='Prospective validation of revised caps, no further tuning from these outcomes'
    write_json_atomic(path,c)


def revision():
    path=BASE/'revised_caps.json';require(not path.exists(),'Revision already frozen')
    cp.contract()
    cal=read(OLD/'frozen_caps.json');conf=read(OLD/'confirmation.json')
    verify_hashes(ROOT,cal['source_sha256']);verify_hashes(ROOT,conf['source_sha256'])
    groups={}
    for g in analysis.GROUPS:
        rr=[r for r in cal['rows'] if r['group']==g];tt=[r for r in conf['rows'] if r['group']==g]
        old=cal['groups'][g]['cap_usd']
        cap=next(i/1000 for i in range(round(old*1000),105)
                 if analysis.weighted_rate(rr,i/1000)['rate']>=.8-1e-12
                 and analysis.weighted_rate(tt,i/1000)['rate']>=.8-1e-12)
        groups[g]={'old_cap_usd':old,'cap_usd':cap,'revised':cap!=old,
                   'original_calibration':analysis.weighted_rate(rr,cap),
                   'old_confirmation_now_development':analysis.weighted_rate(tt,cap),
                   'original_independent_test':conf['groups'][g]}
    spent=cal['totals']['budget_usd']+conf['totals']['budget_usd']
    require(spent+9*CAP<=TOTAL,'Insufficient authorized total')
    write_json_atomic(path,{'date':'2026-11-27','groups':groups,
        'rule':'Keep passing caps. For failed caps choose smallest .001 USD grid value >= old cap with >=80% dataset-balanced coverage in BOTH old partitions. Old confirmation is now development for revisions.',
        'previous_budget_usd':spent,'previous_usage_usd':cal['totals']['usage_usd']+conf['totals']['usage_usd'],
        'new_sessions':9,'new_session_cap_usd':CAP,'new_stage_ceiling_usd':9*CAP,'approved_total_usd':TOTAL,
        'new_dataset_ids':list(PLAN),'seeds':list(refs.SEEDS),
        'selection_reason':'Pima: numeric A and existing compatible public RF witness; Heart: different numeric A domain; Climate: rare-class numeric B. Chosen before their agent costs; no replacement based on cost/outcome.',
        'data_independence':'All three absent from the 15-dataset v4 study. Pima was used in older project pilots and is not a pristine project-wide holdout.',
        'limits':'Only the three revised groups are the primary validation endpoints. New data failing 80% stays failed; no further tuning in this stage.',
        'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [OLD/'frozen_caps.json',OLD/'confirmation.json',OLD/'audit_all.json']},
        'new_policy_activated':False})
    print({g:v['cap_usd'] for g,v in groups.items()})


def bundle(did,seed):
    previous=source.SOURCES
    try:
        source.SOURCES=SOURCES
        return study.bundle(did,seed)
    finally:source.SOURCES=previous


def prepare():
    path=BASE/'contract.json';require(not path.exists(),'Final stage already frozen')
    r=read(BASE/'revised_caps.json');verify_hashes(ROOT,r['source_sha256'])
    rc=read(BASE/'additional_reference_contract.json');verify_hashes(ROOT,rc['files'])
    original=read(study.BASE/'contract.json');cases=[];paths=[BASE/'revised_caps.json',BASE/'additional_reference_contract.json',Path(__file__)]
    for did in PLAN:
        e=read(BASE/f'reference_evidence_{did}.json');verify_hashes(ROOT,e['files'])
        paths.extend(ROOT/p for p in e['files']);paths.append(BASE/f'reference_evidence_{did}.json')
        for seed in refs.SEEDS:
            b=bundle(did,seed);rr=[v for v in e['rows'] if v['seed']==seed]
            baseline=next(v for v in rr if v['config']['experiment_id']=='baseline')
            require(baseline['status']=='success','Baseline failed')
            profile=data_profile(b['partition_metadata']);initial=baseline['score']
            targets=[]
            for v in rr:
                if v is baseline or v['status']!='success' or v['score']<=initial:continue
                p=(v['score']-initial)/(1-initial)
                targets.append({'target':v['score'],'p':p,'group':('target_lower_gap' if p<=original['partition']['boundaries'][profile] else 'target_higher_gap')+'__'+profile,'witness_files':[v['file']]})
            cases.append({'id':f'{did}_{seed}','data_id':did,'seed':seed,'role':'confirmation','profile':profile,
                'data':b['data'],'metadata':b['partition_metadata'],'baseline_file':baseline['file'],'baseline_score':initial,
                'split_sha256':split_fingerprint(b['split']),'foldsets_sha256':split_fingerprint(b['foldsets']),
                'targets':targets,'non_improving_references':[v for v in rr if v is not baseline and (v['status']!='success' or v['score']<=initial)]})
    c={k:v for k,v in original.items() if k not in ('cases','files','version')}
    c.update(version='six-group-budget-repair-v4-final-validation',cases=cases,
        revised_caps_sha256=sha(BASE/'revised_caps.json'),previous_budget_usd=r['previous_budget_usd'],
        total_ceiling_usd=TOTAL,stage_ceiling_usd=9*CAP,collection_cap_usd=CAP,
        files={**original['files'],**rc['files'],**{str(p.relative_to(ROOT)):sha(p) for p in paths}})
    require(len(cases)==9 and {x['data_id'] for x in cases}.isdisjoint(study.CALIBRATION+study.CONFIRMATION),'Dataset overlap')
    require(any(t['group']=='target_lower_gap__numeric' for x in cases for t in x['targets']),'No witnessed low-A target; do not spend API')
    write_json_atomic(path,c);print([(x['id'],x['profile'],[t['group'] for t in x['targets']]) for x in cases])


def contract():
    c=read(BASE/'contract.json');verify_hashes(ROOT,c['files'])
    require(c['versions']=={p:version(p) for p in c['versions']},'Versions changed')
    require(c['revised_caps_sha256']==sha(BASE/'revised_caps.json'),'Revised caps changed')
    require(c['previous_budget_usd']+len(c['cases'])*CAP<=TOTAL,'Total allowance exceeded')
    return c


def run(case_id,live):
    require(live,'Explicit live flag');c=contract();case=next(x for x in c['cases'] if x['id']==case_id)
    folder=BASE/'sessions'/case_id;folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (folder/'complete.json').exists():return
        ledger=folder/'ledger.jsonl';ledger.touch(exist_ok=True)
        require(all(r['status']=='response' for r in read_rows(ledger)),'Unresolved prior request')
        require(not (folder/'last_api_error.json').exists(),'Review error before retry')
        b=bundle(case['data_id'],case['seed'])
        require(b['data']==case['data'] and split_fingerprint(b['split'])==case['split_sha256'] and split_fingerprint(b['foldsets'])==case['foldsets_sha256'],'Data/fold mismatch')
        study.BASE=BASE
        initial=ExperimentResult.from_dict(read(ROOT/case['baseline_file']))
        initial=replace(initial,experiment_id='baseline',config=replace(initial.config,experiment_id='baseline'))
        session={'id':case_id,'method':'with_feedback'}
        config={'prior_ledgers':[],'stage_cap_usd':CAP,'shared_cap_usd':CAP,'max_stage_api_attempts':c['max_requests'],
                'model':c['model'],'max_output_tokens':c['normal_output_tokens'],'api_timeout_seconds':180}
        path=folder/'state.json'
        try:
            st=read(path) if path.exists() else None
            if not st or st.get('phase','normal')=='normal':
                client=RequestBudgetClient(ROOT,config,ledger,case_id,profile=c['input_profile'],case_cap=CAP)
                st=study.normal_run(session,case,b,initial,folder,client,executor=study.Executor(case,b))
                if st['status']=='invalid_output_stop':
                    st.update(status='running',phase='repair',event_prefix_count=len(st['events']));write_json_atomic(path,st)
            if st.get('phase')=='repair' and st['status']=='running':
                config={**config,'max_output_tokens':c['repair_output_tokens']}
                client=RequestBudgetClient(ROOT,config,ledger,case_id,profile=c['input_profile'],case_cap=CAP)
                st=study.repair_run(session,case,b,initial,folder,client,executor=study.Executor(case,b))
            write_json_atomic(folder/'complete.json',{'state_sha256':sha(path),'status':st['status'],'ml_slots':len(st['results']),
                'contract_sha256':sha(BASE/'contract.json'),'frozen_caps_sha256':sha(BASE/'revised_caps.json')})
        finally:
            rows=read_rows(ledger);amount=float(spend(rows));require(amount<=CAP+1e-12,'Exceeded case cap')
            write_json_atomic(folder/'cost.json',{'budget_usd':amount,'usage_usd':float(spend(rows,False)),'calls':len(rows),'cap_usd':CAP})


def summarize():
    c=contract();r=read(BASE/'revised_caps.json');rows=[];sources={};totals={'budget_usd':0.,'usage_usd':0.,'calls':0,'ml_slots':0}
    for case in c['cases']:
        f=BASE/'sessions'/case['id'];s=read(f/'state.json');receipt=read(f/'complete.json');ledger=read_rows(f/'ledger.jsonl')
        require(receipt['state_sha256']==sha(f/'state.json') and receipt['contract_sha256']==sha(BASE/'contract.json') and receipt['frozen_caps_sha256']==sha(BASE/'revised_caps.json'),'Changed result/contract')
        points=analysis.trajectory(s,ledger,c);base=case['baseline_score'];best=max([base]+[p['best_cv'] for p in points])
        complete=s['status']=='completed' and len(s['results'])==24
        targets=[*case['targets'],{'group':'maximize__'+case['profile'],'target':base+.95*(best-base) if complete else None,'reference_complete':complete,'flat_baseline':complete and best<=base+1e-12}]
        for i,t in enumerate(targets):
            h=analysis.first_hit(t['target'],base,points) if t['target'] is not None else None
            cap=r['groups'][t['group']]['cap_usd']
            replay=analysis.replay_at_cap(points,cap,base,t['target']) if t['target'] is not None else None
            require(replay is None or replay['hit']==bool(h and h['admission_cap_usd']<=cap+1e-12),'Replay inconsistency')
            rows.append({'id':case['id']+'_'+str(i),'session':case['id'],'data_id':case['data_id'],'seed':case['seed'],'role':'confirmation',**t,'required_cap_usd':h['admission_cap_usd'] if h else None,'first_hit':h,'replay':replay,'status':s['status']})
        totals['budget_usd']+=float(spend(ledger));totals['usage_usd']+=float(spend(ledger,False));totals['calls']+=len(ledger);totals['ml_slots']+=len(s['results'])
        for p in (f/'state.json',f/'complete.json',f/'ledger.jsonl'):sources[str(p.relative_to(ROOT))]=sha(p)
    groups={}
    for g,v in r['groups'].items():
        rr=[row for row in rows if row['group']==g];rate=analysis.weighted_rate(rr,v['cap_usd'])
        groups[g]={'cap_usd':v['cap_usd'],'revised':v['revised'],'requests':len(rr),**rate,
                   'status':'not_tested' if not rr else 'pilot_pass' if rate['rate']>=.8-1e-12 else 'not_confirmed'}
    require(c['previous_budget_usd']+totals['budget_usd']<=TOTAL+1e-12,'Total exceeded')
    write_json_atomic(BASE/'confirmation.json',{'groups':groups,'rows':rows,'totals':totals,'all_stage_budget_usd':c['previous_budget_usd']+totals['budget_usd'],'all_stage_usage_usd':r['previous_usage_usd']+totals['usage_usd'],'source_sha256':sources,'revised_caps_sha256':sha(BASE/'revised_caps.json'),'new_policy_activated':False})
    print(json.dumps({'groups':groups,'totals':totals},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['revision','prepare_references','measure','prepare','run','summarize']);p.add_argument('--dataset',type=int);p.add_argument('--case');p.add_argument('--live',action='store_true');a=p.parse_args()
    if a.stage=='measure':configure_references();refs.measure(a.dataset)
    elif a.stage=='run':run(a.case,a.live)
    else:globals()[a.stage]()
