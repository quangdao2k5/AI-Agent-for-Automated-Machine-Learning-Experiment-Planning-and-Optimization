"""CPU-only correction of local duplicate sampling; old execution artifacts stay intact."""
import fcntl
import json
from pathlib import Path
import sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import main_benchmark as b

BASE=b.BASE/'local_tpe_v2'
EXTRA=['scripts/main_benchmark_tpe_completion.py','docs/MAIN_BENCHMARK_AMENDMENT_01.md']


def primary_folder(cid,method):
    return (BASE if method=='optuna_tpe' else b.BASE)/'sessions'/cid/method


def sources():return {**b.sources(),**{p:b.sha(ROOT/p) for p in EXTRA}}


def freeze():
    original=b.freeze();BASE.mkdir(parents=True,exist_ok=True)
    config={**original['plan']['execution'],'max_proposal_attempts':100}
    contract={'original_contract_sha256':b.sha(b.BASE/'contract.json'),'sources':sources(),
              'method':'optuna_tpe','case_ids':original['plan']['case_ids'],'config':config,'new_api_cost_usd':0}
    path=BASE/'contract.json'
    if path.exists():
        if b.read(path)!=contract:raise ValueError('Frozen TPE correction changed')
    else:
        b.write_json_atomic(path,contract)
        for name in contract['sources']:
            p=BASE/'source_archive'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
    return contract


def run():
    contract=freeze();b.runner.source_hashes=sources
    # This runner is restricted to a local client; no API client is constructed.
    b.runner.make_agent=lambda bundle,client:b.LocalAgent(bundle,'optuna_tpe')
    with (BASE/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for cid in contract['case_ids']:
            folder=primary_folder(cid,'optuna_tpe');previous=b.read(folder/'session.json') if (folder/'session.json').exists() else None
            if previous and previous['status'] in b.TERMINAL:continue
            print(json.dumps({'start_tpe_v2':cid}),flush=True)
            result=b.runner.run_case(b.runtime.load_case(cid),SimpleNamespace(method='optuna_tpe'),folder,contract['config'],resume=previous is not None)
            print(json.dumps({'finished_tpe_v2':cid,**result}),flush=True)


def prefix_audit():
    contract=freeze();checked=[]
    for cid in contract['case_ids']:
        old=b.read_rows(b.BASE/'sessions'/cid/'optuna_tpe'/'results.jsonl')
        new=b.read_rows(primary_folder(cid,'optuna_tpe')/'results.jsonl')
        if not old or len(new)<len(old):raise ValueError('Missing TPE prefix')
        for a,c in zip(old,new):
            aa=b.ExperimentResult.from_dict(a);cc=b.ExperimentResult.from_dict(c)
            if aa.config.signature()!=cc.config.signature() or aa.status!=cc.status:raise ValueError('TPE prefix config/status changed')
            if aa.mean_cv_macro_f1!=cc.mean_cv_macro_f1:raise ValueError('TPE prefix CV changed')
        checked.append({'case_id':cid,'old_results':len(old),'new_results':len(new),'prefix_verified':True})
    b.write_json_atomic(BASE/'prefix_verification.json',checked)
    print(json.dumps(checked,indent=2))


def finalize():
    from scripts.main_benchmark_recovery import reporting_mode
    reporting_mode();contract=freeze();plan=b.read(b.PLAN)
    original=[b.BASE/'sessions'/cid/m for cid in plan['case_ids'] for m in plan['methods']]
    folders=[primary_folder(cid,m) for cid in plan['case_ids'] for m in plan['methods']]
    for folder in original+folders:
        if not (folder/'summary.json').exists() or b.read(folder/'summary.json')['status'] not in b.TERMINAL:
            raise ValueError('All original/corrected searches must terminate before test')
    prefix_audit()
    with (b.BASE/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for folder in folders:
            r=b.final_test(folder);print(folder.parent.name,folder.name,r['status'],r.get('test_macro_f1'),flush=True)


if __name__=='__main__':
    {'run':run,'audit':prefix_audit,'finalize':finalize}[sys.argv[1]]()
