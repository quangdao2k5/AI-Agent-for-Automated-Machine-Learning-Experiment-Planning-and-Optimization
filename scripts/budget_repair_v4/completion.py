"""Explicitly authorized collection-cap amendment; immutable original sessions.

Only USD admission changes. Model, prompts, output limits, folds, targets,
coverage rule and 24-slot horizon remain frozen. No paid work in prepare.
"""
import argparse
import copy
import fcntl
from dataclasses import replace
from pathlib import Path
from importlib.metadata import version
from scripts.budget_repair_v4 import study,analysis
from scripts.grounded_suite import read,sha,require
from scripts.attainable_target_gate import verify_hashes
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from scripts.selection_v2.client import RequestBudgetClient
from scripts.verify_published_targets import split_fingerprint
from src.schemas import ExperimentResult
from src.storage import write_json_atomic

BASE=study.BASE/'cap_completion'
CAP=.104


def resume_state(original):
    state=copy.deepcopy(original)
    require(state['status']=='budget_exhausted','Only budget-stopped sessions may resume')
    require(len(state['results'])<24,'Do not rerun a complete trajectory')
    event=state['events'].pop()
    require(event['status']=='budget_exhausted' and event['turn']==len(state['results'])+1,'Not an unpaid admission stop')
    require('response_id' not in event and 'raw_response' not in event,'Do not discard a paid response')
    state['status']='running'
    return state,event


def prepare():
    path=BASE/'amendment.json';require(not path.exists(),'Amendment already frozen')
    c=read(study.BASE/'contract.json');verify_hashes(study.ROOT,c['files'])
    pending=[]
    for case in c['cases']:
        if case['role']!='calibration':continue
        folder=study.BASE/'sessions'/case['id'];s=read(folder/'state.json')
        if s['status']=='completed':continue
        state,event=resume_state(s)
        require(len(state['results'])==23,'Review interruption earlier than last slot separately')
        pending.append({'case_id':case['id'],'original_status':s['status'],'slots':len(s['results']),
                        'original_state_sha256':sha(folder/'state.json'),'original_ledger_sha256':sha(folder/'ledger.jsonl')})
    paths=[Path(__file__),study.ROOT/'scripts/budget_repair_v4/completion_batch.py']
    out={'date':'2026-11-27','status':'awaiting_user_authorization','reason':'Three A reference trajectories stopped before slot 24 at old collection cap',
         'collection_cap_usd':CAP,'total_matrix_ceiling_usd':round(CAP*len(c['cases']),6),'calibration_resumptions':pending,
         'unchanged':['model','output limits','prompts','folds','targets','six groups','80% criterion','24 ML slots'],
         'original_contract_sha256':sha(study.BASE/'contract.json'),'initial_caps_sha256':sha(study.BASE/'frozen_caps.json'),
         'files':{str(p.relative_to(study.ROOT)):sha(p) for p in paths}}
    write_json_atomic(path,out);print({k:v for k,v in out.items() if k not in ('files','unchanged')})


def authorize():
    a=read(BASE/'amendment.json');verify_hashes(study.ROOT,a['files'])
    # Operator calls only after the user's explicit reply, never based on timeout.
    write_json_atomic(BASE/'authorization.json',{'amendment_sha256':sha(BASE/'amendment.json'),
         'authorization':'User explicitly approved collection cap 0.104 USD/case; 4.680 USD maximum for complete matrix'})


def contract():
    c=read(study.BASE/'contract.json');a=read(BASE/'amendment.json')
    require(a['original_contract_sha256']==sha(study.BASE/'contract.json'),'Original contract changed')
    verify_hashes(study.ROOT,c['files']);verify_hashes(study.ROOT,a['files'])
    require(c['versions']=={p:version(p) for p in c['versions']},'Library versions changed')
    require(read(BASE/'authorization.json')['amendment_sha256']==sha(BASE/'amendment.json'),'Authorization mismatch')
    return c,a


