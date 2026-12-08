"""Complete only three old QSAR budget stops, keeping all measured prefixes."""
import argparse,json,sys
from contextlib import ExitStack
from pathlib import Path
import fcntl
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.rebenchmark_main_v2 import BASE,OLD,audit,b
from scripts.selection_v2.client import RequestBudgetClient
from scripts.main_benchmark_recovery import all_calls


def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');args=p.parse_args()
    config={**b.read(b.PLAN)['execution'],'api_timeout_seconds':300,'stage_cap_usd':.08,'max_stage_api_attempts':24,
      'prior_ledgers':[*b.read(ROOT/'artifacts/week7/model_selection_v2/extension_contract.json')['config']['prior_ledgers'],
        {'path':'artifacts/week7/model_selection_v2/ledger.jsonl','sha256':b.sha(ROOT/'artifacts/week7/model_selection_v2/ledger.jsonl')}]}
    assert abs(float(b.prior_spend(ROOT,config))-4.24144285)<1e-9
    cp=BASE/'extension_contract.json'
    if cp.exists():contract=b.read(cp)
    else:
        a=audit();pending=[r for r in a['runs'] if r['needs_extension']]
        assert len(pending)==3 and all(r['method']=='llm_agent' and r['dataset']=='openml_1494' for r in pending)
        contract={'config':config,'runs':pending,'analysis_before_sha256':b.sha(BASE/'analysis.json'),
          'sources':{str(p.relative_to(ROOT)):b.sha(p) for p in [Path(__file__),ROOT/'scripts/rebenchmark_main_v2.py',*list((ROOT/'scripts/selection_v2').glob('*.py'))]},
          'parent_files':{str(p.relative_to(ROOT)):b.sha(p) for r in pending for p in (ROOT/r['parent']).iterdir() if p.is_file()}}
        (BASE/'analysis_before.json').write_bytes((BASE/'analysis.json').read_bytes());b.write_json_atomic(cp,contract)
        for n in contract['sources']:
            dest=BASE/'source_archive'/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/n).read_bytes())
    assert config==contract['config']
    for n,d in {**contract['sources'],**contract['parent_files']}.items():assert b.sha(ROOT/n)==d,n
    print('Preflight passed: stage <= 0.08 USD; global <= 5 USD',flush=True)
    if not args.live:return
    with ExitStack() as stack:
        for p in sorted({(ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']}|{BASE/'.lock'}):
            f=stack.enter_context(p.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for row in contract['runs']:
            cid=row['case_id'];parent=ROOT/row['parent'];folder=BASE/'extensions'/cid/'llm_agent'
            if folder.exists():
                if (folder/'summary.json').exists() and b.read(folder/'summary.json')['status'] in b.TERMINAL:continue
                raise ValueError('Inspect interrupted extension before retry')
            entries=b.read_rows(parent/'decisions.jsonl')
            assert entries[-1]['status']=='api_failed' and not entries[-1].get('response_id')
            calls=[c for c in all_calls() if c['session']==cid+':llm_agent']
            assert all(c['status']=='response' for c in calls)
            assert {e['response_id'] for e in entries if e.get('response_id')}=={c['response_id'] for c in calls}
            profile=b.read(ROOT/'artifacts/week7/model_selection_v2/profiles.json')['reference']
            client=RequestBudgetClient(ROOT,config,BASE/'ledger.jsonl',cid+':llm_agent',profile=profile,case_cap=row['cap_usd']-row['upper_usd']);client.method='llm_agent'
            bundle=b.runtime.load_case(cid);folder.mkdir(parents=True)
            for name in ['results.jsonl','committed.json','api_calls.jsonl','system_prompt.txt','response_schema.json','dataset_summary.json']:
                (folder/name).write_bytes((parent/name).read_bytes())
            (folder/'decisions.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in entries[:-1]))
            manifest=b.read(parent/'session.json');manifest['status']='paused';manifest['contract']['settings']=b.make_agent(bundle,client).session_metadata()
            b.write_json_atomic(folder/'session.json',manifest)
            print('Extending',cid,flush=True)
            try:print(json.dumps(b.runner.run_case(bundle,client,folder,config,resume=True)),flush=True)
            finally:
                rows=b.read_rows(BASE/'ledger.jsonl');b.write_json_atomic(BASE/'cost.json',{'known_usd':float(b.spend(rows,False)),
                    'upper_usd':float(b.spend(rows)),'study_upper_usd':float(b.prior_spend(ROOT,config)+b.spend(rows))})

if __name__=='__main__':main()
