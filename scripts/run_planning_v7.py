"""Fixed repeated-CV development matrix: six LLM sessions plus nine CPU controls."""
import sys,json,argparse,fcntl,importlib.util
from pathlib import Path
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_planning_v6 import freeze as freeze_v6,OLD
from scripts.matched_v1.data import bundle
from scripts.planning_v7.repeated import BASE,RepeatedExecutor
from scripts.planning_v7.runner import run_llm,TERMINAL
from scripts.selection_v2.client import RequestBudgetClient
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.schemas import ExperimentResult
from src.storage import write_json_atomic,get_best_so_far


def freeze():
    v6=freeze_v6();m=read(OLD/'matrix.json');cases=v6['cases']
    sessions=[s for c in cases for s in m['sessions'] if s['case_id']==c['case_id'] and s['repeat']==1]
    assert len(sessions)==15
    sources={**v6['sources'],**{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),*sorted((ROOT/'scripts/planning_v7').glob('*.py')),ROOT/'scripts/run_matched_baselines.py',ROOT/'scripts/matched_v2/decision.py']}}
    # Freeze every prior source result that may seed the pure-CPU cache.
    parents=[OLD,ROOT/'artifacts/planning_v6_development']
    cache_inputs={str(p.relative_to(ROOT)):sha(p) for root in parents for c in cases for p in (root/'sessions'/c['case_id']).rglob('state.json')}
    contract={'version':'full-config-repeated-cv-v7-development','cases':cases,'sessions':sessions,
              'sources':sources,'cache_source_states':cache_inputs,'model':v6['model'],'profile':v6['profile'],
              'max_output_tokens':4000,'max_api_calls_per_session':46,'max_slots':24,
              'search_cv_seeds':[42,731,991],'final_selection':'highest mean over all nine search folds; first on exact ties',
              'audit_cv_seeds':[1103,2207],'audit_use':'post-selection development measurement only, no tuning/selection',
              'total_llm_caps_usd':round(sum(s['cap_usd'] for s in sessions),8),'test_access':False,
              'authorization_basis':'user requested continued repairs/tests within established case caps; staged development, six new LLM sessions; separate from old ledgers'}
    p=BASE/'contract.json'
    if p.exists():
        if read(p)!=contract:raise ValueError('Frozen v7 study changed')
    else:
        write_json_atomic(p,contract)
        for name in sources:
            dest=BASE/'source_archive'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
    return contract


def main():
    p=argparse.ArgumentParser();p.add_argument('--session',type=int,choices=range(15));p.add_argument('--run',action='store_true');p.add_argument('--live',action='store_true');p.add_argument('--recover-cpu',action='store_true');args=p.parse_args()
    c=freeze()
    if not args.run:
        print(json.dumps({'sessions':[(i,s['id'],s['cap_usd']) for i,s in enumerate(c['sessions'])],'llm_cap_usd':c['total_llm_caps_usd'],'api_calls':0}));return
    if args.session is None:raise ValueError('Choose one session')
    s=c['sessions'][args.session]
    if s['cap_usd'] and not args.live:raise ValueError('LLM execution requires --live')
    folder=BASE/'sessions'/s['id'];folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        path=folder/'state.json'
        if path.exists() and read(path)['status'] in TERMINAL:print('Already terminal',s['id']);return
        case=next(x for x in c['cases'] if x['case_id']==s['case_id']);b=bundle(case['data_id'],case['seed'])
        if b['split']!=case['split'] or b['data']!=case['data']:raise ValueError('Data changed')
        execute=RepeatedExecutor(case,b)
        initial=ExperimentResult.from_dict(read(OLD/'initial'/case['case_id']/'result.json'))
        initial_path=BASE/'initial'/case['case_id']/'result.json';initial_path.parent.mkdir(parents=True,exist_ok=True)
        with initial_path.with_suffix('.lock').open('a') as ilock:
            fcntl.flock(ilock,fcntl.LOCK_EX)
            if not initial_path.exists():write_json_atomic(initial_path,execute(initial.config).to_dict())
        initial=ExperimentResult.from_dict(read(initial_path))
        if initial.status!='success':raise ValueError('Initial repeated CV failed')
        if s['cap_usd']:
            cfg={'prior_ledgers':[],'stage_cap_usd':s['cap_usd'],'shared_cap_usd':s['cap_usd'],'max_stage_api_attempts':c['max_api_calls_per_session'],'model':c['model'],'max_output_tokens':c['max_output_tokens'],'api_timeout_seconds':300}
            client=RequestBudgetClient(ROOT,cfg,folder/'ledger.jsonl',s['id'],profile=c['profile'],case_cap=s['cap_usd'])
            try:run_llm(s,case,b,initial,folder,client,executor=execute,recover_cpu=args.recover_cpu)
            finally:
                rows=read_rows(folder/'ledger.jsonl');write_json_atomic(folder/'cost.json',{'usage_usd':float(spend(rows,False)),'budget_usd':float(spend(rows)),'cap_usd':s['cap_usd'],'requests':len(rows)})
        else:
            # Isolated module instance; frozen baseline implementation stays untouched.
            spec=importlib.util.spec_from_file_location('v7_cpu_baselines',ROOT/'scripts/run_matched_baselines.py')
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.run_experiment=execute
            module.run(s,case,b,initial,folder,recover_cpu=args.recover_cpu)
        state=read(path);winner=get_best_so_far([ExperimentResult.from_dict(r) for r in state['results']])
        selection={'session':s,'state_sha256':sha(path),'contract_sha256':sha(BASE/'contract.json'),'selected_config':winner.config.to_dict(),'search_repeated_cv':winner.mean_cv_macro_f1,'test_access':False}
        dest=folder/'selection.json'
        if dest.exists() and read(dest)!=selection:raise ValueError('Final selection changed')
        write_json_atomic(dest,selection);print('End',s['id'],state['status'],len(state['results']),winner.mean_cv_macro_f1,flush=True)

if __name__=='__main__':main()
