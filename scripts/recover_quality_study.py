"""Explicit infrastructure continuation; keep unknown reservations within the old cap."""
import sys,json,argparse,fcntl
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_quality_study import freeze,full_run,repair_run
from scripts.run_quality_study_observed import ObservedClient
from scripts.quality_study_v1.repeated import BASE as PARENT,RepeatedExecutor
from scripts.matched_v1.data import bundle
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend,amount
from src.schemas import ExperimentResult
from src.storage import write_json_atomic,get_best_so_far
BASE=ROOT/'artifacts/quality_study_recovery_v1'

def prepare(index):
    c=freeze();s=c['sessions'][index];source=PARENT/'sessions'/s['id']
    state=read(source/'state.json');ledger=source/'ledger.jsonl';rows=read_rows(ledger)
    if not s['cap_usd'] or (source/'selection.json').exists():raise ValueError('Only interrupted LLM session eligible')
    if not rows or rows[-1]['status']!='unknown' or any(r['status']!='response' for r in rows[:-1]):raise ValueError('Unexpected parent ledger')
    if state['events'][-1]['status']!='requesting' or read(source/'last_api_error.json')['type']!='RateLimitError':raise ValueError('Not an interrupted HTTP rate/quota error')
    remaining=amount(s['cap_usd'])-spend(rows)
    if remaining<0:raise ValueError('Parent exceeds original cap')
    config={'prior_ledgers':[{'path':str(ledger.relative_to(ROOT)),'sha256':sha(ledger)}],
        'stage_cap_usd':float(remaining),'shared_cap_usd':s['cap_usd'],
        'max_stage_api_attempts':46-len(rows),'model':c['model'],
        'max_output_tokens':2000 if state.get('phase')=='repair' else 4000,'api_timeout_seconds':300}
    sources={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/run_quality_study_observed.py']}
    contract={'session':s,'parent_state_sha256':sha(source/'state.json'),'parent_ledger_sha256':sha(ledger),
        'parent_contract_sha256':sha(PARENT/'contract.json'),'sources':sources,'config':config,
        'parent_result_count':len(state['results']),'parent_event_count':len(state['events']),
        'failed_event_index':len(state['events'])-1,'failed_request':state['events'][-1],
        'disposition':'Preserve original failed request and its full reservation; resume exact remaining history in a new segment; no new case allowance'}
    return c,s,source,state,rows,config,contract

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--session',type=int,required=True,choices=range(63));parser.add_argument('--live',action='store_true');args=parser.parse_args()
    c,s,source,state,rows,config,contract=prepare(args.session)
    folder=BASE/'sessions'/s['id'];folder.mkdir(parents=True,exist_ok=True);cp=folder/'contract.json'
    if cp.exists() and read(cp)!=contract:raise ValueError('Recovery protocol changed')
    write_json_atomic(cp,contract)
    for name in contract['sources']:
        dest=folder/'source_archive'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
    if not args.live:
        print(json.dumps({'session':s['id'],'slots_left':24-len(state['results']),'remaining_usd':config['stage_cap_usd'],'unknown_reservation_retained':rows[-1]['reserved_usd'],'api_calls':0}));return
    with (folder/'.lock').open('a') as lock, (source/'.lock').open('a') as parent_lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(parent_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (folder/'selection.json').exists():print('Recovery already selected');return
        path=folder/'state.json'
        if not path.exists():
            state['events']=state['events'][:-1]
            state['infrastructure_parent_state_sha256']=contract['parent_state_sha256']
            write_json_atomic(path,state)
        state=read(path);case=next(x for x in c['cases'] if x['case_id']==s['case_id']);b=bundle(case['data_id'],case['seed'])
        execute=RepeatedExecutor(case,b);initial=ExperimentResult.from_dict(state['results'][0])
        try:
            if state.get('phase','normal')=='normal':
                client=ObservedClient(ROOT,config,folder/'ledger.jsonl',s['id'],profile=c['profile'],case_cap=config['stage_cap_usd'])
                state=full_run(s,case,b,initial,folder,client,executor=execute)
                if state['status']=='invalid_output_stop':
                    state.update(status='running',phase='repair',event_prefix_count=len(state['events']));write_json_atomic(path,state)
            if state.get('phase')=='repair' and state['status']=='running':
                client=ObservedClient(ROOT,{**config,'max_output_tokens':2000},folder/'ledger.jsonl',s['id'],profile=c['profile'],case_cap=config['stage_cap_usd'])
                repair_run(s,case,b,initial,folder,client,executor=execute)
        finally:
            extra=read_rows(folder/'ledger.jsonl')
            write_json_atomic(folder/'cost.json',{'known_usage_usd':float(spend(rows+extra,False)),
                'budget_usd_including_unknown':float(spend(rows+extra)),'original_cap_usd':s['cap_usd'],
                'additional_usage_usd':float(spend(extra,False)),'old_unknown_reservation_usd':rows[-1]['reserved_usd']})
        state=read(path);best=get_best_so_far([ExperimentResult.from_dict(r) for r in state['results']])
        write_json_atomic(folder/'selection.json',{'session':s,'state_sha256':sha(path),
            'contract_sha256':sha(PARENT/'contract.json'),'recovery_contract_sha256':sha(cp),
            'selected_config':best.config.to_dict(),'search_repeated_cv':best.mean_cv_macro_f1,'test_access':False})
        print('Recovered',s['id'],state['status'],len(state['results']),flush=True)

if __name__=='__main__':main()