def run(case_id,live):
    require(live,'Explicit --live required');c,a=contract();case=next(x for x in c['cases'] if x['id']==case_id)
    folder=BASE/'sessions'/case_id;folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (folder/'complete.json').exists():print('Already finished',case_id);return
        caps_sha=None
        if case['role']=='calibration':
            origin=next(x for x in a['calibration_resumptions'] if x['case_id']==case_id)
            old=study.BASE/'sessions'/case_id
            require(sha(old/'state.json')==origin['original_state_sha256'] and sha(old/'ledger.jsonl')==origin['original_ledger_sha256'],'Original prefix changed')
            if not (folder/'state.json').exists():
                st,event=resume_state(read(old/'state.json'))
                require(all(r['status']=='response' for r in read_rows(old/'ledger.jsonl')),'Unknown original usage')
                (folder/'ledger.jsonl').write_bytes((old/'ledger.jsonl').read_bytes())
                write_json_atomic(folder/'origin.json',{**origin,'removed_unpaid_admission_event':event})
                write_json_atomic(folder/'state.json',st)
        else:
            caps_sha=sha(BASE/'frozen_caps.json')
            require(read(BASE/'frozen_caps.json')['amendment_sha256']==sha(BASE/'amendment.json'),'Freeze amended caps first')
            (folder/'ledger.jsonl').touch(exist_ok=True)
        b=study.bundle(case['data_id'],case['seed'])
        require(b['data']==case['data'] and split_fingerprint(b['split'])==case['split_sha256'] and
                split_fingerprint(b['foldsets'])==case['foldsets_sha256'],'Changed data/folds')
        initial=ExperimentResult.from_dict(read(study.ROOT/case['baseline_file']))
        initial=replace(initial,experiment_id='baseline',config=replace(initial.config,experiment_id='baseline'))
        session={'id':case_id,'method':'with_feedback'}
        config={'prior_ledgers':[],'stage_cap_usd':CAP,'shared_cap_usd':CAP,'max_stage_api_attempts':c['max_requests'],
                'model':c['model'],'max_output_tokens':c['normal_output_tokens'],'api_timeout_seconds':180}
        path=folder/'state.json'
        try:
            st=read(path) if path.exists() else None
            if not st or st.get('phase','normal')=='normal':
                client=RequestBudgetClient(study.ROOT,config,folder/'ledger.jsonl',case_id,profile=c['input_profile'],case_cap=CAP)
                st=study.normal_run(session,case,b,initial,folder,client,executor=study.Executor(case,b))
                if st['status']=='invalid_output_stop':
                    st.update(status='running',phase='repair',event_prefix_count=len(st['events']));write_json_atomic(path,st)
            if st.get('phase')=='repair' and st['status']=='running':
                config={**config,'max_output_tokens':c['repair_output_tokens']}
                client=RequestBudgetClient(study.ROOT,config,folder/'ledger.jsonl',case_id,profile=c['input_profile'],case_cap=CAP)
                st=study.repair_run(session,case,b,initial,folder,client,executor=study.Executor(case,b))
            write_json_atomic(folder/'complete.json',{'state_sha256':sha(path),'status':st['status'],'ml_slots':len(st['results']),
                'contract_sha256':sha(study.BASE/'contract.json'),'amendment_sha256':sha(BASE/'amendment.json'),
                'frozen_caps_sha256':caps_sha})
        finally:
            ledger=read_rows(folder/'ledger.jsonl');amount=float(spend(ledger))
            require(amount<=CAP+1e-12,'Cap exceeded')
            write_json_atomic(folder/'cost.json',{'budget_usd_including_original_prefix':amount,
                'usage_usd_including_original_prefix':float(spend(ledger,False)),'cap_usd':CAP,'api_attempts_including_prefix':len(ledger)})


def effective_folder(case,a):
    if case['role']=='confirmation' or case['id'] in {r['case_id'] for r in a['calibration_resumptions']}:
        return BASE/'sessions'/case['id']
    return study.BASE/'sessions'/case['id']


