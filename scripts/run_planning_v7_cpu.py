"""Three CPU workers for the six remaining fixed TPE/rule sessions; never --live."""
import sys,subprocess,concurrent.futures
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_planning_v7 import freeze
from scripts.planning_v7.repeated import BASE
from scripts.grounded_suite import read,sha
from src.storage import write_json_atomic


def main():
    c=freeze();indices=[i for i,s in enumerate(c['sessions']) if s['method'] in ('optuna_tpe','rule_based')]
    contract={'indices':indices,'workers':3,'source_sha256':sha(Path(__file__)),'runtime_contract_sha256':sha(BASE/'contract.json'),'api_calls':0}
    p=BASE/'cpu_pool_contract.json'
    if p.exists() and read(p)!=contract:raise ValueError('CPU pool changed')
    write_json_atomic(p,contract)
    def run(i):
        log=BASE/'cpu_logs'/f'{i}.log';log.parent.mkdir(parents=True,exist_ok=True)
        with log.open('a') as f:r=subprocess.run([sys.executable,str(ROOT/'scripts/run_planning_v7.py'),'--run','--session',str(i)],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
        print(i,r.returncode,flush=True);return r.returncode
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        statuses=list(pool.map(run,indices))
    if any(statuses):raise SystemExit('One or more CPU sessions failed; inspect logs')

if __name__=='__main__':main()
