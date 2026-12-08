"""Expanded fixed matrix; import every pilot outcome, never just the good ones."""
import sys,json,argparse,fcntl
from pathlib import Path
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_planning_v7 import freeze as freeze_pilot
from scripts.planning_v7.repeated import BASE as PILOT
from scripts.repair_planning_v7 import BASE as REPAIR
from scripts.matched_v1.data import BASE as OLD,bundle
from scripts.planning_v7.runner import run_llm as full_run
from scripts.planning_v7_repair.runner import run_llm as repair_run
from scripts.quality_study_v1.repeated import BASE,RepeatedExecutor
from scripts.selection_v2.client import RequestBudgetClient
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.schemas import ExperimentResult
from src.storage import write_json_atomic,get_best_so_far
import importlib.util


def freeze():
    pilot=freeze_pilot();matrix=read(OLD/'matrix.json')
    paths=[Path(__file__),*sorted((ROOT/'scripts/quality_study_v1').glob('*.py')),*sorted((ROOT/'scripts/planning_v7_repair').glob('*.py'))]
    sources={**pilot['sources'],**{str(p.relative_to(ROOT)):sha(p) for p in paths}}
    imported=[]
    for s in pilot['sessions']:
        origin=REPAIR/'sessions'/s['id'] if (REPAIR/'sessions'/s['id']/'selection.json').exists() else PILOT/'sessions'/s['id']
        receipts=[PILOT/'sessions'/s['id']/'ledger.jsonl'] if s['cap_usd'] else []
        if origin.is_relative_to(REPAIR):receipts.append(origin/'ledger.jsonl')
        imported.append({'session':s,'source':str(origin.relative_to(ROOT)),'state_sha256':sha(origin/'state.json'),
                         'selection_sha256':sha(origin/'selection.json'),
                         'ledgers':{str(p.relative_to(ROOT)):sha(p) for p in receipts}})
    imported_ids={x['session']['id'] for x in imported};remaining=[s for s in matrix['sessions'] if s['id'] not in imported_ids]
    contract={'version':'expanded-v7-with-invalid-output-repair','cases':matrix['cases'],'sessions':matrix['sessions'],
              'sources':sources,'imported':imported,'new_sessions':remaining,'model':pilot['model'],'profile':pilot['profile'],
              'max_slots':24,'max_api_calls_per_session':46,'normal_output_tokens':4000,'repair_output_tokens':2000,
              'repair_trigger':'four consecutive rejected outputs for a turn; continue remaining slots using candidate menu; same ledger/cap',
              'search_folds':'primary split seed per case, plus 731 and 991: 9 folds',
              'final_selection':'highest nine-fold mean, first on exact ties','audit_cv_seeds':[1103,2207],
              'scope':'development replication, not independent test','test_access':False,
              'matrix_cap_usd':matrix['total_session_caps_usd'],
              'new_session_caps_usd':round(sum(s['cap_usd'] for s in remaining),8),
              'authorization_basis':'user requested continued quality fixes and adequate testing within established per-case caps; staged expansion announced'}
    cp=BASE/'contract.json'
    if cp.exists():
        if read(cp)!=contract:raise ValueError('Expanded study changed')
    else:
        write_json_atomic(cp,contract)
        for name in sources:
            dest=BASE/'source_archive'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
    return contract


