"""No restart: preserve stopped prefix, spend only its remaining original allowance."""
import sys,json,argparse,fcntl
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_planning_v7 import freeze
from scripts.planning_v7.repeated import BASE as PARENT,RepeatedExecutor
from scripts.planning_v7_repair.runner import run_llm
from scripts.matched_v1.data import bundle
from scripts.grounded_suite import read,sha
from scripts.grounded_runtime.budget import spend,amount
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from src.schemas import ExperimentResult
from src.storage import write_json_atomic,get_best_so_far
BASE=ROOT/'artifacts/planning_v7_repair'


def main():
    p=argparse.ArgumentParser();p.add_argument('--session',type=int,required=True,choices=range(15));p.add_argument('--live',action='store_true');args=p.parse_args()
    original=freeze();s=original['sessions'][args.session];source=PARENT/'sessions'/s['id'];state=read(source/'state.json')
    if not s['cap_usd'] or state['status']!='invalid_output_stop':raise ValueError('Only invalid-output LLM stops eligible; never retry quality/budget outcomes')
    ledger=source/'ledger.jsonl';rows=read_rows(ledger)
    if any(r['status']!='response' or r.get('budget_anomaly') for r in rows):raise ValueError('Unresolved parent usage')
    remaining=float(amount(s['cap_usd'])-spend(rows));attempts_left=original['max_api_calls_per_session']-len(rows)
    folder=BASE/'sessions'/s['id'];folder.mkdir(parents=True,exist_ok=True)
    config={'prior_ledgers':[{'path':str(ledger.relative_to(ROOT)),'sha256':sha(ledger)}],
       'stage_cap_usd':remaining,'shared_cap_usd':s['cap_usd'],'max_stage_api_attempts':attempts_left,
       'model':original['model'],'max_output_tokens':2000,'api_timeout_seconds':300}
    sources={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),*sorted((ROOT/'scripts/planning_v7_repair').glob('*.py'))]}
    contract={'session':s,'parent_contract_sha256':sha(PARENT/'contract.json'),'parent_state_sha256':sha(source/'state.json'),
              'parent_ledger_sha256':sha(ledger),'config':config,'sources':sources,'original_max_slots':24,
              'parent_result_count':len(state['results']),'parent_event_count':len(state['events']),
              'eligibility':'invalid_output_stop only, irrespective of scores; no new session allowance',
              'scope':'versioned repair continuation, not a fresh independent search'}
    cp=folder/'contract.json'
    if cp.exists() and read(cp)!=contract:raise ValueError('Repair contract changed')
    write_json_atomic(cp,contract)
    if not args.live:print(json.dumps({'remaining_budget_usd':remaining,'slots_left':24-len(state['results']),'api_calls':0}));return
    with (folder/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        path=folder/'state.json'
        if not path.exists():
            state.update(status='running',event_prefix_count=len(state['events']),repair_parent_state_sha256=sha(source/'state.json'))
            write_json_atomic(path,state)
        case=next(x for x in original['cases'] if x['case_id']==s['case_id']);b=bundle(case['data_id'],case['seed'])
        execute=RepeatedExecutor(case,b);initial=ExperimentResult.from_dict(read(source/'state.json')['results'][0])
        client=RequestBudgetClient(ROOT,config,folder/'ledger.jsonl',s['id'],profile=original['profile'],case_cap=remaining)
        try:out=run_llm(s,case,b,initial,folder,client,executor=execute)
        finally:
            extra=read_rows(folder/'ledger.jsonl')
            write_json_atomic(folder/'cost.json',{'parent_usage_usd':float(spend(rows,False)),'additional_usage_usd':float(spend(extra,False)),
              'combined_usage_usd':float(spend(rows+extra,False)),'combined_budget_usd':float(spend(rows+extra)),
              'original_case_cap_usd':s['cap_usd'],'additional_responses':len(extra)})
        winner=get_best_so_far([ExperimentResult.from_dict(r) for r in out['results']])
        write_json_atomic(folder/'selection.json',{'session':s,'state_sha256':sha(path),'repair_contract_sha256':sha(cp),
              'selected_config':winner.config.to_dict(),'search_repeated_cv':winner.mean_cv_macro_f1,'test_access':False})
        print(out['status'],len(out['results']),winner.mean_cv_macro_f1,flush=True)

if __name__=='__main__':main()
