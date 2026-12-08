"""Reviewed timeout continuations, immutable parents and no extra allowance."""
import argparse
import copy
import fcntl
from pathlib import Path
from scripts.budget_repair_v4 import final_validation as f
from scripts.grounded_suite import read,sha,require
from scripts.attainable_target_gate import verify_hashes
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend,amount
from scripts.run_quality_study_observed import ObservedClient
from scripts.verify_published_targets import split_fingerprint
from src.schemas import ExperimentResult
from src.storage import write_json_atomic

BASE=f.BASE/'timeout_continuations'
IDS=('53_42','53_137','53_2026')


def prepare():
    c=f.contract();origins=[];files={str(Path(__file__).relative_to(f.ROOT)):sha(Path(__file__))}
    for id in IDS:
        folder=f.BASE/'sessions'/id;s=read(folder/'state.json');rows=read_rows(folder/'ledger.jsonl')
        require(read(folder/'last_api_error.json')['type']=='APITimeoutError','Only reviewed timeouts')
        require(rows[-1]['status']=='unknown' and all(r['status']=='response' for r in rows[:-1]),'Unexpected ledger')
        require(s['status']=='running' and s['events'][-1]['status']=='requesting','Unexpected state')
        remaining=float(amount(f.CAP)-spend(rows));require(remaining>0,'No budget')
        origins.append({'id':id,'state_sha256':sha(folder/'state.json'),'ledger_sha256':sha(folder/'ledger.jsonl'),
            'held_usd':rows[-1]['reserved_usd'],'remaining_usd':remaining,'original_slots':len(s['results']),
            'remaining_requests':c['max_requests']-len(rows),'failed_event':s['events'][-1]})
    path=BASE/'contract.json';require(not path.exists(),'Recovery already frozen')
    write_json_atomic(path,{'original_contract_sha256':sha(f.BASE/'contract.json'),'origins':origins,'files':files,
        'api_timeout_seconds':300,'reason':'Three simultaneous APITimeoutError; read-only API connection check succeeded. Continue from committed prefix; keep full unknown reservations in original cap.',
        'unchanged':['model','prompt','output token limits','24 ML slots','46 total requests including unknown','six caps','targets','folds','collection cap 0.104 USD'],
        'new_allowance_usd':0,'known_response_retries':0})
    print([{k:v for k,v in r.items() if k not in ('failed_event','state_sha256','ledger_sha256')} for r in origins])


def run(id,live):
    require(live,'Explicit live flag');c=f.contract();recovery=read(BASE/'contract.json');verify_hashes(f.ROOT,recovery['files'])
    require(recovery['original_contract_sha256']==sha(f.BASE/'contract.json'),'Original changed')
    o=next(x for x in recovery['origins'] if x['id']==id);case=next(x for x in c['cases'] if x['id']==id)
    parent=f.BASE/'sessions'/id;folder=BASE/'sessions'/id;folder.mkdir(parents=True,exist_ok=True)
    with (parent/'.lock').open('a') as parent_lock,(folder/'.lock').open('a') as lock:
        fcntl.flock(parent_lock,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(sha(parent/'state.json')==o['state_sha256'] and sha(parent/'ledger.jsonl')==o['ledger_sha256'],'Parent changed')
        if (folder/'complete.json').exists():return
        ledger=folder/'ledger.jsonl';ledger.touch(exist_ok=True)
        require(all(r['status']=='response' for r in read_rows(ledger)) and not (folder/'last_api_error.json').exists(),'Review another failure before continuing')
        path=folder/'state.json'
        if not path.exists():
            s=copy.deepcopy(read(parent/'state.json'));require(s['events'].pop()==o['failed_event'],'Wrong failed event')
            s['infrastructure_parent_state_sha256']=o['state_sha256'];write_json_atomic(path,s)
        st=read(path);initial=ExperimentResult.from_dict(st['results'][0]);b=f.bundle(case['data_id'],case['seed'])
        require(b['data']==case['data'] and split_fingerprint(b['foldsets'])==case['foldsets_sha256'],'Changed data/folds')
        f.study.BASE=f.BASE
        config={'prior_ledgers':[{'path':str((parent/'ledger.jsonl').relative_to(f.ROOT)),'sha256':o['ledger_sha256']}],
            'stage_cap_usd':o['remaining_usd'],'shared_cap_usd':f.CAP,'max_stage_api_attempts':o['remaining_requests'],
            'model':c['model'],'max_output_tokens':c['normal_output_tokens'],'api_timeout_seconds':300}
        session={'id':id,'method':'with_feedback'}
        try:
            if st.get('phase','normal')=='normal':
                client=ObservedClient(f.ROOT,config,ledger,id,profile=c['input_profile'],case_cap=o['remaining_usd'])
                st=f.study.normal_run(session,case,b,initial,folder,client,executor=f.study.Executor(case,b))
                if st['status']=='invalid_output_stop':
                    st.update(status='running',phase='repair',event_prefix_count=len(st['events']));write_json_atomic(path,st)
            if st.get('phase')=='repair' and st['status']=='running':
                client=ObservedClient(f.ROOT,{**config,'max_output_tokens':c['repair_output_tokens']},ledger,id,profile=c['input_profile'],case_cap=o['remaining_usd'])
                st=f.study.repair_run(session,case,b,initial,folder,client,executor=f.study.Executor(case,b))
            write_json_atomic(folder/'complete.json',{'state_sha256':sha(path),'status':st['status'],'ml_slots':len(st['results']),
                'contract_sha256':sha(f.BASE/'contract.json'),'recovery_contract_sha256':sha(BASE/'contract.json'),
                'frozen_caps_sha256':sha(f.BASE/'revised_caps.json')})
        finally:
            rows=read_rows(parent/'ledger.jsonl')+read_rows(ledger);require(float(spend(rows))<=f.CAP+1e-12,'Original cap exceeded')
            write_json_atomic(folder/'cost.json',{'known_usage_usd':float(spend(rows,False)),'budget_usd_including_hold':float(spend(rows)),
                'unknown_hold_usd':o['held_usd'],'cap_usd':f.CAP,'requests_including_parent':len(rows)})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','run']);p.add_argument('--case',choices=IDS);p.add_argument('--live',action='store_true');a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:run(a.case,a.live)
