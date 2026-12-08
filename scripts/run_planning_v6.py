"""Bounded six-session development pilot. No test evaluation or automatic expansion."""
import sys,json,argparse,fcntl
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.matched_v1.data import BASE as OLD,bundle
from scripts.planning_v6.runner import run_llm,TERMINAL
from scripts.selection_v2.client import RequestBudgetClient
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.schemas import ExperimentResult
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/planning_v6_development'


def freeze():
    old=read(OLD/'matrix.json');runtime=read(OLD/'runtime_contract.json')
    cases=[c for c in old['cases'] if c['seed']==42]
    sessions=[s for s in old['sessions'] if s['case_id'] in {c['case_id'] for c in cases} and s['repeat']==1 and s['method'] in ('with_feedback','without_feedback')]
    assert len(sessions)==6 and len({s['id'] for s in sessions})==6
    paths=set(runtime['sources'])|{'scripts/run_planning_v6.py','scripts/planning_v6/__init__.py','scripts/planning_v6/decision.py','scripts/planning_v6/runner.py'}
    contract={'version':'candidate-planning-v6-dev','cases':cases,'sessions':sessions,
              'sources':{p:sha(ROOT/p) for p in sorted(paths)},'model':runtime['config']['model'],
              'profile':runtime['profile'],'max_output_tokens':4000,'max_slots':24,
              'max_api_calls_per_session':46,'per_turn_rejections_stop':4,
              'total_session_caps_usd':round(sum(s['cap_usd'] for s in sessions),8),
              'authorization_basis':'user requested continuing fixes and tests within established per-case caps; six-session bounded development stage announced before execution',
              'test_access':False,'evaluation':'development CV and fixed two-split shortlist confirmation; historical tests already seen'}
    path=BASE/'contract.json'
    if path.exists():
        if read(path)!=contract:raise ValueError('Frozen development contract changed')
    else:
        write_json_atomic(path,contract)
        for name in contract['sources']:
            dest=BASE/'source_archive'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
    return contract


def main():
    p=argparse.ArgumentParser();p.add_argument('--session',type=int,choices=range(6));p.add_argument('--live',action='store_true');p.add_argument('--recover-cpu',action='store_true');args=p.parse_args()
    contract=freeze()
    if not args.live:
        print(json.dumps({'preflight':'ok','sessions':len(contract['sessions']),'total_max_usd':contract['total_session_caps_usd'],'api_calls':0}));return
    if args.session is None:raise ValueError('Choose exactly one fixed session index')
    session=contract['sessions'][args.session];folder=BASE/'sessions'/session['id'];folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        path=folder/'state.json'
        if path.exists() and read(path)['status'] in TERMINAL:print('Already terminal',session['id']);return
        case=next(c for c in contract['cases'] if c['case_id']==session['case_id']);b=bundle(case['data_id'],case['seed'])
        if b['data']!=case['data'] or b['split']!=case['split']:raise ValueError('Data changed')
        initial=ExperimentResult.from_dict(read(OLD/'initial'/case['case_id']/'result.json'))
        cfg={'prior_ledgers':[],'stage_cap_usd':session['cap_usd'],'shared_cap_usd':session['cap_usd'],
             'max_stage_api_attempts':contract['max_api_calls_per_session'],'model':contract['model'],
             'max_output_tokens':contract['max_output_tokens'],'api_timeout_seconds':300}
        client=RequestBudgetClient(ROOT,cfg,folder/'ledger.jsonl',session['id'],profile=contract['profile'],case_cap=session['cap_usd'])
        print('Start',session['id'],flush=True)
        try:
            state=run_llm(session,case,b,initial,folder,client,recover_cpu=args.recover_cpu)
            print('End',state['status'],len(state['results']),flush=True)
        finally:
            rows=read_rows(folder/'ledger.jsonl')
            write_json_atomic(folder/'cost.json',{'usage_usd':float(spend(rows,False)),'budget_usd':float(spend(rows)),
                   'cap_usd':session['cap_usd'],'requests':len(rows),'contract_sha256':sha(BASE/'contract.json')})

if __name__=='__main__':main()
