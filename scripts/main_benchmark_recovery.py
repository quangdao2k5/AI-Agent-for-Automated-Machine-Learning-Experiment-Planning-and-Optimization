"""Close uncertain API sessions as infrastructure failures; never resend their requests.
New sessions use a fresh ledger segment, charging all older reservations once.
Frozen search methods, prompts, folds, caps and raw historical ledgers stay unchanged.
"""
from contextlib import ExitStack
import fcntl
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import main_benchmark as b


def segments():
    return [b.BASE/'ledger.jsonl',*sorted(b.BASE.glob('recovery_*/ledger.jsonl'))]


def all_calls():return [r for p in segments() for r in b.read_rows(p)]


def dispositions():
    p=b.BASE/'infrastructure_dispositions.json'
    return b.read(p) if p.exists() else []


def close_unknown_sessions():
    closed=dispositions();known={x['session'] for x in closed}
    for ledger in segments():
        for row in b.read_rows(ledger):
            if row['status']!='unknown' or row['session'] in known:continue
            cid,method=row['session'].split(':');folder=b.BASE/'sessions'/cid/method
            manifest=b.read(folder/'session.json')
            if manifest['status']!='interrupted':raise ValueError('Unknown request may still be active')
            entries=b.read_rows(folder/'decisions.jsonl')
            if entries[-1]['status'] not in ('api_failed','interrupted_request'):raise ValueError('Not a known API interruption')
            error=b.read(ledger.parent/'last_api_error.json')
            if error['type'] not in ('APITimeoutError','APIConnectionError'):raise ValueError('Nontransient API error needs explicit review')
            history=[b.ExperimentResult.from_dict(r) for r in b.read_rows(folder/'results.jsonl')]
            b.runner.summarize(folder,manifest['contract']['case']['request'],history,'interrupted')
            closed.append({'session':row['session'],'reason':error['type'],'disposition':'closed_infrastructure_failure_no_retry',
                           'reserved_usd':row['reserved_usd'],'ledger':str(ledger.relative_to(ROOT)),
                           'ledger_sha256':b.sha(ledger),'committed_slots':len(history),
                           'decision_id':entries[-1]['decision_id'],'include_in_primary_denominator':True})
            known.add(row['session'])
    b.write_json_atomic(b.BASE/'infrastructure_dispositions.json',closed)
    return known


def run():
    contract=b.freeze();plan=contract['plan'];policy=b.read(ROOT/plan['policy_path'])
    with ExitStack() as stack:
        for p in [*((ROOT/r['path']).parent/'.lock' for r in plan['prior_ledgers']),b.BASE/'.lock']:
            f=stack.enter_context(p.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        closed=close_unknown_sessions()
        old=segments()
        if len(old)>1 and not any(r['status']=='unknown' for r in b.read_rows(old[-1])):
            stage=old[-1].parent;frozen=b.read(stage/'contract.json');config=frozen['config']
            if frozen['recovery_script_sha256']!=b.sha(Path(__file__)):raise ValueError('Recovery implementation changed')
        else:
            stage=b.BASE/f'recovery_{len(old):02d}';stage.mkdir(parents=True,exist_ok=True)
            used=sum((b.spend(b.read_rows(p)) for p in old),b.amount(0))
            config={**plan['execution'],'stage_cap_usd':float(b.amount(plan['execution']['stage_cap_usd'])-used),
                    'prior_ledgers':[*plan['prior_ledgers'],*[{'path':str(p.relative_to(ROOT)),'sha256':b.sha(p)} for p in old]]}
            frozen={'config':config,'recovery_script_sha256':b.sha(Path(__file__)),
                    'original_contract_sha256':b.sha(b.BASE/'contract.json'),'rule':'Uncertain sessions closed and retained; only unstarted sessions use new ledger segment.'}
            b.write_json_atomic(stage/'contract.json',frozen)
            (stage/'recovery_source.py').write_bytes(Path(__file__).read_bytes())
        for cid in plan['case_ids']:
            bundle=b.runtime.load_case(cid)
            for method in plan['methods']:
                if cid+':'+method in closed:continue
                folder=b.BASE/'sessions'/cid/method
                previous=b.read(folder/'session.json') if (folder/'session.json').exists() else None
                if previous and previous['status'] in b.TERMINAL:continue
                if previous and previous['status']=='interrupted':raise ValueError('Unexpected interruption needs reconciliation')
                if method in b.LOCAL:
                    from types import SimpleNamespace
                    client=SimpleNamespace(method=method)
                else:
                    client=b.Client(ROOT,config,stage/'ledger.jsonl',cid+':'+method,method=method,
                                    case_cap=policy['groups'][bundle.case['group']]['cap_usd'])
                print(json.dumps({'start':cid,'method':method,'ledger_segment':stage.name}),flush=True)
                result=b.runner.run_case(bundle,client,folder,config,resume=previous is not None)
                print(json.dumps({'finished':method,**result}),flush=True)


def reporting_mode():
    """Expose all ledger segments to analysis without rewriting any original ledger."""
    original=b.read_rows
    closed=dispositions()
    for row in closed:
        if b.sha(ROOT/row['ledger'])!=row['ledger_sha256']:raise ValueError('Closed ledger changed')
    for ledger in segments()[1:]:
        frozen=b.read(ledger.parent/'contract.json')
        if frozen['recovery_script_sha256']!=b.sha(ledger.parent/'recovery_source.py'):raise ValueError('Recovery archive changed')
        if frozen['original_contract_sha256']!=b.sha(b.BASE/'contract.json'):raise ValueError('Original contract changed')
    def combined(path):
        if Path(path)==b.BASE/'ledger.jsonl':return [r for p in segments() for r in original(p)]
        return original(path)
    b.read_rows=combined
    # Only explicitly reconciled infrastructure failures are terminal.
    b.TERMINAL.add('interrupted')
    for folder in (b.BASE/'sessions').glob('*/*'):
        p=folder/'session.json'
        if p.exists() and b.read(p)['status']=='interrupted':
            if folder.parent.name+':'+folder.name not in {r['session'] for r in closed}:raise ValueError('Unreconciled interruption')


if __name__=='__main__':
    command=sys.argv[1]
    if command=='run':run()
    else:
        reporting_mode()
        if command=='finalize':b.finalize()
        elif command=='summarize':b.summarize()
        else:raise ValueError(command)
