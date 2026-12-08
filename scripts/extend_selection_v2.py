"""Only missing tail: GPT-4.1 mini Breast-w; no rerun of invalid-output failures."""
import argparse
from contextlib import ExitStack
import fcntl
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.rebenchmark_selection_v2 import BASE,OLD,inputs,sources
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import prior_spend,spend
from scripts.grounded_runtime_v4 import runtime
from scripts.selection_v2.client import RequestBudgetClient
from src.storage import write_json_atomic
MODEL='mini41';CID='case_15_42_maximize'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--live',action='store_true');args=parser.parse_args()
    plan,policy,specs=inputs();parent,oldcalls=sources(MODEL,CID,plan)
    base=ROOT/'artifacts/week7/budget_policy_v2_confirmation'
    config={**plan['execution'],'model':specs[MODEL],'api_timeout_seconds':300,'stage_cap_usd':.05,'max_stage_api_attempts':8,
            'prior_ledgers':[*read(base/'plan.json')['config']['prior_ledgers'],
                *[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in [base/'ledger.jsonl',base/'recovery_01/ledger.jsonl']]]}
    assert abs(float(prior_spend(ROOT,config))-4.22478405)<1e-9
    assert read(parent/'summary.json')['status']=='budget_exhausted'
    entries=read_rows(parent/'decisions.jsonl');results=read_rows(parent/'results.jsonl')
    assert len(results)==20 and entries[-1]['status']=='api_failed' and not entries[-1].get('raw_response')
    assert all(c['status']=='response' for c in oldcalls)
    assert {e['response_id'] for e in entries if e.get('response_id')}=={c['response_id'] for c in oldcalls}
    assert sha(parent/'results.jsonl')==read(parent/'committed.json')['sha256']
    # Frozen v1 CappedClient rejects before transport/ledger append. This is NOT an unknown billed call.
    cap=policy['groups'][read(parent/'session.json')['contract']['case']['group']]['cap_usd']
    remaining=cap-float(spend(oldcalls));profile=read(BASE/'profiles.json')[MODEL]
    bundle=runtime.load_case(CID);folder=BASE/'live'/MODEL/CID
    contract={'config':config,'model':MODEL,'case_id':CID,'remaining_case_cap':remaining,'full_case_cap':cap,
        'profiles_sha256':sha(BASE/'profiles.json'),'policy_sha256':sha(ROOT/'configs/grounded_cost_policy_v2.json'),
        'source_hashes':{**runtime.source_hashes(),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),
                         **{str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'scripts/selection_v2').glob('*.py')}},
        'parent_files':{p.name:sha(p) for p in parent.iterdir() if p.is_file()},'parent':str(parent.relative_to(ROOT)),
        'reason':'old budget guard rejected before transport; preserve 20 committed results, extend at most to 24'}
    cp=BASE/'extension_contract.json'
    if cp.exists():assert read(cp)==contract
    else:write_json_atomic(cp,contract)
    if not args.live:print('Preflight passed; remaining case USD',remaining,'global remaining',5-float(prior_spend(ROOT,config)));return
    with ExitStack() as stack:
        for p in sorted({(ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']}|{BASE/'.lock'}):
            f=stack.enter_context(p.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if folder.exists():raise ValueError('Already initialized; inspect before retry')
        client=RequestBudgetClient(ROOT,config,BASE/'ledger.jsonl',MODEL+':'+CID,profile=profile,case_cap=remaining)
        folder.mkdir(parents=True)
        for name in ['results.jsonl','committed.json','api_calls.jsonl','system_prompt.txt','response_schema.json','dataset_summary.json']:
            (folder/name).write_bytes((parent/name).read_bytes())
        (folder/'decisions.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in entries[:-1]))
        manifest=read(parent/'session.json');manifest['status']='paused'
        manifest['contract']['settings']=runtime.make_agent(bundle,client).session_metadata()
        write_json_atomic(folder/'session.json',manifest)
        for name in contract['source_hashes']:
            p=BASE/'source_archive'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
        try:print(json.dumps(runtime.run_case(bundle,client,folder,config,resume=True)),flush=True)
        finally:
            rows=read_rows(BASE/'ledger.jsonl');write_json_atomic(BASE/'cost.json',{'known_usd':float(spend(rows,False)),
                'upper_usd':float(spend(rows)),'study_upper_usd':float(prior_spend(ROOT,config)+spend(rows))})

if __name__=='__main__':main()
