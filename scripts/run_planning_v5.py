"""Predeclared five-case exploratory comparison; no test-based search decisions."""
import sys,json,argparse,fcntl
from pathlib import Path
from contextlib import ExitStack
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.planning_v5.runtime import runner,old,sources
from scripts.selection_v2.client import RequestBudgetClient
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend,prior_spend
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/planning_v5'
CASES=['case_1464_42_maximize','case_1464_137_maximize','case_1464_2026_maximize','case_1063_42_maximize','case_1494_42_maximize']

def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');args=p.parse_args()
    prev=ROOT/'artifacts/main_benchmark_v2/recovery_01'
    config={**read(prev/'contract.json')['config'],'stage_cap_usd':.46,'max_stage_api_attempts':140,
        'prior_ledgers':[*read(prev/'contract.json')['config']['prior_ledgers'],{'path':str((prev/'ledger.jsonl').relative_to(ROOT)),'sha256':sha(prev/'ledger.jsonl')}]}
    assert abs(float(prior_spend(ROOT,config))-4.28960485)<1e-9
    policy=read(ROOT/'configs/grounded_cost_policy_v2.json');profile=read(ROOT/'artifacts/week7/model_selection_v2/profiles.json')['reference']
    caps={cid:policy['groups'][old.load_case(cid).case['group']]['cap_usd'] for cid in CASES}
    assert sum(caps.values())<=config['stage_cap_usd']+1e-12 and float(prior_spend(ROOT,config))+sum(caps.values())<=5
    contract={'cases':CASES,'caps':caps,'config':config,'profile':profile,'policy_sha256':sha(ROOT/'configs/grounded_cost_policy_v2.json'),
        'sources':{**sources(),'scripts/run_planning_v5.py':sha(Path(__file__))},
        'evaluation':'Exploratory paired historical comparison; five cases fixed before new API; same ML/folds/seed/caps; no selection based on test. Test was previously seen, not independent validation.',
        'primary':'CV change and family coverage; report all five test outcomes after all terminal searches, including failures.'}
    BASE.mkdir(exist_ok=True);cp=BASE/'contract.json'
    if cp.exists():assert read(cp)==contract
    else:
        write_json_atomic(cp,contract)
        for n in contract['sources']:
            q=BASE/'source_archive'/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes((ROOT/n).read_bytes())
    if not args.live:print('Preflight OK; max new',sum(caps.values()));return
    with ExitStack() as stack:
        for p in sorted({(ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']}|{BASE/'.lock'}):
            f=stack.enter_context(p.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for cid in CASES:
            folder=BASE/'sessions'/cid
            if folder.exists():
                if (folder/'summary.json').exists() and read(folder/'summary.json')['status'] in ['completed','budget_exhausted','invalid_output_stop']:continue
                raise ValueError('Inspect interruption before retry')
            client=RequestBudgetClient(ROOT,config,BASE/'ledger.jsonl',cid,profile=profile,case_cap=caps[cid])
            print('Start',cid,flush=True)
            try:print(json.dumps(runner.run_case(old.load_case(cid),client,folder,config)),flush=True)
            finally:
                calls=read_rows(BASE/'ledger.jsonl');write_json_atomic(BASE/'cost.json',{'usage_usd':float(spend(calls,False)),'budget_usd':float(spend(calls)),'study_usd':float(prior_spend(ROOT,config)+spend(calls))})

if __name__=='__main__':main()
