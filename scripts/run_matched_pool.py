"""Six concurrent, disjoint case shards; never retry a failed shard automatically."""
import sys,subprocess,json,fcntl,threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_matched_feedback import freeze
from scripts.run_matched_shard import allocation
from scripts.grounded_suite import read,sha
from scripts.matched_v1.data import BASE
from src.storage import write_json_atomic


def main():
    matrix,contract=freeze();first,shards=allocation(matrix)
    gate=read(BASE/'stage1_audit.json')
    if not gate['passed'] or gate['ledger_sha256']!=sha(BASE/'ledger.jsonl'):raise ValueError('First pair gate failed')
    # Prevent subsequent root-ledger calls; shard clients have separate ledger parents.
    (BASE/'STOP').write_text('Initial pair finished. Remaining API sessions allocated exclusively to disjoint case shards.\n')
    manifest={'matrix_sha256':sha(BASE/'matrix.json'),'workers':6,'source_sha256':sha(Path(__file__)),
              'shard_runner_sha256':sha(ROOT/'scripts/run_matched_shard.py'),
              'initial_ledger_sha256':sha(BASE/'ledger.jsonl'),
              'allocation':{k:[s['id'] for s in v] for k,v in shards.items()}}
    p=BASE/'pool_contract.json'
    if p.exists():
        if read(p)!=manifest:raise ValueError('Pool contract changed')
    else:write_json_atomic(p,manifest)
    logs=BASE/'logs';logs.mkdir(exist_ok=True)
    stopped=threading.Event()
    def work(case):
        if stopped.is_set():return {'case_id':case,'status':'not_started_after_error'}
        with (logs/f'{case}.log').open('a') as log:
            result=subprocess.run([str(ROOT/'.venv/bin/python'),str(ROOT/'scripts/run_matched_shard.py'),'--case',case,'--live'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:stopped.set()
        return {'case_id':case,'status':'completed' if result.returncode==0 else 'error','exit_code':result.returncode}
    with (BASE/'.pool.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        rows=[]
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures=[pool.submit(work,cid) for cid in shards]
            for future in as_completed(futures):
                row=future.result();rows.append(row)
                write_json_atomic(BASE/'pool_progress.json',{'cases':rows,'complete':len(rows)==9 and all(r['status']=='completed' for r in rows)})
                print(json.dumps(row),flush=True)
        if any(r['status']!='completed' for r in rows):raise RuntimeError('Inspect failed shard before continuing')


if __name__=='__main__':main()
