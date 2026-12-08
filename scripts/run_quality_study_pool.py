"""Bounded six-worker expansion of the frozen matrix, with per-session ledgers."""
import sys,json,subprocess,fcntl,concurrent.futures,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_quality_study import freeze
from scripts.quality_study_v1.repeated import BASE
from scripts.grounded_suite import read,sha
from src.storage import write_json_atomic


def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');args=p.parse_args()
    c=freeze();ids={s['id'] for s in c['new_sessions']};indices=[i for i,s in enumerate(c['sessions']) if s['id'] in ids]
    assert len(indices)==48 and len(ids)==48
    if not (BASE/'import_manifest.json').exists():raise ValueError('Import pilot first')
    contract={'source_sha256':sha(Path(__file__)),'runtime_contract_sha256':sha(BASE/'contract.json'),'indices':indices,'workers':6,'new_llm_cap_usd':c['new_session_caps_usd']}
    cp=BASE/'pool_contract.json'
    if cp.exists() and read(cp)!=contract:raise ValueError('Pool protocol changed')
    write_json_atomic(cp,contract)
    if not args.live:print(json.dumps(contract));return
    def run(i):
        s=c['sessions'][i];log=BASE/'logs'/f'{i:02d}.log';log.parent.mkdir(parents=True,exist_ok=True)
        cmd=[sys.executable,str(ROOT/'scripts/run_quality_study.py'),'--run','--session',str(i)]+(['--live'] if s['cap_usd'] else [])
        with log.open('a') as f:r=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
        return {'index':i,'session':s['id'],'returncode':r.returncode}
    with (BASE/'.pool.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        results=[];queue=iter(indices);failed=False
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            active={pool.submit(run,i) for i in [next(queue) for _ in range(6)]}
            while active:
                done,active=concurrent.futures.wait(active,return_when=concurrent.futures.FIRST_COMPLETED)
                for future in done:
                    result=future.result();results.append(result);print(json.dumps(result),flush=True)
                    if result['returncode']:failed=True
                write_json_atomic(BASE/'pool_progress.json',{'results':results,'failed':failed,'complete':len(results)==48 and not failed})
                if not failed:
                    for _ in done:
                        i=next(queue,None)
                        if i is not None:active.add(pool.submit(run,i))
        if failed:raise SystemExit('A session failed: no new sessions scheduled; inspect logs')

if __name__=='__main__':main()
