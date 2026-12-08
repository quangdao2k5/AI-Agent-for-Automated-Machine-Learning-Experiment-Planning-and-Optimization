"""Finish the sole unstarted validation case; never change the frozen policy."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import scripts.finalize_grounded_budget_v3 as prior
from scripts.finalize_grounded_budget_v3 import read,sha,write_json_atomic,read_rows,spend,amount
core=prior.core
OLD=prior.BASE
BASE=ROOT/'artifacts/week7/grounded_budget_final_tail'
_original_sources=core.sources

def sources():
    return {**_original_sources(),'scripts/finish_grounded_validation.py':sha(Path(__file__))}

def stage_config(stage):
    if stage!='validation':raise ValueError('Only the last validation case is authorized here')
    plan=read(prior.PLAN);config=plan['execution'].copy()
    config['prior_ledgers']=list(plan['prior_ledgers'])
    for ledger in (OLD/'calibration/ledger.jsonl',OLD/'validation/ledger.jsonl'):
        config['prior_ledgers'].append({'path':str(ledger.relative_to(ROOT)),'sha256':sha(ledger)})
    config.update(stage_cap_usd=.15,allowed_case_ids=['case_41138_137_maximize'])
    # QSAR cannot admit another call even if the timed-out request is billed at its reserved maximum.
    rows=[r for r in read_rows(OLD/'validation/ledger.jsonl') if r['session']=='case_1494_42_maximize']
    cap=read(prior.POLICY)['groups']['maximize__structured']['cap_usd']
    if spend(rows)+prior.reservation(config)<=amount(cap):raise ValueError('QSAR disposition requires review')
    if (OLD/'validation/live/case_41138_137_maximize').exists():raise ValueError('Last case already started elsewhere')
    return config

core.BASE=BASE;core.sources=sources;core.stage_config=stage_config
if __name__=='__main__':core.main()
