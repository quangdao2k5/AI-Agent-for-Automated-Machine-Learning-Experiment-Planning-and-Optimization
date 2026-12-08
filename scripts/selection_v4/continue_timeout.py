"""Continue recorded transport timeouts using only the original remaining cap."""
import argparse
import fcntl
from dataclasses import replace
from pathlib import Path

from scripts.attainable_target_gate import verify_hashes
from scripts.grounded_runtime.budget import amount, spend
from scripts.grounded_suite import read, require, sha
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.selection_v2.guard import quote
from scripts.selection_v4 import study, timeout_close
from scripts.verify_published_targets import split_fingerprint
from src.proposer import ProposerBudgetExhausted
from src.schemas import ExperimentResult
from src.storage import write_json_atomic

BASE = study.BASE/'timeout_continuations'


def original(model, case_id):
    return study.BASE/'sessions'/model/case_id


def joined_state(parent_event, parent_count, state):
    result = {**state, 'events':list(state['events'])}
    result['events'].insert(parent_count-1, parent_event)
    phase_index = result.get('event_prefix_count')
    if phase_index is not None and phase_index > parent_count-1:
        result['event_prefix_count'] += 1
    return result


class ContinuationClient(RequestBudgetClient):
    def __init__(self, *args, case, parent_rows, parent_event, **kwargs):
        self.case = case
        self.parent_rows = parent_rows
        self.parent_event = parent_event
        super().__init__(*args, **kwargs)

    def chat(self, messages, temperature=None, response_schema=None):
        state = read(self.ledger.parent/'state.json')
        state = joined_state(self.parent_event, len(self.parent_rows), state)
        rows = self.parent_rows + read_rows(self.ledger)
        points = study.points_from(state, rows)
        planned = quote(messages,response_schema,self.config,self.profile)
        required = spend(rows) + amount(planned['reserved_usd'])
        active = any(required <= amount(goal['cap_usd']) and
                     not study.prefix(points,self.case['baseline_score'],goal)['closed']
                     for goal in self.case['objectives'])
        if not active:
            raise ProposerBudgetExhausted('No objective can fund another request')
        return super().chat(messages,temperature,response_schema)


