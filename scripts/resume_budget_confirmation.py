"""Explicit checkpoint fork for a read timeout; frozen candidate caps unchanged."""
import argparse
from contextlib import ExitStack
import fcntl
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.finalize_budget_policy_v2 import BASE,load_new
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend,prior_spend
from scripts.grounded_runtime_v4 import runtime
from scripts.budget_v2.transport_isolated import IsolatedConnectionClient
from scripts.finalize_grounded_budget_v2 import analyze_folder
from src.storage import write_json_atomic
OUT=BASE/'recovery_01'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--live',action='store_true');args=parser.parse_args()
    plan=read(BASE/'plan.json');previous=read_rows(BASE/'ledger.jsonl')
    assert sum(r['status']=='unknown' for r in previous)==1
    cid=previous[-1]['session'];assert cid=='new_1471_991_maximize'
    assert read(BASE/'last_api_error.json')['type']=='APITimeoutError'
    config=dict(plan['config']);config['prior_ledgers']=[*config['prior_ledgers'],{'path':str((BASE/'ledger.jsonl').relative_to(ROOT)),'sha256':sha(BASE/'ledger.jsonl')}]
    config['stage_cap_usd']=float(.8-float(spend(previous)));config['api_timeout_seconds']=300
    parent=BASE/'live'/cid;entries=read_rows(parent/'decisions.jsonl')
    assert len(read_rows(parent/'results.jsonl'))==21 and entries[-1]['status']=='api_failed'
    assert not entries[-1].get('raw_response') and all(e['status']=='executed' for e in entries[:-1])
    assert sha(parent/'results.jsonl')==read(parent/'committed.json')['sha256']
    contract={'config':config,'plan_sha256':sha(BASE/'plan.json'),'source_sha256':sha(Path(__file__)),
              'parent_files':{p.name:sha(p) for p in parent.iterdir() if p.is_file()},'parent':str(parent.relative_to(ROOT)),
              'changes':'read timeout 180 to 300 seconds; preserve prefix and unknown reservation; same caps/model/prompts/24 slots'}
    OUT.mkdir(parents=True,exist_ok=True);cp=OUT/'contract.json'
    if cp.exists():assert read(cp)==contract
    else:write_json_atomic(cp,contract)
    if not args.live:print('Preflight passed',float(prior_spend(ROOT,config)),config['stage_cap_usd']);return
    with ExitStack() as stack:
        for p in sorted({(ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']}|{OUT/'.lock'}):
            f=stack.enter_context(p.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        (OUT/'source.py').write_bytes(Path(__file__).read_bytes())
        for did,seed in plan['cases'][1:]:
            b=load_new(did,seed);identity=b.case['request']['request_id'];folder=OUT/'live'/identity
            if (folder/'summary.json').exists() and read(folder/'summary.json')['status']=='completed':continue
            if folder.exists():raise ValueError('Review initialized recovery before retry')
            cap=float(.2-float(spend([r for r in previous if r['session']==identity])))
            client=IsolatedConnectionClient(ROOT,config,OUT/'ledger.jsonl',identity,profile=plan['input_profile'],case_cap=cap)
            resume=identity==cid
            if resume:
                folder.mkdir(parents=True)
                for name in ['results.jsonl','committed.json','api_calls.jsonl','system_prompt.txt','response_schema.json','dataset_summary.json']:
                    (folder/name).write_bytes((parent/name).read_bytes())
                (folder/'decisions.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in entries[:-1]))
                manifest=read(parent/'session.json');manifest['status']='paused'
                manifest['contract']['settings']=runtime.make_agent(b,client).session_metadata()
                write_json_atomic(folder/'session.json',manifest)
            print('Starting',identity,'resume',resume,flush=True)
            try:result=runtime.run_case(b,client,folder,config,resume=resume)
            finally:
                rows=read_rows(OUT/'ledger.jsonl')
                write_json_atomic(OUT/'cost.json',{'new_upper_usd':float(spend(rows)),
                    'confirmation_upper_usd':float(spend(previous)+spend(rows)),
                    'study_upper_usd':float(prior_spend(ROOT,config)+spend(rows))})
            write_json_atomic(folder/'analysis.json',analyze_folder(folder,previous+read_rows(OUT/'ledger.jsonl')))
            print(json.dumps(result),flush=True)
            if result['status']!='completed':break

if __name__=='__main__':main()
