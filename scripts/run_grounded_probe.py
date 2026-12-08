"""Default prepare is offline. Live mode is one allowlisted case, two calls maximum."""
import argparse
import fcntl
import json
import sys
from contextlib import ExitStack
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.grounded_runtime.runner import load_case,run_case,source_hashes
from scripts.grounded_runtime.budget import prior_spend,admission,spend
from scripts.grounded_runtime.client import GroundedClient
from scripts.run_budget_calibration import read_rows
from src.storage import write_json_atomic
OUT=ROOT/'artifacts/week7/grounded_runner_v1'
CONFIG=ROOT/'configs/grounded_probe_v1.json'


def prepare(config):
    case=load_case(config['allowed_case_ids'][0])
    prior=prior_spend(ROOT,config)
    reserve=admission(ROOT,config,[],case.case['request']['request_id'])
    report={'case':case.case,'shared_cap_usd':config['shared_cap_usd'],
            'prior_conservative_usd':float(prior),'remaining_before_probe_usd':float(5-prior),
            'stage_cap_usd':config['stage_cap_usd'],'max_stage_api_attempts':config['max_stage_api_attempts'],
            'one_call_reservation_usd':reserve,'new_api_calls':0,'ready_for_limited_probe':True,
            'note':'Reservation is not the expected bill or a calibrated case ceiling.'}
    write_json_atomic(OUT/'preflight.json',report)
    return case


def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');p.add_argument('--resume',action='store_true');args=p.parse_args()
    config=json.loads(CONFIG.read_text());OUT.mkdir(parents=True,exist_ok=True)
    with ExitStack() as stack:
        locks=[(ROOT/i['path']).parent/'.lock' for i in config['prior_ledgers']]+[OUT/'.lock']
        for path in locks:
            lock=stack.enter_context(path.open('a'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        bundle=prepare(config)
        if not args.live:
            print(json.dumps(json.loads((OUT/'preflight.json').read_text())));return
        frozen={'config':config,'sources':source_hashes()}
        path=OUT/'live_contract.json'
        if path.exists():
            if json.loads(path.read_text())!=frozen:raise ValueError('Live contract changed')
        else:write_json_atomic(path,frozen)
        sid=bundle.case['request']['request_id'];folder=OUT/'live'/sid
        client=GroundedClient(ROOT,config,OUT/'ledger.jsonl',sid)
        result=run_case(bundle,client,folder,config,resume=args.resume)
        ledger=read_rows(OUT/'ledger.jsonl')
        report={**result,'known_probe_usd':float(spend(ledger,False)),'conservative_probe_usd':float(spend(ledger)),
                'combined_conservative_usd':float(prior_spend(ROOT,config)+spend(ledger)),
                'new_api_attempts':len(ledger),'scope':'single calibration case; not six-group cap validation'}
        write_json_atomic(OUT/'probe_result.json',report);print(json.dumps(report))


if __name__=='__main__':main()