def import_pilot(c):
    for item in c['imported']:
        s=item['session'];dest=BASE/'sessions'/s['id'];origin=ROOT/item['source']
        if sha(origin/'state.json')!=item['state_sha256'] or sha(origin/'selection.json')!=item['selection_sha256']:raise ValueError('Pilot changed')
        st=read(origin/'state.json');st['phase']='repair' if 'event_prefix_count' in st else 'normal'
        path=dest/'state.json'
        if path.exists() and read(path)!=st:raise ValueError('Imported state changed')
        write_json_atomic(path,st);receipts=[]
        for name,digest in item['ledgers'].items():
            if sha(ROOT/name)!=digest:raise ValueError('Pilot ledger changed')
            receipts.extend(read_rows(ROOT/name))
        if s['cap_usd']:
            assert len({r['response_id'] for r in receipts})==len(receipts) and float(spend(receipts))<=s['cap_usd']+1e-12
            (dest/'ledger.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in receipts))
        old=read(origin/'selection.json')
        selected={'session':s,'state_sha256':sha(path),'contract_sha256':sha(BASE/'contract.json'),
           'selected_config':old['selected_config'],'search_repeated_cv':old['search_repeated_cv'],'imported_from':item['source'],'test_access':False}
        write_json_atomic(dest/'selection.json',selected)
        initial=BASE/'initial'/s['case_id']/'result.json';raw=read(PILOT/'initial'/s['case_id']/'result.json')
        if initial.exists() and read(initial)!=raw:raise ValueError('Initial import differs')
        write_json_atomic(initial,raw)
    # Import all pilot component measurements, with source binding and role tag rename.
    for path in (PILOT/'cache').glob('*/*.json'):
        if path.name.endswith('.provenance.json'):continue
        new=BASE/'cache'/path.parent.name/path.name.replace('_search42.json','_primary.json')
        if new.exists() and read(new)!=read(path):raise ValueError('Pilot cache changed')
        write_json_atomic(new,read(path));write_json_atomic(new.with_suffix('.provenance.json'),{'reused_from':str(path.relative_to(ROOT)),'sha256':sha(path)})
    write_json_atomic(BASE/'import_manifest.json',{'contract_sha256':sha(BASE/'contract.json'),'imported_sessions':len(c['imported']),
                   'api_calls_in_import':0,'original_receipts_retained':True})


def main():
    p=argparse.ArgumentParser();p.add_argument('--session',type=int,choices=range(63));p.add_argument('--run',action='store_true');p.add_argument('--live',action='store_true');p.add_argument('--import-pilot',action='store_true');args=p.parse_args()
    c=freeze()
    if args.import_pilot:import_pilot(c)
    if not args.run:
        print(json.dumps({'total_sessions':63,'imported_sessions':15,'new_sessions':48,'new_llm_sessions':30,'new_cpu_sessions':18,'new_max_usd':c['new_session_caps_usd'],'api_calls':0}));return
    if not (BASE/'import_manifest.json').exists():raise ValueError('Import pilot first')
    if args.session is None:raise ValueError('Choose session')
    s=c['sessions'][args.session];folder=BASE/'sessions'/s['id'];folder.mkdir(parents=True,exist_ok=True)
    if s['cap_usd'] and not args.live:raise ValueError('--live required')
    if s['id'] in {x['session']['id'] for x in c['imported']}:print('Imported completed session; no rerun');return
    with (folder/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (folder/'selection.json').exists():print('Already selected');return
        case=next(x for x in c['cases'] if x['case_id']==s['case_id']);b=bundle(case['data_id'],case['seed'])
        if b['data']!=case['data'] or b['split']!=case['split']:raise ValueError('Data changed')
        execute=RepeatedExecutor(case,b);ip=BASE/'initial'/case['case_id']/'result.json';ip.parent.mkdir(parents=True,exist_ok=True)
        with ip.with_suffix('.lock').open('a') as ilock:
            fcntl.flock(ilock,fcntl.LOCK_EX)
            if not ip.exists():
                cfg=ExperimentResult.from_dict(read(OLD/'initial'/case['case_id']/'result.json')).config
                write_json_atomic(ip,execute(cfg).to_dict())
        initial=ExperimentResult.from_dict(read(ip))
        if initial.status!='success':raise ValueError('Initial failed')
        path=folder/'state.json'
        if s['cap_usd']:
            cfg={'prior_ledgers':[],'stage_cap_usd':s['cap_usd'],'shared_cap_usd':s['cap_usd'],'max_stage_api_attempts':46,'model':c['model'],'max_output_tokens':4000,'api_timeout_seconds':300}
            try:
                st=read(path) if path.exists() else None
                if not st or st.get('phase','normal')=='normal':
                    client=RequestBudgetClient(ROOT,cfg,folder/'ledger.jsonl',s['id'],profile=c['profile'],case_cap=s['cap_usd'])
                    st=full_run(s,case,b,initial,folder,client,executor=execute)
                    if st['status']=='invalid_output_stop':
                        st.update(status='running',phase='repair',event_prefix_count=len(st['events']));write_json_atomic(path,st)
                if st.get('phase')=='repair' and st['status']=='running':
                    cfg={**cfg,'max_output_tokens':2000};client=RequestBudgetClient(ROOT,cfg,folder/'ledger.jsonl',s['id'],profile=c['profile'],case_cap=s['cap_usd'])
                    repair_run(s,case,b,initial,folder,client,executor=execute)
            finally:
                rows=read_rows(folder/'ledger.jsonl');write_json_atomic(folder/'cost.json',{'usage_usd':float(spend(rows,False)),'budget_usd':float(spend(rows)),'cap_usd':s['cap_usd'],'responses':len(rows)})
        else:
            spec=importlib.util.spec_from_file_location('expanded_baseline',ROOT/'scripts/run_matched_baselines.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.run_experiment=execute
            module.run(s,case,b,initial,folder)
        state=read(path);best=get_best_so_far([ExperimentResult.from_dict(r) for r in state['results']])
        selected={'session':s,'state_sha256':sha(path),'contract_sha256':sha(BASE/'contract.json'),'selected_config':best.config.to_dict(),'search_repeated_cv':best.mean_cv_macro_f1,'test_access':False}
        write_json_atomic(folder/'selection.json',selected);print('End',s['id'],state['status'],len(state['results']),best.mean_cv_macro_f1,flush=True)

if __name__=='__main__':main()
