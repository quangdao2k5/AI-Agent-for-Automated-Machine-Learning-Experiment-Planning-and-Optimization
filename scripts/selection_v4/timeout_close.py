"""Close one timed-out session once its held request leaves no admissible call."""
import argparse
from decimal import Decimal
import fcntl
from scripts.selection_v4 import batch, study
from scripts.grounded_suite import read, require, sha
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.guard import quote
from scripts.grounded_runtime.budget import spend
from src.storage import write_json_atomic

MODEL = 'nano'
CASE_ID = '1120_2026'
ORIGINAL_FOLDER = study.BASE/'sessions'/MODEL/CASE_ID
CLOSED_FOLDER = study.BASE/'timeout_close'/MODEL/CASE_ID
NATIVE_FOLDER_FOR = study.folder_for


def close():
    contract = study.contract()
    case = next(case for case in contract['cases'] if case['id'] == CASE_ID)
    with (ORIGINAL_FOLDER/'.lock').open('r') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = read(ORIGINAL_FOLDER/'state.json')
        ledger = read_rows(ORIGINAL_FOLDER/'ledger.jsonl')
        error = read(ORIGINAL_FOLDER/'last_api_error.json')
        require(error['type'] == 'APITimeoutError', 'Expected recorded transport timeout')
        require(not (ORIGINAL_FOLDER/'complete.json').exists(), 'Original already complete')
        require([i for i, row in enumerate(ledger) if row['status']=='unknown']==[len(ledger)-1], 'Expected one trailing hold')
        event, held = state['events'][-1], ledger[-1]
        require(state['status']=='running' and event['status']=='requesting', 'Expected interrupted request')
        require(len(state['events'])==len(ledger), 'Event and ledger disagree')
        using_repair = len(state['events'])-1 >= state.get('event_prefix_count', float('inf'))
        output = contract['repair_output_tokens'] if using_repair else contract['normal_output_tokens']
        quote_for_next = quote(event['messages'], event['schema'],
                               {'model':contract['models'][MODEL], 'max_output_tokens':output},
                               contract['profiles'][MODEL])
        require(quote_for_next==held['request_quote'] and quote_for_next['reserved_usd']==held['reserved_usd'], 'Hold quote differs')
        used = spend(ledger)
        budget = Decimal(str(case['collection_cap_usd']))
        require(used <= budget < used + Decimal(str(held['reserved_usd'])), 'Original request could still be funded')
        points = study.points_from(state, ledger)
        for objective in case['objectives']:
            scored = study.prefix(points, case['baseline_score'], objective)
            require(scored['closed'] or used + Decimal(str(held['reserved_usd'])) > Decimal(str(objective['cap_usd'])),
                    'An objective could continue')
        CLOSED_FOLDER.mkdir(parents=True, exist_ok=True)
        source_hashes = {str((ORIGINAL_FOLDER/name).relative_to(study.ROOT)):sha(ORIGINAL_FOLDER/name)
                         for name in ('state.json','ledger.jsonl','last_api_error.json','run.log')}
        write_json_atomic(CLOSED_FOLDER/'state.json', {**state, 'status':'budget_exhausted_after_timeout_hold',
                                                      'best_cv':points[-1]['best_cv']})
        ledger_path = CLOSED_FOLDER/'ledger.jsonl'
        ledger_path.write_bytes((ORIGINAL_FOLDER/'ledger.jsonl').read_bytes())
        receipt = {'state_sha256':sha(CLOSED_FOLDER/'state.json'), 'ledger_sha256':sha(ledger_path),
                   'contract_sha256':sha(study.BASE/'contract.json'), 'model':MODEL, 'case_id':CASE_ID,
                   'status':'budget_exhausted_after_timeout_hold', 'slots':len(state['results']),
                   'hold_index':len(ledger)-1, 'held_usd':held['reserved_usd'],
                   'budget_usd':float(used),'remaining_usd':float(budget-used),
                   'known_usage_usd':float(spend(ledger[:-1],False)),
                   'source_sha256':source_hashes,'new_api_calls':0}
        write_json_atomic(CLOSED_FOLDER/'complete.json',receipt)
        print({k:v for k,v in receipt.items() if k not in ('source_sha256','state_sha256','ledger_sha256','contract_sha256')})


def folder_for(model, case):
    if model==MODEL and case['id']==CASE_ID:
        require((CLOSED_FOLDER/'complete.json').exists(), 'Verify timeout closure first')
        return CLOSED_FOLDER
    return NATIVE_FOLDER_FOR(model,case)


def known_spend(rows, conservative=True):
    if conservative:
        return spend(rows, True)
    unknown = [r for r in rows if r['status']=='unknown']
    if unknown:
        receipt = read(CLOSED_FOLDER/'complete.json')
        require(len(unknown)==1 and unknown==rows[-1:] and
                unknown[0]['session']==CASE_ID and unknown[0]['reserved_usd']==receipt['held_usd'],
                'Unexpected unknown usage')
    return spend([r for r in rows if r['status']!='unknown'], False)


def use_closed_view():
    from scripts.attainable_target_gate import verify_hashes
    receipt=read(CLOSED_FOLDER/'complete.json')
    verify_hashes(study.ROOT,receipt['source_sha256'])
    require(receipt['contract_sha256']==sha(study.BASE/'contract.json') and
            receipt['state_sha256']==sha(CLOSED_FOLDER/'state.json') and
            receipt['ledger_sha256']==sha(CLOSED_FOLDER/'ledger.jsonl') and
            receipt['ledger_sha256']==sha(ORIGINAL_FOLDER/'ledger.jsonl'),
            'Closed-session provenance changed')
    study.folder_for=folder_for
    study.spend=known_spend


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['close','remaining','summarize'])
    p.add_argument('--workers',type=int,default=3)
    p.add_argument('--live',action='store_true')
    args=p.parse_args()
    if args.action=='close':
        close()
    else:
        use_closed_view()
        if args.action=='remaining':
            batch.main('remaining',args.workers,args.live)
        else:
            study.summarize()
