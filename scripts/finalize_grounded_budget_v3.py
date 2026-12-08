"""Resume only the zero-training interrupted case; reuse all completed v4 sessions."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import scripts.finalize_grounded_budget_v2 as core
from scripts.finalize_grounded_budget_v2 import *
BASE=ROOT/'artifacts/week7/grounded_budget_final_v3'
PLAN=ROOT/'configs/grounded_budget_completion_v3.json'
core.BASE=BASE;core.PLAN=PLAN
_original_sources=core.sources

def sources():
    return {**_original_sources(),'scripts/finalize_grounded_budget_v3.py':sha(Path(__file__))}
core.sources=sources

def freeze():
    if POLICY.exists():raise ValueError('Policy already frozen')
    plan=read(PLAN)
    dirs=[ROOT/'artifacts/week7/grounded_stage3_v4',ROOT/plan['reuse_interrupted_calibration'],ROOT/plan['reuse_second_calibration'],BASE/'calibration']
    audits=[audit_stage(p,write=False) for p in dirs]
    reused_second=[r for r in audits[2]['cases'] if r['status']=='completed']
    new=audits[3]['cases']
    if len(reused_second)!=2 or {r['case_id'] for r in new}!=set(plan['calibration_ids']):raise ValueError('Missing recovery cases')
    if any(r['status'] not in TERMINAL for r in new):raise ValueError('Recovery unfinished')
    rows=audits[0]['cases']+audits[1]['cases']+reused_second+new
    if len(rows)!=18 or len({r['case_id'] for r in rows})!=18:raise ValueError('Duplicate or missing fit case')
    artifacts=[p/'ledger.jsonl' for p in dirs]+[ROOT/r['folder']/n for r in rows for n in ('results.jsonl','decisions.jsonl','session.json')]
    policy={'version':'grounded-cost-policy-v1','status':'frozen_before_heldout_agent_runs',
        'plan_sha256':sha(PLAN),'runtime':'grounded-derived-v4','model':plan['execution']['model'],
        'partition_path':'configs/grounded_partition_v1.json','partition_sha256':sha(ROOT/'configs/grounded_partition_v1.json'),
        'unit':'USD API only, conservative no-cache usage; excludes local CPU/baseline training',
        'max_ml_slots':24,'rule':'ceil_cent(max required calibration cost + one reserved request); censored MAGIC uses full conservative cost',
        'guarantee':'spending ceiling under pinned pricing/admission envelope; no target-success or optimum guarantee',
        'groups':derive_policy(rows,plan),'calibration_artifact_hashes':{str(p.relative_to(ROOT)):sha(p) for p in artifacts}}
    write_json_atomic(POLICY,policy);write_json_atomic(BASE/'calibration_cases.json',rows)
    print({g:v['cap_usd'] for g,v in policy['groups'].items()})
core.freeze=freeze

if __name__=='__main__':core.main()