def run(model, case_id, live):
    require(live,'Explicit live flag required')
    contract = study.contract()
    case = next(c for c in contract['cases'] if c['id']==case_id)
    parent = original(model, case_id)
    folder = BASE/model/case_id
    folder.mkdir(parents=True, exist_ok=True)
    with (parent/'.lock').open('r') as parent_lock,(folder/'.lock').open('a') as lock:
        fcntl.flock(parent_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (folder/'complete.json').exists():
            return
        require(not (parent/'complete.json').exists(),'Original already complete')
        require(read(parent/'last_api_error.json')['type']=='APITimeoutError','Expected a recorded timeout')
        parent_state = read(parent/'state.json')
        parent_rows = read_rows(parent/'ledger.jsonl')
        failed_event = parent_state['events'][-1]
        require(failed_event['status']=='requesting' and parent_state['status']=='running','Expected a pending event')
        require(len(parent_state['events'])==len(parent_rows) and
                parent_rows[-1]['status']=='unknown' and all(r['status']=='response' for r in parent_rows[:-1]),
                'Unexpected origin ledger')
        parent_digest = sha(parent/'ledger.jsonl')
        required = {'contract_sha256':sha(study.BASE/'contract.json'),'source_sha256':{
            str((parent/name).relative_to(study.ROOT)):sha(parent/name)
            for name in ('state.json','ledger.jsonl','run.log','last_api_error.json')}}
        path = folder/'continuation.json'
        if path.exists():
            require(read(path)==required,'Continuation provenance changed')
        else:
            write_json_atomic(path,required)
        state_file = folder/'state.json'
        if not state_file.exists():
            write_json_atomic(state_file,{**parent_state,'events':parent_state['events'][:-1]})
        ledger = folder/'segment.jsonl'
        ledger.touch(exist_ok=True)
        require(not (folder/'last_api_error.json').exists() and
                all(r['status']=='response' and not r.get('budget_anomaly') for r in read_rows(ledger)),
                'Continuation has another unresolved API request')
        remaining=amount(case['collection_cap_usd'])-spend(parent_rows)
        remaining_attempts=contract['max_requests']-len(parent_rows)
        require(remaining>=0 and remaining_attempts>=0,'Parent exceeds original cap')
        bundle=study.prior.bundle(case['data_id'],case['seed'])
        require(bundle['data']==case['data'] and split_fingerprint(bundle['foldsets'])==case['foldsets_sha256'] and
                split_fingerprint(bundle['split'])==case['split_sha256'],'Data or folds changed')
        baseline=ExperimentResult.from_dict(read(study.ROOT/case['baseline_file']))
        baseline=replace(baseline,experiment_id='baseline',config=replace(baseline.config,experiment_id='baseline'))
        config={'prior_ledgers':[{'path':str((parent/'ledger.jsonl').relative_to(study.ROOT)),'sha256':parent_digest}],
                'stage_cap_usd':str(remaining),'shared_cap_usd':case['collection_cap_usd'],
                'max_stage_api_attempts':remaining_attempts, 'model':contract['models'][model],
                'max_output_tokens':contract['normal_output_tokens'],'api_timeout_seconds':contract['api_timeout_seconds']}
        def client(conf):
            return ContinuationClient(study.ROOT,conf,ledger,case_id,profile=contract['profiles'][model],
                                      case_cap=str(remaining),case=case,parent_rows=parent_rows,parent_event=failed_event)
        session={'id':case_id,'method':'with_feedback'}
        state=read(state_file)
        if state.get('phase','normal')=='normal':
            state=study.prior.normal_run(session,case,bundle,baseline,folder,client(config),executor=study.Executor(case,bundle))
            if state['status']=='invalid_output_stop':
                state.update(status='running',phase='repair',event_prefix_count=len(state['events']))
                write_json_atomic(state_file,state)
        if state.get('phase')=='repair' and state['status']=='running':
            repair_config={**config,'max_output_tokens':contract['repair_output_tokens']}
            state=study.prior.repair_run(session,case,bundle,baseline,folder,client(repair_config),executor=study.Executor(case,bundle))
        require(state['status'] in ('completed','budget_exhausted','invalid_output_stop'),'Unexpected final status')
        require(state['events'][:len(parent_rows)-1]==parent_state['events'][:-1] and
                state['results'][:len(parent_state['results'])]==parent_state['results'],'Parent history changed')
        joined=joined_state(failed_event,len(parent_rows),state)
        rows=parent_rows+read_rows(ledger)
        require(len(rows)<=contract['max_requests'] and spend(rows)<=amount(case['collection_cap_usd']),'Original limits exceeded')
        study.points_from(joined,rows)
        combined=folder/'combined'
        combined.mkdir(exist_ok=True)
        write_json_atomic(combined/'state.json',joined)
        (combined/'ledger.jsonl').write_bytes((parent/'ledger.jsonl').read_bytes()+ledger.read_bytes())
        receipt={**required,'state_sha256':sha(combined/'state.json'),'ledger_sha256':sha(combined/'ledger.jsonl'),
                 'model':model,'case_id':case_id,'status':state['status'],'slots':len(state['results']),
                 'hold_index':len(parent_rows)-1,'held_usd':parent_rows[-1]['reserved_usd'],'resumed':True}
        write_json_atomic(combined/'complete.json',receipt)
        write_json_atomic(folder/'complete.json',receipt)


def combined_view():
    timeout_close.use_closed_view()
    old_folder=study.folder_for
    reviewed=set()
    magic=read(timeout_close.CLOSED_FOLDER/'complete.json')
    reviewed.add((magic['model'],magic['case_id'],magic['held_usd']))
    for p in BASE.glob('*/*/combined/complete.json'):
        receipt=read(p)
        verify_hashes(study.ROOT,receipt['source_sha256'])
        require(receipt['contract_sha256']==sha(study.BASE/'contract.json') and
                receipt['state_sha256']==sha(p.parent/'state.json') and
                receipt['ledger_sha256']==sha(p.parent/'ledger.jsonl'),'Continuation receipt mismatch')
        reviewed.add((receipt['model'],receipt['case_id'],receipt['held_usd']))
    def folder_for(model, case):
        folder=BASE/model/case['id']/'combined'
        return folder if (folder/'complete.json').exists() else old_folder(model,case)
    def measured(rows, conservative=True):
        if conservative:
            return spend(rows,True)
        for row in rows:
            if row['status']=='unknown':
                model=next(m for m,spec in study.contract()['models'].items() if spec['id']==row['model'])
                require((model,row['session'],row['reserved_usd']) in reviewed,'Unreviewed unknown request')
        return spend([r for r in rows if r['status']!='unknown'],False)
    study.folder_for=folder_for
    study.spend=measured


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['run','audit','summarize'])
    parser.add_argument('--model',choices=['nano','mini41'])
    parser.add_argument('--case')
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    if args.action=='run':
        run(args.model,args.case,args.live)
    else:
        combined_view()
        if args.action=='audit':
            from scripts.selection_v4.audit_checked import main
            main('all')
        else:
            study.summarize()
