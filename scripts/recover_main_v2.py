"""Explicit recovery in a new segment, retaining the failed request reservation."""
import sys,json
from pathlib import Path
from contextlib import ExitStack
import fcntl
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.rebenchmark_main_v2 import BASE,b
from scripts.selection_v2.client import RequestBudgetClient

def main():
    contract=b.read(BASE/'extension_contract.json');old=b.read_rows(BASE/'ledger.jsonl')
    assert len(old)==1 and old[0]['status']=='unknown'
    assert b.read(BASE/'last_api_error.json')['type']=='APIConnectionError'
    stage=BASE/'recovery_01';stage.mkdir(exist_ok=True)
    config={**contract['config'],'prior_ledgers':[*contract['config']['prior_ledgers'],{'path':str((BASE/'ledger.jsonl').relative_to(ROOT)),'sha256':b.sha(BASE/'ledger.jsonl')}]}
    frozen={'config':config,'source_sha256':b.sha(Path(__file__)),'original_contract_sha256':b.sha(BASE/'extension_contract.json'),
            'disposition':'Explicit connection-error recovery; old reservation retained in study and affected case; never claimed free.'}
    if (stage/'contract.json').exists():assert b.read(stage/'contract.json')==frozen
    else:b.write_json_atomic(stage/'contract.json',frozen);(stage/'source.py').write_bytes(Path(__file__).read_bytes())
    with ExitStack() as stack:
        for p in sorted({(ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']}|{stage/'.lock'}):
            f=stack.enter_context(p.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for row in contract['runs']:
            cid=row['case_id'];parent=ROOT/row['parent'];folder=stage/'extensions'/cid/'llm_agent'
            if folder.exists():raise ValueError('Inspect existing recovery before any retry')
            unknown=float(b.spend([c for c in old if c['session']==cid+':llm_agent']))
            remaining=row['cap_usd']-row['upper_usd']-unknown
            client=RequestBudgetClient(ROOT,config,stage/'ledger.jsonl',cid+':llm_agent',profile=b.read(ROOT/'artifacts/week7/model_selection_v2/profiles.json')['reference'],case_cap=remaining);client.method='llm_agent'
            bundle=b.runtime.load_case(cid);folder.mkdir(parents=True)
            for name in ['results.jsonl','committed.json','api_calls.jsonl','system_prompt.txt','response_schema.json','dataset_summary.json']:(folder/name).write_bytes((parent/name).read_bytes())
            entries=b.read_rows(parent/'decisions.jsonl');assert entries[-1]['status']=='api_failed' and not entries[-1].get('response_id')
            (folder/'decisions.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in entries[:-1]))
            manifest=b.read(parent/'session.json');manifest['status']='paused';manifest['contract']['settings']=b.make_agent(bundle,client).session_metadata();b.write_json_atomic(folder/'session.json',manifest)
            print('Recovery',cid,'remaining',remaining,flush=True)
            try:print(json.dumps(b.runner.run_case(bundle,client,folder,config,resume=True)),flush=True)
            finally:
                rows=b.read_rows(stage/'ledger.jsonl');b.write_json_atomic(BASE/'cost.json',{'known_usd':float(b.spend(rows,False)),
                    'upper_usd':float(b.spend(old)+b.spend(rows)),'study_upper_usd':float(b.prior_spend(ROOT,config)+b.spend(rows))})

if __name__=='__main__':main()
