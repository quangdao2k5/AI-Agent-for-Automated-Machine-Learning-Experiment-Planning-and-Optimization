"""Continue frozen calibration; unknown calls consume their full reserved upper bound."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import json, hashlib, fcntl
import scripts.run_budget_calibration as cal
from src.proposer import ProposerFatalError
from src.storage import write_json_atomic


def bounded_costs(rows,session=None,conservative=False):
    total=0.
    for r in rows:
        if session is not None and r['session']!=session: continue
        if r['status']=='response': total+=r['upper_cost_usd' if conservative else 'cost_usd']
        elif r['status']=='unknown' and r.get('reserved_usd',0)>0:
            if conservative: total+=r['reserved_usd']
        else: raise ProposerFatalError('Unbounded unknown cost')
    return total


def partial(case,seed,spec,out):
    sid=f"{case['id']}/seed_{seed}/{spec['id']}";folder=out/'sessions'/sid
    results=cal.read_rows(folder/'results.jsonl');entries=cal.read_rows(folder/'decisions.jsonl')
    valid=[r for r in results if r['status']=='success'];best=max((r['mean_cv_macro_f1'] for r in valid),default=None)
    checkpoints=json.loads((folder/'checkpoints.json').read_text()) if (folder/'checkpoints.json').exists() else []
    calls=[r for r in cal.read_rows(out/'ledger.jsonl') if r['session']==sid]
    initial=results[0]['mean_cv_macro_f1'] if results else None
    row={'session':sid,'case':case['id'],'seed':seed,'model':spec['id'],'status':'infrastructure_interrupted',
         'slots':len(results),'successful_ml':len(valid),'initial_cv':initial,'best_cv':best,
         'gain':best-initial if best is not None and initial is not None else None,
         'cost_usd':bounded_costs(calls),'api_calls':len(calls),
         'invalid_outputs':sum(e.get('status')=='invalid_output' for e in entries),
         'duplicates':sum(e.get('status')=='rejected' for e in entries),
         'claims_checked':sum(e.get('evidence_validation',{}).get('claims_checked',0) for e in entries if e.get('status')=='executed'),
         'met_goal':checkpoints[-1]['met_goal'] if checkpoints else False,'checkpoints':checkpoints,'test_evaluated':False}
    write_json_atomic(folder/'summary.json',row);return row


def main():
    out=ROOT/'artifacts/week7/budget_calibration_v2_20261025'
    contract=json.loads((out/'contract.json').read_text())
    for name,digest in contract['sources'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest: raise ValueError('Frozen source changed: '+name)
    policy={'date':'2026-10-26','change':'Unknown timed-out requests retain full reservation in conservative spend; no automatic retry of partial sessions.',
            'original_contract_sha256':hashlib.sha256((out/'contract.json').read_bytes()).hexdigest(),
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    write_json_atomic(out/'continuation_policy.json',policy)
    cal.costs=bounded_costs
    config=contract['config'];reports=[]
    with (out/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for seed in config['seeds']:
            for case in config['cases']:
                for spec in config['models']:
                    folder=out/'sessions'/f"{case['id']}/seed_{seed}/{spec['id']}"
                    if (folder/'decisions.jsonl').exists() and not (folder/'summary.json').exists():
                        row=partial(case,seed,spec,out)
                    else:
                        try: row=cal.run_one(case,seed,spec,config,out)
                        except ProposerFatalError:
                            row=partial(case,seed,spec,out)
                    calls=[r for r in cal.read_rows(out/'ledger.jsonl') if r['session']==row['session']]
                    row['usage_incomplete']=any(r['status']!='response' for r in calls)
                    row['conservative_spend_usd']=bounded_costs(calls,conservative=True)
                    write_json_atomic(folder/'summary.json',row)
                    reports.append(row);write_json_atomic(out/'summary.json',reports)
                    print(json.dumps({'progress':len(reports),'session':row['session'],'status':row['status'],
                                     'known_total_usd':bounded_costs(cal.read_rows(out/'ledger.jsonl')),
                                     'upper_total_usd':bounded_costs(cal.read_rows(out/'ledger.jsonl'),conservative=True)}),flush=True)

if __name__=='__main__':main()
