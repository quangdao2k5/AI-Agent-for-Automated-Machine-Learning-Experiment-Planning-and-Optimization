"""Audit nine-fold search and evaluate locked choices on development audit folds."""
import sys,json,hashlib,statistics
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_quality_study import freeze
from scripts.quality_study_v1.repeated import BASE,aggregate
from scripts.planning_v7.decision import build_request,validate_response
from scripts.planning_v7_repair.decision import build_request as repair_request,validate_response as repair_validate
from scripts.planning_v6.decision import key
from scripts.grounded_suite import read,sha,validate_result_context
from scripts.matched_v1.data import bundle
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from scripts.selection_v2.guard import quote
from src.schemas import ExperimentResult
from src.storage import write_json_atomic,get_best_so_far
from src.data_manager import validate_cv_folds
from src.runner import run_experiment


def session_inputs(s):
    """Resolve an explicit continuation without erasing its failed request."""
    parent=BASE/'sessions'/s['id']
    recovered=ROOT/'artifacts/quality_study_recovery_v1/sessions'/s['id']
    if not (recovered/'selection.json').exists():
        return parent,read_rows(parent/'ledger.jsonl') if s['cap_usd'] else [],[]
    contract=read(recovered/'contract.json');old=read(parent/'state.json');state=read(recovered/'state.json')
    selection=read(recovered/'selection.json');rows=read_rows(parent/'ledger.jsonl');new=read_rows(recovered/'ledger.jsonl')
    if (contract['session']!=s or contract['parent_state_sha256']!=sha(parent/'state.json')
            or contract['parent_ledger_sha256']!=sha(parent/'ledger.jsonl')
            or contract['parent_contract_sha256']!=sha(BASE/'contract.json')
            or selection['recovery_contract_sha256']!=sha(recovered/'contract.json')):
        raise ValueError('Unbound infrastructure continuation')
    for name,digest in contract['sources'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Recovery source changed')
    if (rows[-1]['status']!='unknown' or any(r['status']!='response' for r in rows[:-1])
            or read(parent/'last_api_error.json')['type']!='RateLimitError'
            or old['events'][-1]!=contract['failed_request'] or old['events'][-1]['status']!='requesting'):
        raise ValueError('Unexplained discarded request')
    if state['results'][:len(old['results'])]!=old['results'] or state['events'][:len(old['events'])-1]!=old['events'][:-1]:
        raise ValueError('Recovery changed completed prefix')
    output_limit=2000 if old.get('phase')=='repair' else 4000
    q=quote(old['events'][-1]['messages'],old['events'][-1]['schema'],
            {'model':contract['config']['model'],'max_output_tokens':output_limit},freeze()['profile'])
    if rows[-1]['request_quote']!=q:raise ValueError('Failed request reservation mismatch')
    if any(r['status']!='response' for r in new):raise ValueError('Unresolved new recovery request')
    if len(rows)+len(new)>46 or float(spend(rows+new))>s['cap_usd']+1e-12:raise ValueError('Recovery exceeded original allowance')
    return recovered,rows+new,[rows[-1]]


def audit_search(s,case,state,c,*,ledger_rows=None,retained_unknown=None):
    b=bundle(case['data_id'],case['seed']);h=[ExperimentResult.from_dict(r) for r in state['results']]
    if state['session']!=s or state['status'] not in ('completed','budget_exhausted','invalid_output_stop'):raise ValueError('Unfinished session')
    if state['results'][0]!=read(BASE/'initial'/case['case_id']/'result.json'):raise ValueError('Initial differs')
    folds={'primary':case['split']['cv_folds'],**case['confirmation_folds']}
    for r in h:
        digest=hashlib.sha256(key(r.config,b['metadata']).encode()).hexdigest();parts=[]
        for tag,f in folds.items():
            path=BASE/'cache'/case['case_id']/f'{digest}_{tag}.json';raw=read(path)
            if raw['status']=='success':validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':f})
            if key(ExperimentResult.from_dict(raw).config,b['metadata'])!=key(r.config,b['metadata']):raise ValueError('Cache mismatch')
            source=read(path.with_suffix('.provenance.json'))
            if 'reused_from' in source and sha(ROOT/source['reused_from'])!=source['sha256']:raise ValueError('Reused result source changed')
            parts.append(ExperimentResult.from_dict(raw))
        rebuilt=aggregate(r.config,parts,0)
        for field in ('status','cv_scores','train_scores','mean_cv_macro_f1','std_cv_macro_f1','mean_train_macro_f1','mean_cv_balanced_accuracy','confusion_matrices'):
            if getattr(rebuilt,field)!=getattr(r,field):raise ValueError('Nine-fold aggregate differs: '+field)
    rejected=0
    if s['cap_usd']:
        all_rows=read_rows(BASE/'sessions'/s['id']/'ledger.jsonl') if ledger_rows is None else ledger_rows
        unknown=[r for r in all_rows if r['status']=='unknown']
        if unknown!=(retained_unknown or []):raise ValueError('Unreconciled unknown receipt')
        if len(all_rows)>46 or float(spend(all_rows))>s['cap_usd']+1e-12:raise ValueError('Session allowance exceeded')
        ledger=[r for r in all_rows if r['status']!='unknown'];paid={r['response_id']:r for r in ledger if r['status']=='response'}
        if len(paid)!=len(ledger) or any(r.get('budget_anomaly') or r['session']!=s['id'] or r['model']!=c['model']['id'] for r in ledger):raise ValueError('Unresolved API accounting')
        if float(spend(ledger))>s['cap_usd']+1e-12:raise ValueError('Session cap exceeded')
        plans=[];checked=0;byid={r.experiment_id:r for r in h}
        offset=state.get('event_prefix_count',len(state['events']))
        receipt_index=0
        for event_index,e in enumerate(state['events']):
            repairing=event_index>=offset
            phase_events=state['events'][offset:] if repairing else state['events'][:offset]
            prefix=h[:e['turn']-1];errors=[x['error'] for x in phase_events if x['turn']==e['turn'] and x['attempt']<e['attempt'] and 'error' in x]
            request_builder=repair_request if repairing else build_request
            response_validator=repair_validate if repairing else validate_response
            messages,schema,ctx=request_builder(prefix,b['metadata'],feedback=s['method']=='with_feedback',previous_plans=plans,validation_errors=errors)
            if messages!=e['messages'] or schema!=e['schema'] or ctx!=e['supplied']:raise ValueError('Context replay differs')
            if e['status']!='budget_exhausted':
                row=ledger[receipt_index];receipt_index+=1
                q=quote(messages,schema,{'model':c['model'],'max_output_tokens':2000 if repairing else 4000},c['profile'])
                if row['request_quote']!=q:raise ValueError('Receipt/request mismatch')
                if 'response_id' in e and row['response_id']!=e['response_id']:raise ValueError('Receipt order mismatch')
            if e['status']=='executed':
                cfg,d,a=response_validator(e['raw_response'],schema,ctx,prefix,dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=e['experiment_id'])
                if cfg!=byid[e['experiment_id']].config or cfg.to_dict()!=e['config'] or d!=e['decision'] or a!=e['audit']:raise ValueError('Response/decision/result binding differs')
                q=quote(messages,schema,{'model':c['model'],'max_output_tokens':2000 if repairing else 4000},c['profile'])
                if paid[e['response_id']]['request_quote']!=q:raise ValueError('Request not bound to paid response')
                plans.append({'experiment_id':e['experiment_id'],**{k:d[k] for k in ('hypothesis','expected_outcome','reflection','next_plan')}});checked+=1
            elif e['status']=='rejected':rejected+=1
            elif e['status']!='budget_exhausted':raise ValueError('Unresolved event')
        if checked!=len(h)-1 or receipt_index!=len(ledger):raise ValueError('Unbound result/receipt')
    else:
        # Replay proposer journal without fitting; all aggregate results already checked.
        from scripts.verify_matched_study import replay_cpu
        replay_cpu(state,b)
    return {'passed':True,'trials':len(h),'rejected':rejected,'ml_failures':sum(r.status!='success' for r in h)}


def audit_case(case,selections,audit_cv_seeds):
    rows=[]
    b=bundle(case['data_id'],case['seed']);groups=b['X'].groupby(list(b['X'].columns),dropna=False,sort=False).ngroup().to_numpy()
    foldsets={}
    for seed in audit_cv_seeds:
        f=list(StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=seed).split(b['X'],b['y'],groups));validate_cv_folds(f,len(b['X']),b['y'].to_numpy(),groups);foldsets[str(seed)]=f
    for selected in [x for x in selections if x['session']['case_id']==case['case_id']]:
        cfg=ExperimentResult.from_dict({'experiment_id':selected['selected_config']['experiment_id'],'config':selected['selected_config'],'status':'success'}).config
        digest=hashlib.sha256(key(cfg,b['metadata']).encode()).hexdigest();scores=[];evidence=[]
        for tag,f in foldsets.items():
            path=BASE/'audit_measurements'/case['case_id']/f'{digest}_{tag}.json'
            if not path.exists():
                previous=ROOT/'artifacts/selection_quality_v2_development/measurements'/case['case_id']/f'{digest}_audit_{tag}.json'
                if previous.exists():
                    raw=read(previous);write_json_atomic(path.with_suffix('.source.json'),{'path':str(previous.relative_to(ROOT)),'sha256':sha(previous)})
                else:
                    marker=path.with_suffix('.started');marker.parent.mkdir(parents=True,exist_ok=True)
                    if marker.exists():raise ValueError('Interrupted audit fit; inspect before recovery')
                    marker.write_text('CPU started');raw=run_experiment(cfg,b['X'],b['y'],f,list(b['X'].columns),[],timeout=120).to_dict()
                write_json_atomic(path,raw)
            raw=read(path)
            source_path=path.with_suffix('.source.json')
            if source_path.exists():
                source=read(source_path)
                if sha(ROOT/source['path'])!=source['sha256']:
                    raise ValueError('Reused audit measurement changed')
            if key(ExperimentResult.from_dict(raw).config,b['metadata'])!=key(cfg,b['metadata']):raise ValueError('Audit config mismatch')
            if raw['status']=='success':validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':f})
            scores.append(raw['mean_cv_macro_f1'] if raw['status']=='success' else None);evidence.append({'path':str(path.relative_to(ROOT)),'sha256':sha(path)})
        rows.append({'dataset':case['data']['name'],'case_id':case['case_id'],'method':selected['session']['method'],'seed':case['seed'],'repeat':selected['session']['repeat'],'search_cv':selected['search_repeated_cv'],'audit_cv':sum(scores)/2 if all(v is not None for v in scores) else None,'measurements':evidence,'config':cfg.to_dict()})
        print('Audit',selected['session']['id'],rows[-1]['audit_cv'],flush=True)
    return rows


