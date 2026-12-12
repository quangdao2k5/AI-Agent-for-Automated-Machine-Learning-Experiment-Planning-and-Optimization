"""One transport-only continuation for the five logged API timeouts before any test scoring."""
import argparse
from pathlib import Path
from unittest.mock import patch

from scripts import study_paired_choice as study
from scripts.grounded_suite import read, require, sha
from scripts.feedback_threshold_guard import lock
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows

OUT=study.OUT
RECORD=OUT/'transport.json'
TIMEOUTS={
    'balance_137':('feedback','search_after_16'),
    'balance_2026':('feedback','threshold'),
    'car_42':('feedback','search_after_8'),
    'car_137':('studio','threshold'),
    'car_2026':('feedback','search_after_8'),
}


def capture():
    study.frozen()
    require(not RECORD.exists() and not (OUT/'selection_lock.json').exists()
            and not list(OUT.glob('*/test_predictions.json')),'Already closed')
    for cid,(arm,stage) in TIMEOUTS.items():
        path=OUT/cid/arm
        event=read(path/(stage+'.json'))
        ledger=path/(stage+'.jsonl')
        rows=read_rows(ledger)
        require(event['accepted'] is None and event['attempts']==[dict(error='ProposerFatalError')]
                and event['ledger_sha256']==sha(ledger) and len(rows)==1 and rows[0]['status']=='unknown'
                and read(path/'last_api_error.json')['type']=='APITimeoutError','Only timeouts permitted')
    for cid,(arm,stage) in TIMEOUTS.items():
        path=OUT/cid/arm
        dest=path/'timeout'
        dest.mkdir()
        for name in (stage+'.json',stage+'.jsonl','last_api_error.json'):
            (path/name).rename(dest/name)
    files=sorted(f for f in OUT.rglob('*') if f.suffix in ('.json','.jsonl','.npy'))
    lock(RECORD,dict(protocol=sha(OUT/'protocol.json'),code=sha(Path(__file__)),
         first_pass_complete=19,timeouts=list(TIMEOUTS),scored=False,
         rule='Only retry API timeouts with no decision. Identical messages. Retain full holds. '
              'One remaining attempt for the failed stage. No new attempts on accepted decisions. '
              'Report both the full comparison and sensitivity over the 19 unaffected cases.',
         files={str(f.relative_to(OUT)):sha(f) for f in files}))


def verify():
    p=study.frozen()
    record=read(RECORD)
    require(record['protocol']==sha(OUT/'protocol.json') and record['code']==sha(Path(__file__)),'Source mismatch')
    study.verify_hashes(OUT,record['files'])
    return p


def receipts(folder):
    return [r for f in (folder/'timeout').glob('*.jsonl') for r in read_rows(f)]


def resume(p):
    require(not (OUT/'selection_lock.json').exists(),'Already sealed')
    original=study.old.archived.decide
    def continue_call(cfg,case,folder,stage,messages,schema,*args):
        holds=receipts(folder)
        remaining=case['cap_usd']-float(spend(holds))
        if holds and (folder/'timeout'/(stage+'.json')).exists():
            event=read(folder/'timeout'/(stage+'.json'))
            require(event['messages']==messages and event['schema']==schema,'Changed prompt')
            cfg=dict(cfg,attempts_per_stage=1)
        return original(cfg,dict(case,cap_usd=remaining),folder,stage,messages,schema,*args)
    with patch.object(study.old.archived,'decide',continue_call):
        for c in p['cases']:
            if c['id'] in TIMEOUTS:
                study.search(c,False)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('phase',choices=['capture','resume'])
    if cli.parse_args().phase=='capture':
        capture()
    else:
        resume(verify())
