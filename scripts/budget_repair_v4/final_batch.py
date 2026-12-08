"""Bounded nine-case queue; stop opening cases on infrastructure errors."""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from pathlib import Path
from scripts.budget_repair_v4 import final_validation as stage,analysis
from scripts.grounded_suite import read,sha,require
from scripts.run_budget_calibration import read_rows
from src.storage import write_json_atomic


def main(workers,live):
    require(live and 1<=workers<=3,'Explicit live, 1-3 workers')
    c=stage.contract();todo=[];done=[];errors=[]
    def check(id):
        f=stage.BASE/'sessions'/id;s=read(f/'state.json');receipt=read(f/'complete.json')
        require(receipt['state_sha256']==sha(f/'state.json') and receipt['contract_sha256']==sha(stage.BASE/'contract.json'),'Changed receipt')
        analysis.trajectory(s,read_rows(f/'ledger.jsonl'),c)
        return {'id':id,'status':s['status'],'slots':len(s['results'])}
    for case in c['cases']:
        id=case['id'];f=stage.BASE/'sessions'/id
        if (f/'complete.json').exists():done.append(check(id))
        else:
            require(not (f/'last_api_error.json').exists(),'Inspect API error first')
            require(all(r['status']=='response' and not r.get('budget_anomaly') for r in read_rows(f/'ledger.jsonl')),'Unresolved usage')
            todo.append(id)
    def execute(id):
        f=stage.BASE/'sessions'/id;f.mkdir(parents=True,exist_ok=True)
        with (f/'run.log').open('a') as log:
            result=subprocess.run([sys.executable,'-m','scripts.budget_repair_v4.final_validation','run','--case',id,'--live'],cwd=stage.ROOT,stdout=log,stderr=subprocess.STDOUT)
        require(result.returncode==0,f'{id}: inspect run.log; no automatic retry')
        return check(id)
    def save():
        write_json_atomic(stage.BASE/'stage.json',{'contract_sha256':sha(stage.BASE/'contract.json'),'controller_sha256':sha(Path(__file__)),
            'expected':9,'done':done,'errors':errors,'complete':len(done)==9 and not errors})
    queue=iter(todo);pending={}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in range(workers):
            id=next(queue,None)
            if id:pending[pool.submit(execute,id)]=id
        while pending:
            ready,_=wait(pending,timeout=30,return_when=FIRST_COMPLETED)
            if not ready:print(f'{len(done)}/9 completed; active '+','.join(pending.values()),flush=True)
            for f in ready:
                id=pending.pop(f)
                try:row=f.result();done.append(row);print(row,flush=True)
                except Exception as e:errors.append({'id':id,'error':str(e)});print(errors[-1],flush=True)
                save()
            if not errors:
                while len(pending)<workers:
                    id=next(queue,None)
                    if not id:break
                    pending[pool.submit(execute,id)]=id
    save();require(not errors,'Stopped on infrastructure/integrity error')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=3);p.add_argument('--live',action='store_true');a=p.parse_args();main(a.workers,a.live)
