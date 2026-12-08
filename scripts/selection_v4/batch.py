"""Finite staged queue, no automatic retry of infrastructure failures."""
import argparse
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
import subprocess
import sys
import fcntl
from scripts.selection_v4 import study as s
from scripts.run_budget_calibration import read_rows
from scripts.grounded_suite import read,sha,require
from src.storage import write_json_atomic


def main(stage,workers,live):
    require(live and 1<=workers<=3,'Explicit live, at most three workers')
    c=s.contract();jobs=[]
    for case in c['cases']:
        group='pilot' if case['id'] in ('15_42','1120_42') else 'seed42' if case['seed']==42 else 'remaining'
        if group==stage:
            jobs.extend((model,case) for model in ('mini41','nano'))
    if stage!='pilot':
        gate=read(s.BASE/'pilot_audit.json')
        require(gate['contract_sha256']==sha(s.BASE/'contract.json') and gate['passed'],'Pilot audit required')
    if stage=='remaining':
        require(read(s.BASE/'seed42_stage.json')['complete'],'Finish seed42 first')
    s.BASE.mkdir(parents=True,exist_ok=True)
    with (s.BASE/'.batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        todo=[];done=[];errors=[]
        for model,case in jobs:
            folder=s.folder_for(model,case)
            if (folder/'complete.json').exists():done.append([model,case['id']]);continue
            require(not (folder/'last_api_error.json').exists(),'Review API failure before retry')
            require(all(r['status']=='response' and not r.get('budget_anomaly') for r in read_rows(folder/'ledger.jsonl')),'Unresolved request')
            todo.append((model,case))
        def execute(job):
            model,case=job;folder=s.folder_for(model,case);folder.mkdir(parents=True,exist_ok=True)
            with (folder/'run.log').open('a') as out:
                r=subprocess.run([sys.executable,'-m','scripts.selection_v4.study','run','--model',model,'--case',case['id'],'--live'],cwd=s.ROOT,stdout=out,stderr=subprocess.STDOUT)
            require(r.returncode==0,f'{model}/{case["id"]}: stopped; inspect run.log')
            return [model,case['id']]
        def save():
            write_json_atomic(s.BASE/f'{stage}_stage.json',{'contract_sha256':sha(s.BASE/'contract.json'),'expected':len(jobs),'done':done,'errors':errors,'complete':len(done)==len(jobs) and not errors})
        pending={};queue=iter(todo)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            while True:
                while not errors and len(pending)<workers:
                    job=next(queue,None)
                    if job is None:break
                    pending[pool.submit(execute,job)]=job
                if not pending:break
                ready,_=wait(pending,timeout=20,return_when=FIRST_COMPLETED)
                if not ready:print(f'{stage} {len(done)}/{len(jobs)}; active '+','.join(m+'/'+r['id'] for m,r in pending.values()),flush=True)
                for f in ready:
                    m,case=pending.pop(f)
                    try:done.append(f.result());print('done',done[-1],flush=True)
                    except Exception as exc:errors.append({'model':m,'case':case['id'],'error':str(exc)});print(errors[-1],flush=True)
                    save()
        save();require(not errors,'Stopped on technical failure; no automatic retry')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['pilot','seed42','remaining']);p.add_argument('--workers',type=int,default=3);p.add_argument('--live',action='store_true');a=p.parse_args();main(a.stage,a.workers,a.live)
