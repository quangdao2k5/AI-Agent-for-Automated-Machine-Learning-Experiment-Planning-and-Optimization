"""Audit completed search traces without evaluating held-out test data."""
import sys,json,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.matched_v1.data import BASE
from scripts.matched_v1.runner import TERMINAL
from scripts.matched_v1.decision import validate_response,build_request
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.schemas import ExperimentResult
from src.storage import write_json_atomic


def audit_llm(session,case):
    path=BASE/'sessions'/session['id']/'state.json';state=read(path)
    if state['session']!=session or state['status'] not in TERMINAL:raise ValueError('Unfinished/mismatched session')
    initial=read(BASE/'initial'/case['case_id']/'result.json')
    if state['results'][0]!=initial:raise ValueError('Initial result changed')
    history=[ExperimentResult.from_dict(r) for r in state['results']]
    byid={r.experiment_id:r for r in history}
    if len(byid)!=len(history):raise ValueError('Duplicate result ID')
    checked=0;claims=0;plans=[]
    for event in state['events']:
        prefix=history[:event['turn']-1]
        prior_errors=[e['error'] for e in state['events'] if e['turn']==event['turn'] and e['attempt']<event['attempt'] and 'error' in e]
        msgs,schema,supplied=build_request(prefix,case['metadata'],feedback=session['method']=='with_feedback',previous_plans=plans,validation_errors=prior_errors)
        if event['messages']!=msgs or event['schema']!=schema or event['supplied']!=supplied:raise ValueError('Logged request differs from reproducible context/schema')
        if event['status']=='executed':
            cfg,d,audit=validate_response(event['raw_response'],schema,supplied,prefix,dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=event['experiment_id'])
            result=byid[event['experiment_id']]
            if cfg!=result.config or cfg.to_dict()!=event['config'] or d!=event['decision']:raise ValueError('Response/result binding differs')
            plans.append({'experiment_id':event['experiment_id'],**{k:d[k] for k in ('hypothesis','expected_outcome','reflection')}})
            checked+=1;claims+=audit['structured_claims_checked']
        elif event['status'] not in ('rejected','budget_exhausted'):
            raise ValueError('Unresolved event')
    if checked!=len(history)-1:raise ValueError('Unbound ML result')
    return {'session':session['id'],'status':state['status'],'ml_results':len(history),
            'executed_decisions_checked':checked,'structured_claims_checked':claims,
            'rejected_outputs':sum(e['status']=='rejected' for e in state['events']),
            'state_sha256':sha(path)}


def main():
    p=argparse.ArgumentParser();p.add_argument('--stage1',action='store_true');args=p.parse_args()
    matrix=read(BASE/'matrix.json');contract=read(BASE/'runtime_contract.json')
    for name,digest in contract['sources'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Frozen runtime changed')
    llm=[s for s in matrix['sessions'] if s['cap_usd']>0]
    sessions=llm[:2] if args.stage1 else llm
    checked=[]
    for s in sessions:
        case=next(c for c in matrix['cases'] if c['case_id']==s['case_id'])
        checked.append(audit_llm(s,case))
    paths=[BASE/'ledger.jsonl'] if args.stage1 else [BASE/'ledger.jsonl',*sorted((BASE/'shards').glob('*/ledger.jsonl'))]
    rows=[r for path in paths for r in read_rows(path)]
    if any(r['status']!='response' or r.get('budget_anomaly') for r in rows):raise ValueError('Unknown or anomalous API usage')
    allowed={s['id'] for s in sessions}
    if any(r['session'] not in allowed for r in rows):raise ValueError('Unexpected ledger session')
    ids=[r['response_id'] for r in rows]
    if len(set(ids))!=len(ids):raise ValueError('Duplicate API accounting')
    byid={r['response_id']:r for r in rows}
    for s in sessions:
        if float(spend([r for r in rows if r['session']==s['id']]))>s['cap_usd']+1e-12:raise ValueError('Case cap exceeded')
        state=read(BASE/'sessions'/s['id']/'state.json')
        for event in state['events']:
            if 'response_id' in event:
                row=byid.get(event['response_id'])
                if row is None or row['session']!=s['id'] or row['model']!=matrix['model']['id']:
                    raise ValueError('Response not bound to matching paid request')
    report={'passed':True,'scope':'stage1' if args.stage1 else 'all_llm',
            'sessions':checked,'runtime_contract_sha256':sha(BASE/'runtime_contract.json'),
            'ledger_sha256':sha(BASE/'ledger.jsonl'),'budget_usd':float(spend(rows)),
            'usage_usd':float(spend(rows,False)),'api_responses':len(rows),'test_access':False}
    write_json_atomic(BASE/('stage1_audit.json' if args.stage1 else 'llm_audit.json'),report)
    print(json.dumps({k:v for k,v in report.items() if k!='sessions'},indent=2))


if __name__=='__main__':main()
