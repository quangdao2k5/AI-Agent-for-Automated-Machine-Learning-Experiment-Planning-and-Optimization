"""Resume the fourteen remaining authorized sessions, no new cases or caps."""
import sys,json,subprocess,fcntl,concurrent.futures,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_quality_study import freeze
from scripts.quality_study_v1.repeated import BASE
from scripts.grounded_suite import read,sha
from src.storage import write_json_atomic

def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');a=p.parse_args();c=freeze()
    jobs=[('recover',i) for i in (35,36,37,38)]+[('run',i) for i in (44,45,49,50,51,52,56,57,58,59)]
    contract={'source_sha256':sha(Path(__file__)),'parent_contract_sha256':sha(BASE/'contract.json'),
        'jobs':[{'mode':mode,'index':i,'session':c['sessions'][i]['id']} for mode,i in jobs],
        'workers':3,'scope':'Existing matrix only; same per-case caps, failed reservations retained',
        'drivers':{name:sha(ROOT/name) for name in ('scripts/recover_quality_study.py','scripts/run_quality_study_observed.py')}}
    cp=BASE/'resume_pool_contract.json'
    if cp.exists() and read(cp)!=contract:raise ValueError('Resume pool changed')
    write_json_atomic(cp,contract)
    if not a.live:print(json.dumps(contract));return
    def run(job):
        mode,i=job;log=BASE/'logs'/f'resume_{i:02d}.log'
        cmd=[sys.executable,'scripts/recover_quality_study.py','--session',str(i),'--live'] if mode=='recover' else [sys.executable,'scripts/run_quality_study_observed.py','--run','--session',str(i),'--live']
        with log.open('a') as f:r=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
        result={'index':i,'session':c['sessions'][i]['id'],'returncode':r.returncode};print(json.dumps(result),flush=True);return result
    with (BASE/'.resume_pool.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);results=[];queue=iter(jobs);failed=False
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            active={pool.submit(run,next(queue)) for _ in range(3)}
            while active:
                done,active=concurrent.futures.wait(active,return_when=concurrent.futures.FIRST_COMPLETED)
                for future in done:
                    result=future.result();results.append(result);failed=failed or bool(result['returncode'])
                write_json_atomic(BASE/'resume_pool_progress.json',{'results':results,'failed':failed,'complete':len(results)==14 and not failed})
                if not failed:
                    for _ in done:
                        job=next(queue,None)
                        if job is not None:active.add(pool.submit(run,job))
        if failed:raise SystemExit('Session failed; inspect before continuation')
if __name__=='__main__':main()
