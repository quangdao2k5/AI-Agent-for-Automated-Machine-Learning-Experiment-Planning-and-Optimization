"""Run only the declared authorized continuations or frozen confirmation cases."""
import argparse
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from pathlib import Path
import subprocess
import sys
from scripts.budget_repair_v4 import completion as cp,study,analysis
from scripts.grounded_suite import read,sha,require
from scripts.run_budget_calibration import read_rows
from src.storage import write_json_atomic


def main(role,workers,live):
    require(live and 1<=workers<=4,'Explicit live; 1-4 workers')
    c,a=cp.contract()
    ids=([r['case_id'] for r in a['calibration_resumptions']] if role=='calibration'
         else [x['id'] for x in c['cases'] if x['role']=='confirmation'])
    if role=='confirmation':require((cp.BASE/'frozen_caps.json').exists(),'Freeze first')
    todo=[];done=[];errors=[]
    def check(id):
        folder=cp.BASE/'sessions'/id;s=read(folder/'state.json');receipt=read(folder/'complete.json')
        require(receipt['state_sha256']==sha(folder/'state.json') and receipt['amendment_sha256']==sha(cp.BASE/'amendment.json'),'Bad receipt')
        rs=read_rows(folder/'ledger.jsonl');analysis.trajectory(s,rs,c)
        return {'id':id,'status':s['status'],'slots':len(s['results'])}
    for id in ids:
        folder=cp.BASE/'sessions'/id
        if (folder/'complete.json').exists():done.append(check(id))
        else:
            require(not (folder/'last_api_error.json').exists(),'Inspect failed API before retry')
            require(all(r['status']=='response' and not r.get('budget_anomaly') for r in read_rows(folder/'ledger.jsonl')),'Unresolved request')
            todo.append(id)
    def execute(id):
        folder=cp.BASE/'sessions'/id;folder.mkdir(parents=True,exist_ok=True)
        with (folder/'run.log').open('a') as log:
            r=subprocess.run([sys.executable,'-m','scripts.budget_repair_v4.completion','run','--case',id,'--live'],cwd=study.ROOT,stdout=log,stderr=subprocess.STDOUT)
        require(r.returncode==0,f'{id}: inspect run.log; no retry')
        return check(id)
    queue=iter(todo);pending={};controller_sha=sha(Path(__file__))
    def save():
        write_json_atomic(cp.BASE/f'{role}_stage.json',{'amendment_sha256':sha(cp.BASE/'amendment.json'),
            'controller_sha256':controller_sha,'expected':len(ids),'done':done,'errors':errors,'complete':len(done)==len(ids) and not errors})
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in range(workers):
            id=next(queue,None)
            if id:pending[pool.submit(execute,id)]=id
        while pending:
            ready,_=wait(pending,timeout=30,return_when=FIRST_COMPLETED)
            if not ready:print(f'{role}: {len(done)}/{len(ids)} complete; active '+','.join(pending.values()),flush=True)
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
    p=argparse.ArgumentParser();p.add_argument('role',choices=['calibration','confirmation']);p.add_argument('--workers',type=int,default=3);p.add_argument('--live',action='store_true')
    a=p.parse_args();main(a.role,a.workers,a.live)
