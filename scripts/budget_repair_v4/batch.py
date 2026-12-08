"""Stage controller: fixed manifest, bounded concurrency, no automatic API retry."""
import argparse
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
import subprocess
import sys
from pathlib import Path
import fcntl
import time
from scripts.budget_repair_v4 import study
from scripts.budget_repair_v4.analysis import trajectory
from scripts.grounded_suite import read,sha,require
from scripts.attainable_target_gate import verify_hashes
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.storage import write_json_atomic


def checked(case,c):
    folder=study.BASE/'sessions'/case['id'];receipt=read(folder/'complete.json')
    require(receipt['contract_sha256']==sha(study.BASE/'contract.json') and receipt['state_sha256']==sha(folder/'state.json'),'Session binding mismatch')
    state=read(folder/'state.json');ledger=read_rows(folder/'ledger.jsonl')
    require(all(r['status']=='response' and not r.get('budget_anomaly') for r in ledger),'Unresolved API usage')
    trajectory(state,ledger,c)
    require(float(spend(ledger))<=case['collection_cap_usd']+1e-12,'Case cap exceeded')
    return {'id':case['id'],'status':state['status'],'slots':len(state['results']),
            'budget_usd':float(spend(ledger)),'usage_usd':float(spend(ledger,False)),
            'source_sha256':{p.name:sha(p) for p in (folder/'state.json',folder/'ledger.jsonl',folder/'complete.json')}}


def main(role,workers,live):
    require(live,'Explicit --live required');require(1<=workers<=4,'Use 1-4 workers')
    c=read(study.BASE/'contract.json');verify_hashes(study.ROOT,c['files'])
    # Technical gate only; retain poor optimization outcomes and invalid proposals.
    for case in c['cases']:
        if case['id'] in ('15_42','1120_42','40_42'):
            folder=study.BASE/'sessions'/case['id']
            if (folder/'complete.json').exists():checked(case,c)
            else:
                state=read(folder/'state.json');ledger=read_rows(folder/'ledger.jsonl')
                require(len(state['results'])>=8,'Pilot needs at least initial eight ML slots')
                n=next((i for i,e in enumerate(state['events']) if e['status'] not in ('executed','rejected')),len(state['events']))
                prefix={**state,'events':state['events'][:n]}
                trajectory(prefix,ledger[:n],c)
                require(not (folder/'last_api_error.json').exists(),'Pilot API failure')
    if role=='confirmation':require((study.BASE/'frozen_caps.json').exists(),'Caps must be frozen first')
    cases=[x for x in c['cases'] if x['role']==role];done=[];todo=[]
    for case in cases:
        folder=study.BASE/'sessions'/case['id']
        if (folder/'complete.json').exists():done.append(checked(case,c))
        else:
            # Never retry a failed/unknown request as an automatic batch operation.
            require(not (folder/'last_api_error.json').exists(),'Inspect failed request before retry')
            # The three initial pilot workers may still own their session locks.
            if case['id'] not in ('15_42','1120_42','40_42'):
                require(all(r['status']=='response' and not r.get('budget_anomaly') for r in read_rows(folder/'ledger.jsonl')),'Pending API request')
            todo.append(case)
    def execute(case):
        folder=study.BASE/'sessions'/case['id'];folder.mkdir(parents=True,exist_ok=True)
        if (folder/'state.json').exists() and not (folder/'complete.json').exists():
            # Wait for an existing worker; never launch a duplicate paid session.
            with (folder/'.lock').open('a') as lock:
                while True:
                    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
                    except BlockingIOError:time.sleep(5)
                fcntl.flock(lock,fcntl.LOCK_UN)
            require((folder/'complete.json').exists(),'Existing worker stopped without a completion receipt; inspect before resuming')
            return checked(case,c)
        with (folder/'run.log').open('a') as out:
            result=subprocess.run([sys.executable,'-m','scripts.budget_repair_v4.study','run','--case',case['id'],'--live'],
                                  cwd=study.ROOT,stdout=out,stderr=subprocess.STDOUT)
        require(result.returncode==0,f"Case {case['id']} stopped; inspect run.log, no retry")
        return checked(case,c)
    errors=[];pending={};queue=iter(todo)
    def save():
        write_json_atomic(study.BASE/f'{role}_stage.json',{'contract_sha256':sha(study.BASE/'contract.json'),
            'controller_sha256':sha(Path(__file__)),'done':done,'errors':errors,'expected':len(cases),'complete':len(done)==len(cases) and not errors})
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in range(workers):
            case=next(queue,None)
            if case:pending[pool.submit(execute,case)]=case
        while pending:
            ready,_=wait(pending,timeout=30,return_when=FIRST_COMPLETED)
            if not ready:print(f'{role}: {len(done)}/{len(cases)} complete; active '+','.join(x['id'] for x in pending.values()),flush=True)
            for future in ready:
                case=pending.pop(future)
                try:
                    result=future.result();done.append(result);print(result,flush=True)
                except Exception as exc:errors.append({'case':case['id'],'error':str(exc)});print(errors[-1],flush=True)
                save()
            if not errors:
                while len(pending)<workers:
                    case=next(queue,None)
                    if not case:break
                    pending[pool.submit(execute,case)]=case
    save()
    require(not errors,'Batch stopped on infrastructure/integrity failure')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('role',choices=['calibration','confirmation']);p.add_argument('--workers',type=int,default=3);p.add_argument('--live',action='store_true')
    a=p.parse_args();main(a.role,a.workers,a.live)
