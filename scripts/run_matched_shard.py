"""Disjoint per-case ledgers for bounded concurrency after the first pair passes audit.

Each session belongs to exactly one ledger; shard caps sum to the authorized
matrix total. This does not change the frozen Agent or its per-session caps.
"""
import sys
import argparse
import fcntl
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_matched_feedback import freeze
from scripts.matched_v1.data import BASE,bundle
from scripts.matched_v1.runner import run_llm,TERMINAL
from scripts.selection_v2.client import RequestBudgetClient
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.schemas import ExperimentResult
from src.storage import write_json_atomic


def allocation(matrix):
    llm=[s for s in matrix['sessions'] if s['method'] in ('with_feedback','without_feedback')]
    first=llm[:2]
    shards={c['case_id']:[s for s in llm[2:] if s['case_id']==c['case_id']] for c in matrix['cases']}
    ids=[s['id'] for s in first]+[s['id'] for rows in shards.values() for s in rows]
    if len(ids)!=36 or len(set(ids))!=36:raise ValueError('Overlapping or missing allocation')
    total=sum(s['cap_usd'] for s in first)+sum(s['cap_usd'] for rows in shards.values() for s in rows)
    if abs(total-matrix['total_session_caps_usd'])>1e-9:raise ValueError('Allocation exceeds approved matrix')
    return first,shards


def main():
    p=argparse.ArgumentParser();p.add_argument('--case',required=True);p.add_argument('--live',action='store_true');args=p.parse_args()
    matrix,contract=freeze();first,shards=allocation(matrix)
    gate=read(BASE/'stage1_audit.json')
    if not gate['passed'] or gate['runtime_contract_sha256']!=sha(BASE/'runtime_contract.json'):
        raise ValueError('First pair technical gate missing')
    if gate['ledger_sha256']!=sha(BASE/'ledger.jsonl'):raise ValueError('Initial ledger changed after gate')
    for s in first:
        if read(BASE/'sessions'/s['id']/'state.json')['status'] not in TERMINAL:raise ValueError('Initial session unfinished')
    for r in read_rows(BASE/'ledger.jsonl'):
        if r['session'] not in {s['id'] for s in first}:raise ValueError('Session charged to two ledgers')
    sessions=shards[args.case]
    shard=BASE/'shards'/args.case;shard.mkdir(parents=True,exist_ok=True)
    cap=round(sum(s['cap_usd'] for s in sessions),8)
    config={**contract['config'],'stage_cap_usd':cap,'shared_cap_usd':cap,
            'max_stage_api_attempts':len(sessions)*23*2}
    partition={'matrix_sha256':sha(BASE/'matrix.json'),'runtime_contract_sha256':sha(BASE/'runtime_contract.json'),
               'orchestrator_sha256':sha(Path(__file__)),'sessions':sessions,'config':config,
               'initial_pair_sessions':[s['id'] for s in first]}
    cp=shard/'contract.json'
    if cp.exists():
        if read(cp)!=partition:raise ValueError('Shard changed')
    else:write_json_atomic(cp,partition)
    if not args.live:print(args.case,len(sessions),cap);return
    with (shard/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        case=next(c for c in matrix['cases'] if c['case_id']==args.case)
        b=bundle(case['data_id'],case['seed'])
        if b['data']!=case['data'] or b['split']!=case['split']:raise ValueError('Data changed')
        initial=ExperimentResult.from_dict(read(BASE/'initial'/case['case_id']/'result.json'))
        for s in sessions:
            folder=BASE/'sessions'/s['id'];path=folder/'state.json'
            if path.exists() and read(path)['status'] in TERMINAL:continue
            client=RequestBudgetClient(ROOT,config,shard/'ledger.jsonl',s['id'],profile=contract['profile'],case_cap=s['cap_usd'])
            print('Start',s['id'],flush=True)
            try:
                result=run_llm(s,case,b,initial,folder,client)
                print('End',s['id'],result['status'],len(result['results']),flush=True)
            finally:
                rows=read_rows(shard/'ledger.jsonl')
                write_json_atomic(shard/'cost.json',{'usage_usd':float(spend(rows,False)),
                                  'budget_usd':float(spend(rows)),'shard_cap_usd':cap})


if __name__=='__main__':main()
