"""Explicit continuation after transport failure, preserving paid prefix and unknown reservation."""
import argparse
from contextlib import ExitStack
import fcntl
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.grounded_runtime_v4 import runtime
from scripts.budget_v2.transport_isolated import IsolatedConnectionClient as RequestBudgetClient
from scripts.grounded_runtime.budget import prior_spend,spend
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from src.storage import write_json_atomic
OLD=ROOT/'artifacts/week7/budget_recovery_v2'
PREVIOUS=OLD/'continuation_01'
BASE=OLD/'continuation_02'
CID='case_1494_42_maximize'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--live',action='store_true');args=parser.parse_args()
    original=read(OLD/'contract.json');config=dict(read(PREVIOUS/'contract.json')['config'])
    ledger=read_rows(PREVIOUS/'ledger.jsonl');oldcase=[r for r in read_rows(OLD/'ledger.jsonl')+ledger if r['session']==CID]
    assert len([r for r in ledger if r['status']=='unknown'])==1
    assert ledger[-1]['status']=='unknown' and ledger[-1]['session']==CID
    assert read(PREVIOUS/'last_api_error.json')['type']=='APITimeoutError'
    config['prior_ledgers']=[*config['prior_ledgers'],{'path':str((PREVIOUS/'ledger.jsonl').relative_to(ROOT)),'sha256':sha(PREVIOUS/'ledger.jsonl')}]
    config['stage_cap_usd']=float(.6-float(spend(read_rows(OLD/'ledger.jsonl')+ledger)))
    cap=float(.3-float(spend(oldcase)))
    parent=PREVIOUS/'live'/CID;folder=BASE/'live'/CID
    entries=read_rows(parent/'decisions.jsonl');assert entries[-1]['status']=='api_failed' and not entries[-1].get('raw_response')
    assert all(e['status']=='executed' for e in entries[:-1])
    rows=read_rows(parent/'results.jsonl');assert len(rows)==15
    assert read(parent/'committed.json')['sha256']==sha(parent/'results.jsonl')
    bundle=runtime.load_case(CID);BASE.mkdir(parents=True,exist_ok=True)
    provenance={'parent':str(parent.relative_to(ROOT)), 'parent_files':{p.name:sha(p) for p in parent.iterdir() if p.is_file()},
                'config':config,'remaining_case_cap':cap,'abandoned_decision_id':entries[-1]['decision_id'],
                'unknown_retained_in_prior_ledger':True,'committed_prefix_slots':15,
                'source_sha256':sha(Path(__file__)), 'transport_sha256':sha(ROOT/'scripts/budget_v2/transport_isolated.py'),'rule':'explicit user-authorized continuation; no response fabricated; no old ML rerun'}
    cp=BASE/'contract.json'
    if cp.exists():assert read(cp)==provenance
    else:write_json_atomic(cp,provenance)
    if not args.live:print('Preflight passed; prior USD',float(prior_spend(ROOT,config)),'remaining stage',config['stage_cap_usd']);return
    with ExitStack() as stack:
        for p in sorted({(ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']}|{BASE/'.lock'}):
            f=stack.enter_context(p.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        client=RequestBudgetClient(ROOT,config,BASE/'ledger.jsonl',CID,profile=original['profile'],case_cap=cap)
        if folder.exists():raise ValueError('Continuation already initialized; review before retry')
        folder.mkdir(parents=True)
        for name in ['results.jsonl','committed.json','api_calls.jsonl']:
            (folder/name).write_bytes((parent/name).read_bytes())
        (folder/'decisions.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in entries[:-1]))
        agent=runtime.make_agent(bundle,client)
        manifest=read(parent/'session.json');manifest['status']='paused'
        manifest['contract']['settings']=agent.session_metadata()
        write_json_atomic(folder/'session.json',manifest)
        (BASE/'source.py').write_bytes(Path(__file__).read_bytes())
        try:
            result=runtime.run_case(bundle,client,folder,config,resume=True)
            print(json.dumps(result),flush=True)
        finally:
            new=read_rows(BASE/'ledger.jsonl')
            write_json_atomic(BASE/'cost.json',{'known_usd':float(spend(new,False)),'upper_usd':float(spend(new)),
                'study_upper_usd':float(prior_spend(ROOT,config)+spend(new))})

if __name__=='__main__':main()
