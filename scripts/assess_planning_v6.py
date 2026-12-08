"""Replay/audit and confirm the development pilot. Never evaluates held-out tests."""
import sys,json,argparse,hashlib
from pathlib import Path
from dataclasses import replace
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_planning_v6 import BASE,OLD,freeze
from scripts.matched_v1.data import bundle
from scripts.planning_v6.decision import build_request,validate_response,key
from scripts.planning_v6.runner import TERMINAL
from scripts.quality_v1.selection import shortlist,confirmation_winner
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from scripts.selection_v2.guard import quote
from src.schemas import ExperimentResult
from src.runner import run_experiment
from src.storage import write_json_atomic


def audit(session,case,state,contract):
    h=[ExperimentResult.from_dict(r) for r in state['results']]
    if state['session']!=session or state['status'] not in TERMINAL:raise ValueError('Not terminal')
    if state['results'][0]!=read(OLD/'initial'/case['case_id']/'result.json'):raise ValueError('Initial differs')
    if len({r.experiment_id for r in h})!=len(h):raise ValueError('Duplicate trial ID')
    byid={r.experiment_id:r for r in h};plans=[];executed=0
    ledger=read_rows(BASE/'sessions'/session['id']/'ledger.jsonl')
    if any(r['status']!='response' or r.get('budget_anomaly') or r['session']!=session['id'] or r['model']!=contract['model']['id'] for r in ledger):raise ValueError('Unresolved accounting')
    if len({r['response_id'] for r in ledger})!=len(ledger):raise ValueError('Duplicate API response')
    paid={r['response_id']:r for r in ledger}
    if float(spend(ledger))>session['cap_usd']+1e-12:raise ValueError('Cap exceeded')
    for e in state['events']:
        errors=[x['error'] for x in state['events'] if x['turn']==e['turn'] and x['attempt']<e['attempt'] and 'error' in x]
        messages,schema,ctx=build_request(h[:e['turn']-1],case['metadata'],feedback=session['method']=='with_feedback',previous_plans=plans,validation_errors=errors)
        if messages!=e['messages'] or schema!=e['schema'] or ctx!=e['supplied']:raise ValueError('Request reconstruction mismatch')
        if e['status']=='executed':
            cfg,d,a=validate_response(e['raw_response'],schema,ctx,h[:e['turn']-1],dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=e['experiment_id'])
            if cfg!=byid[e['experiment_id']].config or cfg.to_dict()!=e['config'] or d!=e['decision'] or a!=e['audit']:raise ValueError('Execution binding mismatch')
            row=paid[e['response_id']]
            q=quote(messages,schema,{'model':contract['model'],'max_output_tokens':contract['max_output_tokens']},contract['profile'])
            if q!=row['request_quote']:raise ValueError('Paid request mismatch')
            plans.append({'experiment_id':e['experiment_id'],**{k:d[k] for k in ('hypothesis','expected_outcome','reflection','next_plan')}})
            executed+=1
        elif e['status'] not in ('rejected','budget_exhausted'):raise ValueError('Unresolved event')
    if executed!=len(h)-1:raise ValueError('Unbound result')
    return {'passed':True,'results':len(h),'rejected':sum(e['status']=='rejected' for e in state['events']),
            'usage_usd':float(spend(ledger,False)),'budget_usd':float(spend(ledger)),'responses':len(ledger)}