def collect(role):
    c,a=contract();rows=[];sources={};totals={'usage_usd':0.,'budget_usd':0.,'calls':0,'ml_slots':0}
    for case in [x for x in c['cases'] if x['role']==role]:
        folder=effective_folder(case,a);receipt=read(folder/'complete.json');st=read(folder/'state.json')
        require(receipt['state_sha256']==sha(folder/'state.json') and receipt['contract_sha256']==sha(study.BASE/'contract.json'),'Receipt mismatch')
        if folder.parent==BASE/'sessions':
            require(receipt['amendment_sha256']==sha(BASE/'amendment.json'),'Amendment mismatch')
            if role=='confirmation':require(receipt['frozen_caps_sha256']==sha(BASE/'frozen_caps.json'),'Caps not frozen before confirmation')
        ledger=read_rows(folder/'ledger.jsonl');points=analysis.trajectory(st,ledger,c)
        require(float(spend(ledger))<=CAP+1e-12,'Cap exceeded')
        totals['usage_usd']+=float(spend(ledger,False));totals['budget_usd']+=float(spend(ledger));totals['calls']+=len(ledger);totals['ml_slots']+=len(st['results'])
        for p in (folder/'state.json',folder/'ledger.jsonl',folder/'complete.json'):sources[str(p.relative_to(study.ROOT))]=sha(p)
        base=case['baseline_score'];best=max([base]+[p['best_cv'] for p in points]);complete=st['status']=='completed' and len(st['results'])==24
        targets=[*case['targets'],{'group':'maximize__'+case['profile'],'target':base+.95*(best-base) if complete else None,
                                  'reference_complete':complete,'flat_baseline':complete and best<=base+1e-12}]
        hits=[]
        for index,t in enumerate(targets):
            h=analysis.first_hit(t['target'],base,points) if t['target'] is not None else None
            if h:require(analysis.replay_at_cap(points,h['admission_cap_usd'],base,t['target'])['hit'],'Replay differs')
            rows.append({'id':case['id']+'_'+str(index),'session':case['id'],'data_id':case['data_id'],'seed':case['seed'],'role':role,
                **t,'required_cap_usd':h['admission_cap_usd'] if h else None,'first_hit':h,'terminal_status':st['status'],'collected_best_cv':best})
            if t['group'].startswith('target'):hits.append(h)
        for lo,hi in zip(hits,hits[1:]):require(not hi or (lo and lo['admission_cap_usd']<=hi['admission_cap_usd']),'Target ordering failed')
    return rows,sources,totals


def freeze():
    require(not (BASE/'frozen_caps.json').exists(),'Amended caps already frozen')
    c,a=contract();rows,sources,totals=collect('calibration');groups={}
    for g in analysis.GROUPS:
        groups[g]=analysis.fit_group([r for r in rows if r['group']==g],c['cap_fit']['coverage'],3 if g.startswith('maximize') else 2)
    for p in ('numeric','structured'):
        lo,hi=(groups[g+'__'+p] for g in ('target_lower_gap','target_higher_gap'))
        if lo['cap_usd'] is not None and hi['cap_usd'] is not None:
            hi['unconstrained_cap_usd']=hi['cap_usd'];hi['cap_usd']=max(lo['cap_usd'],hi['cap_usd'])
    write_json_atomic(BASE/'frozen_caps.json',{'amendment_sha256':sha(BASE/'amendment.json'),'groups':groups,'rows':rows,
        'source_sha256':sources,'totals':totals,'new_policy_activated':False,'status':'candidates_need_confirmation'})
    print({g:(v['cap_usd'],v['status']) for g,v in groups.items()})


def confirm():
    c,a=contract();caps=read(BASE/'frozen_caps.json');verify_hashes(study.ROOT,caps['source_sha256'])
    rows,sources,totals=collect('confirmation');groups={}
    for g in analysis.GROUPS:
        rr=[r for r in rows if r['group']==g];cap=caps['groups'][g]['cap_usd']
        result=analysis.weighted_rate(rr,cap) if rr and cap is not None else {'rate':None,'by_dataset':{}}
        groups[g]={'cap_usd':cap,'requests':len(rr),**result,
            'status':'pilot_pass' if result['rate'] is not None and result['rate']>=c['cap_fit']['coverage'] else 'not_confirmed'}
    write_json_atomic(BASE/'confirmation.json',{'caps_sha256':sha(BASE/'frozen_caps.json'),'groups':groups,'rows':rows,
        'source_sha256':sources,'totals':totals,'new_policy_activated':False})
    print(groups)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','authorize','run','freeze','confirm']);p.add_argument('--case');p.add_argument('--live',action='store_true')
    a=p.parse_args()
    if a.stage=='run':run(a.case,a.live)
    else:globals()[a.stage]()
