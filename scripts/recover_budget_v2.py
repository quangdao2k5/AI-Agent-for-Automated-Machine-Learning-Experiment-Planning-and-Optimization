"""Explicit fresh recovery of two timed-out budget cases; no historical edits."""
import argparse
from contextlib import ExitStack
import fcntl
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.grounded_runtime_v4 import runtime
from scripts.budget_v2.client import RequestBudgetClient
from scripts.grounded_runtime.budget import prior_spend, spend
from scripts.grounded_suite import sha,read
from scripts.run_budget_calibration import read_rows
from scripts.finalize_grounded_budget_v2 import analyze_folder
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/week7/budget_recovery_v2'
IDS=['case_1120_42_maximize','case_1494_42_maximize']

def configuration():
    plan=read(ROOT/'configs/main_benchmark_v1.json')
    paths=[r['path'] for r in plan['prior_ledgers']]
    paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/'artifacts/main_benchmark_v1').glob('**/ledger.jsonl'))]
    assert len(paths)==len(set(paths))
    config=read(ROOT/'configs/grounded_budget_completion_v3.json')['execution']
    config.update(stage_cap_usd=.6,max_stage_api_attempts=60,api_timeout_seconds=180,
                  prior_ledgers=[{'path':p,'sha256':sha(ROOT/p)} for p in paths])
    assert abs(float(prior_spend(ROOT,config))-3.59981980)<1e-9, 'Prior study accounting changed'
    return config

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--live',action='store_true');args=parser.parse_args()
    BASE.mkdir(parents=True,exist_ok=True)
    config=configuration();profile=read(ROOT/'artifacts/week7/budget_revision_v2/input_profile.json')
    bundles=[runtime.load_case(cid) for cid in IDS]
    sources={**runtime.source_hashes(),**{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),*sorted((ROOT/'scripts/budget_v2').glob('*.py'))]}}
    contract={'config':config,'profile':profile,'case_ids':IDS,'sources':sources,'case_collection_cap_usd':.3,
              'purpose':'fresh recovery, not retries of unknown calls; originals and reservations retained; not activated group caps'}
    cp=BASE/'contract.json'
    if cp.exists():assert read(cp)==contract,'Recovery contract changed'
    else:write_json_atomic(cp,contract)
    if not args.live:
        print('Preflight passed. Prior upper USD:',float(prior_spend(ROOT,config)));return
    with ExitStack() as stack:
        for path in sorted({(ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']}|{BASE/'.lock'}):
            f=stack.enter_context(path.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in sources:
            p=BASE/'source_archive'/name;p.parent.mkdir(parents=True,exist_ok=True)
            if p.exists():assert sha(p)==sources[name]
            else:p.write_bytes((ROOT/name).read_bytes())
        for bundle,cid in zip(bundles,IDS):
            folder=BASE/'live'/cid
            if (folder/'summary.json').exists():
                if read(folder/'summary.json')['status']=='completed':continue
                raise ValueError('Review non-completed recovery before further calls')
            if (folder/'session.json').exists():raise ValueError('Recovery interrupted; review before another request')
            client=RequestBudgetClient(ROOT,config,BASE/'ledger.jsonl',cid,profile=profile,case_cap=.3)
            print(json.dumps({'starting':cid,'stage_cap':.6,'case_collection_cap':.3}),flush=True)
            try:
                runtime.run_case(bundle,client,folder,config)
            finally:
                rows=read_rows(BASE/'ledger.jsonl')
                write_json_atomic(BASE/'cost.json',{'known_usd':float(spend(rows,False)),'upper_usd':float(spend(rows)),
                    'study_upper_usd':float(prior_spend(ROOT,config)+spend(rows))})
            result=analyze_folder(folder,read_rows(BASE/'ledger.jsonl'))
            write_json_atomic(folder/'analysis.json',result)
            print(json.dumps({'done':cid,'status':result['status'],'best_cv':result['best_cv'],'cost_usd':result['known_usd']}),flush=True)
            if result['status']!='completed':break

if __name__=='__main__':main()