def main():
    c=freeze();selections=[];audits=[];all_receipts=[]
    if len(c['sessions'])!=63 or len({s['id'] for s in c['sessions']})!=63:
        raise ValueError('Incomplete or duplicate matrix')
    for s in c['sessions']:
        folder,receipts,unknown=session_inputs(s);selection=read(folder/'selection.json');state=read(folder/'state.json')
        if selection['state_sha256']!=sha(folder/'state.json') or selection['contract_sha256']!=sha(BASE/'contract.json'):raise ValueError('Unbound selection')
        h=[ExperimentResult.from_dict(r) for r in state['results']];best=get_best_so_far(h)
        if best.config.to_dict()!=selection['selected_config'] or best.mean_cv_macro_f1!=selection['search_repeated_cv']:raise ValueError('Not selected by frozen policy')
        case=next(x for x in c['cases'] if x['case_id']==s['case_id'])
        audits.append({'session':s['id'],**audit_search(s,case,state,c,ledger_rows=receipts,retained_unknown=unknown)});selections.append(selection);all_receipts.extend(receipts)
    for case in c['cases']:
        initial=read(BASE/'initial'/case['case_id']/'result.json')
        selections.append({'session':{'id':case['case_id']+'/initial_lr/repeat_1','case_id':case['case_id'],'method':'initial_lr','repeat':1},'selected_config':initial['config'],'search_repeated_cv':initial['mean_cv_macro_f1'],'initial_sha256':sha(BASE/'initial'/case['case_id']/'result.json')})
    lock={'selections':selections,'source_sha256':sha(Path(__file__)),'contract_sha256':sha(BASE/'contract.json')}
    lp=BASE/'audit_selection_lock.json'
    if lp.exists() and read(lp)!=lock:raise ValueError('Audit lock changed')
    write_json_atomic(lp,lock)
    if len(c['cases'])!=9 or len({x['case_id'] for x in c['cases']})!=9:
        raise ValueError('Audit cases must be unique')
    with ThreadPoolExecutor(max_workers=3) as pool:
        batches=list(pool.map(lambda case:audit_case(case,selections,c['audit_cv_seeds']),c['cases']))
    rows=[row for batch in batches for row in batch]
    expected={'with_feedback':18,'without_feedback':18,'random_search':9,'optuna_tpe':9,'rule_based':9,'initial_lr':9}
    if Counter(r['method'] for r in rows)!=expected or len({(r['case_id'],r['method'],r['repeat']) for r in rows})!=72:
        raise ValueError('Incomplete or duplicate audit rows')
    means={m:statistics.mean(r['audit_cv'] for r in rows if r['method']==m) if all(r['audit_cv'] is not None for r in rows if r['method']==m) else None for m in sorted({r['method'] for r in rows})}
    paid=[r for r in all_receipts if r['status']=='response']
    if len({r['response_id'] for r in paid})!=len(paid):raise ValueError('Duplicate billing')
    by_dataset={}
    for r in rows:by_dataset.setdefault((r['dataset'],r['method']),[]).append(r['audit_cv'])
    per_dataset=[{'dataset':ds,'method':method,'mean_audit_cv':statistics.mean(values) if all(v is not None for v in values) else None} for (ds,method),values in by_dataset.items()]
    paired=[]
    for case in c['cases']:
        for repeat in (1,2):
            pair={r['method']:r for r in rows if r['case_id']==case['case_id'] and r['repeat']==repeat and r['method'] in ('with_feedback','without_feedback')}
            a,b=pair['with_feedback']['audit_cv'],pair['without_feedback']['audit_cv']
            paired.append({'case_id':case['case_id'],'repeat':repeat,'delta':a-b if a is not None and b is not None else None})
    counts={'wins':sum(p['delta'] is not None and p['delta']>1e-12 for p in paired),'ties':sum(p['delta'] is not None and abs(p['delta'])<=1e-12 for p in paired),'losses':sum(p['delta'] is not None and p['delta']< -1e-12 for p in paired)}
    imported_ids={x['session']['id'] for x in c['imported']}
    fresh=[r for r in paid if r['session'] not in imported_ids]
    out={'scope':'development only; 3 datasets x 3 seeds x 2 LLM repeats; no independent generalization claim','complete':True,'rows':rows,'means':means,'per_dataset':per_dataset,'paired_deltas':paired,'paired_counts':counts,'audits':audits,'new_usage_usd':float(spend(fresh,False)),'usage_usd':float(spend(paid,False)),'budget_usd':float(spend(all_receipts)),'retained_unknown_requests':sum(r['status']=='unknown' for r in all_receipts),'total_cap_usd':c['matrix_cap_usd'],'api_responses':len(paid),'test_access':False,'audit_selection_lock_sha256':sha(lp)}
    write_json_atomic(BASE/'comparison.json',out);print(json.dumps({k:v for k,v in out.items() if k not in ('rows','audits','paired_deltas','per_dataset')},indent=2))

if __name__=='__main__':main()
