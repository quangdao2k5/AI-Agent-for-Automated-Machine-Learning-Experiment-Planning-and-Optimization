"""Round-robin diagnostic execution with a cooperative stop and stage-wide fail-fast."""
import argparse
from contextlib import ExitStack
import fcntl
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.grounded_runtime_v4.runtime import load_case,make_agent,run_case,source_hashes,StageClient
from scripts.grounded_runtime.budget import prior_spend,spend
from scripts.grounded_suite import read
from scripts.run_budget_calibration import read_rows
from scripts.run_grounded_stage import OfflineClient
from src.storage import write_json_atomic

OUT=ROOT/'artifacts/week7/grounded_stage3_v4'
CONFIG=ROOT/'configs/grounded_stage3_v4.json'
TERMINAL={'target_met','completed','budget_exhausted','invalid_output_stop'}


def summary(config):
    rows=read_rows(OUT/'ledger.jsonl')
    total=prior_spend(ROOT,config)+spend(rows)
    report={'sessions':[read(p) for p in sorted((OUT/'live').glob('*/summary.json'))],
        'api_attempts':len(rows),'known_stage_usd':float(spend(rows,False)),
        'conservative_stage_usd':float(spend(rows)), 'new_study_conservative_usd':float(total),
        'new_study_remaining_usd':5-float(total),'six_group_caps_validated':False}
    write_json_atomic(OUT/'summary.json',report)
    return report


def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');p.add_argument('--rounds',type=int,default=1)
    args=p.parse_args()
    if not 1<=args.rounds<=23:raise ValueError('Rounds must be 1..23')
    config=read(CONFIG);OUT.mkdir(parents=True,exist_ok=True)
    with ExitStack() as stack:
        for path in [(ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']]+[OUT/'.lock']:
            f=stack.enter_context(path.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        bundles=[load_case(cid) for cid in config['allowed_case_ids']]
        assert len(bundles)==6 and len({b.case['group'] for b in bundles})==6
        for b in bundles:
            if b.case['request']['role']!='calibration':raise ValueError('Calibration only')
            a=make_agent(b,OfflineClient());wire=json.dumps(a._build_messages([b.baseline],23))
            if any(s in wire for s in ('witness_config','reference_cv','result_file')):raise ValueError('Reference leak')
        write_json_atomic(OUT/'preflight.json',{'cases':[b.case for b in bundles],
            'new_api_calls':0,'prior_conservative_usd':float(prior_spend(ROOT,config)),
            'stage_cap_usd':config['stage_cap_usd'],'shared_cap_usd':config['shared_cap_usd']})
        if not args.live:
            print('Six cases passed offline preflight; no API calls');return
        if (OUT/'STOP').exists():raise ValueError('Stage STOP exists; review required')
        if args.rounds>1:
            gate=read(OUT/'initial_review.json')
            if not gate.get('approved_for_trajectory'):raise ValueError('Initial review required')
            for name,digest in gate['initial_response_hashes'].items():
                first=next(e for e in read_rows(ROOT/name) if e.get('raw_response'))
                if hashlib.sha256(first['raw_response'].encode()).hexdigest()!=digest:raise ValueError('Reviewed response changed')
        frozen={'config':config,'sources':source_hashes()};path=OUT/'live_contract.json'
        if path.exists():
            if read(path)!=frozen:raise ValueError('Live contract changed')
        else:
            write_json_atomic(path,frozen)
            for name in frozen['sources']:
                dest=OUT/'source_archive'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
        for round_index in range(args.rounds):
            active=0
            for bundle in bundles:
                if (OUT/'STOP').exists():print('Cooperative stage stop; no next API call');return
                cid=bundle.case['request']['request_id'];folder=OUT/'live'/cid
                existing=read(folder/'session.json') if (folder/'session.json').exists() else None
                if existing and existing['status'] in TERMINAL:
                    if existing['status'] in ('invalid_output_stop','budget_exhausted'):
                        (OUT/'STOP').write_text(existing['status']+' '+cid+'\n');return
                    continue
                active+=1
                slots=len(read_rows(folder/'results.jsonl')) if existing else 1
                client=StageClient(ROOT,config,OUT/'ledger.jsonl',cid)
                result=run_case(bundle,client,folder,config,resume=existing is not None,
                    pause_after_slots=min(slots+1,config['max_ml_slots']))
                print(json.dumps(summary(config)),flush=True)
                if result['status'] in ('invalid_output_stop','budget_exhausted'):
                    write_json_atomic(OUT/'stage_halt.json',{'case_id':cid,'reason':result['status'],
                        'remaining_cases_not_started':True,'round':round_index+1})
                    (OUT/'STOP').write_text(result['status']+' '+cid+'\n');return
            if not active:break
        summary(config)


if __name__=='__main__':main()