def confirm(case,session,state,contract_path,b):
    folder=BASE/'sessions'/session['id'];dest=folder/'selection.json'
    lock={'state_sha256':sha(folder/'state.json'),'confirmation_contract_sha256':sha(contract_path)}
    if dest.exists():
        found=read(dest)
        if any(found[k]!=v for k,v in lock.items()):raise ValueError('Selection source changed')
        return found
    candidates=shortlist([ExperimentResult.from_dict(r) for r in state['results']]);scores={};details=[]
    for c in candidates:
        digest=hashlib.sha256(key(c.config,b['metadata']).encode()).hexdigest();metrics=[];paths=[]
        for repeat,fold in case['confirmation_folds'].items():
            path=BASE/'confirmation'/case['case_id']/f'{digest}_{repeat}.json'
            old_path=OLD/'confirmation'/case['case_id']/path.name
            if not path.exists():
                if old_path.exists():
                    result=read(old_path)
                    if key(ExperimentResult.from_dict(result).config,b['metadata'])!=key(c.config,b['metadata']):raise ValueError('Cache config mismatch')
                    write_json_atomic(path,result)
                    write_json_atomic(path.with_suffix('.provenance.json'),{'reused_from':str(old_path.relative_to(ROOT)),'sha256':sha(old_path)})
                else:
                    marker=path.with_suffix('.started')
                    if marker.exists():raise ValueError('Interrupted confirmation; inspect before rerunning')
                    marker.parent.mkdir(parents=True,exist_ok=True);marker.write_text('CPU started')
                    cfg=replace(c.config,experiment_id=f'confirm_{digest[:12]}_{repeat}')
                    result=run_experiment(cfg,b['X'],b['y'],[(np.array(tr),np.array(va)) for tr,va in fold],list(b['X'].columns),[],timeout=120)
                    write_json_atomic(path,result.to_dict())
            result=read(path);metrics.append(result['mean_cv_macro_f1'] if result['status']=='success' else None)
            paths.append({'path':str(path.relative_to(ROOT)),'sha256':sha(path)})
        scores[c.experiment_id]=metrics;details.append({'experiment_id':c.experiment_id,'config':c.config.to_dict(),'scores':metrics,'results':paths})
    winner=confirmation_winner(candidates,scores)
    out={**lock,'session':session,'test_access':False,'confirmation_candidates':details,
         'selected_config':(winner or candidates[0]).config.to_dict(),'confirmation_failed':winner is None,
         'confirmed_cv':sum(scores[winner.experiment_id])/2 if winner else None}
    write_json_atomic(dest,out);return out


def historical_mean(session):
    selection=read(OLD/'sessions'/session['id']/'selection.json')
    chosen=selection['selected_config']['experiment_id']
    values=next(c['scores'] for c in selection['confirmation_candidates'] if c['experiment_id']==chosen)
    return sum(values)/2 if all(x is not None for x in values) else None


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',action='store_true');args=p.parse_args()
    contract=freeze()
    oldcp=read(OLD/'confirmation_contract.json')
    for name,digest in oldcp['sources'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Historical confirmation code changed')
    cp=BASE/'confirmation_contract.json'
    fixed={'runtime_contract_sha256':sha(BASE/'contract.json'),'source_sha256':sha(Path(__file__)),
           'reused_confirmation_contract_sha256':sha(OLD/'confirmation_contract.json'),'test_access':False}
    if cp.exists():
        if read(cp)!=fixed:raise ValueError('Confirmation protocol changed')
    else:write_json_atomic(cp,fixed)
    if not args.run:print('Confirmation preflight OK');return
    rows=[];audits=[]
    for case in contract['cases']:
        b=bundle(case['data_id'],case['seed'])
        if b['split']!=case['split'] or b['data']!=case['data']:raise ValueError('Data changed')
        for s in [s for s in contract['sessions'] if s['case_id']==case['case_id']]:
            path=BASE/'sessions'/s['id']/'state.json'
            if not path.exists() or read(path)['status'] not in TERMINAL:continue
            state=read(path);a=audit(s,case,state,contract);audits.append({'session':s['id'],**a})
            selected=confirm(case,s,state,cp,b)
            rows.append({'dataset':case['data']['name'],'case_id':case['case_id'],'method':s['method'],'version':'v6',
                         'search_cv':state['best_cv'],'confirmed_cv':selected['confirmed_cv'],'trials':len(state['results']),
                         'status':state['status'],**a})
            oldstate=read(OLD/'sessions'/s['id']/'state.json')
            rows.append({'dataset':case['data']['name'],'case_id':case['case_id'],'method':s['method'],'version':'v1',
                         'search_cv':oldstate['best_cv'],'confirmed_cv':historical_mean(s),'trials':len(oldstate['results']),'status':oldstate['status']})
            print('Confirmed',s['id'],selected['confirmed_cv'],flush=True)
        for method in ('random_search','optuna_tpe','rule_based'):
            sid={'id':f"{case['case_id']}/{method}/repeat_1"}
            st=read(OLD/'sessions'/sid['id']/'state.json')
            rows.append({'dataset':case['data']['name'],'case_id':case['case_id'],'method':method,'version':'v1',
                         'search_cv':st['best_cv'],'confirmed_cv':historical_mean(sid),'trials':len(st['results'])})
    result={'scope':'development only, one seed, one repeat','completed_v6':len(audits),'expected_v6':6,
            'all_audits_passed':all(a['passed'] for a in audits),'rows':rows,'audits':audits,
            'usage_usd':sum(a['usage_usd'] for a in audits),'budget_usd':sum(a['budget_usd'] for a in audits),
            'sum_case_caps_usd':contract['total_session_caps_usd'],'test_access':False}
    write_json_atomic(BASE/'development_comparison.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('rows','audits')},indent=2))

if __name__=='__main__':main()
