"""Audit nine-fold search and evaluate locked choices on development audit folds."""
import sys,json,hashlib,statistics
from pathlib import Path
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_planning_v7 import freeze
from scripts.planning_v7.repeated import BASE,aggregate
from scripts.planning_v7.decision import build_request,validate_response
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


def audit_search(s,case,state,c):
    b=bundle(case['data_id'],case['seed']);h=[ExperimentResult.from_dict(r) for r in state['results']]
    if state['session']!=s or state['status'] not in ('completed','budget_exhausted','invalid_output_stop'):raise ValueError('Unfinished session')
    if state['results'][0]!=read(BASE/'initial'/case['case_id']/'result.json'):raise ValueError('Initial differs')
    folds={'search42':case['split']['cv_folds'],**case['confirmation_folds']}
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
        ledger=read_rows(BASE/'sessions'/s['id']/'ledger.jsonl');paid={r['response_id']:r for r in ledger if r['status']=='response'}
        if len(paid)!=len(ledger) or any(r.get('budget_anomaly') or r['session']!=s['id'] or r['model']!=c['model']['id'] for r in ledger):raise ValueError('Unresolved API accounting')
        if float(spend(ledger))>s['cap_usd']+1e-12:raise ValueError('Session cap exceeded')
        plans=[];checked=0;byid={r.experiment_id:r for r in h}
        for e in state['events']:
            prefix=h[:e['turn']-1];errors=[x['error'] for x in state['events'] if x['turn']==e['turn'] and x['attempt']<e['attempt'] and 'error' in x]
            messages,schema,ctx=build_request(prefix,b['metadata'],feedback=s['method']=='with_feedback',previous_plans=plans,validation_errors=errors)
            if messages!=e['messages'] or schema!=e['schema'] or ctx!=e['supplied']:raise ValueError('Context replay differs')
            if e['status']=='executed':
                cfg,d,a=validate_response(e['raw_response'],schema,ctx,prefix,dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=e['experiment_id'])
                if cfg!=byid[e['experiment_id']].config or cfg.to_dict()!=e['config'] or d!=e['decision'] or a!=e['audit']:raise ValueError('Response/decision/result binding differs')
                q=quote(messages,schema,{'model':c['model'],'max_output_tokens':c['max_output_tokens']},c['profile'])
                if paid[e['response_id']]['request_quote']!=q:raise ValueError('Request not bound to paid response')
                plans.append({'experiment_id':e['experiment_id'],**{k:d[k] for k in ('hypothesis','expected_outcome','reflection','next_plan')}});checked+=1
            elif e['status']=='rejected':rejected+=1
            elif e['status']!='budget_exhausted':raise ValueError('Unresolved event')
        if checked!=len(h)-1:raise ValueError('Unbound ML result')
    else:
        # Replay proposer journal without fitting; all aggregate results already checked.
        from scripts.verify_matched_study import replay_cpu
        replay_cpu(state,b)
    return {'passed':True,'trials':len(h),'rejected':rejected,'ml_failures':sum(r.status!='success' for r in h)}


def main():
    c=freeze();selections=[];audits=[]
    for s in c['sessions']:
        folder=BASE/'sessions'/s['id'];selection=read(folder/'selection.json');state=read(folder/'state.json')
        if selection['state_sha256']!=sha(folder/'state.json') or selection['contract_sha256']!=sha(BASE/'contract.json'):raise ValueError('Unbound selection')
        h=[ExperimentResult.from_dict(r) for r in state['results']];best=get_best_so_far(h)
        if best.config.to_dict()!=selection['selected_config'] or best.mean_cv_macro_f1!=selection['search_repeated_cv']:raise ValueError('Not selected by frozen policy')
        case=next(x for x in c['cases'] if x['case_id']==s['case_id'])
        audits.append({'session':s['id'],**audit_search(s,case,state,c)});selections.append(selection)
    lock={'selections':selections,'source_sha256':sha(Path(__file__)),'contract_sha256':sha(BASE/'contract.json')}
    lp=BASE/'audit_selection_lock.json'
    if lp.exists() and read(lp)!=lock:raise ValueError('Audit lock changed')
    write_json_atomic(lp,lock)
    rows=[]
    for case in c['cases']:
        b=bundle(case['data_id'],case['seed']);groups=b['X'].groupby(list(b['X'].columns),dropna=False,sort=False).ngroup().to_numpy()
        foldsets={}
        for seed in c['audit_cv_seeds']:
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
                if key(ExperimentResult.from_dict(raw).config,b['metadata'])!=key(cfg,b['metadata']):raise ValueError('Audit config mismatch')
                if raw['status']=='success':validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':f})
                scores.append(raw['mean_cv_macro_f1'] if raw['status']=='success' else None);evidence.append({'path':str(path.relative_to(ROOT)),'sha256':sha(path)})
            rows.append({'dataset':case['data']['name'],'case_id':case['case_id'],'method':selected['session']['method'],'search_cv':selected['search_repeated_cv'],'audit_cv':sum(scores)/2 if all(v is not None for v in scores) else None,'measurements':evidence,'config':cfg.to_dict()})
            print('Audit',selected['session']['id'],rows[-1]['audit_cv'],flush=True)
    means={m:statistics.mean(r['audit_cv'] for r in rows if r['method']==m) if all(r['audit_cv'] is not None for r in rows if r['method']==m) else None for m in sorted({r['method'] for r in rows})}
    ledgers=[BASE/'sessions'/s['id']/'ledger.jsonl' for s in c['sessions'] if s['cap_usd']]
    paid=[r for p in ledgers for r in read_rows(p)]
    if len({r['response_id'] for r in paid})!=len(paid):raise ValueError('Duplicate billing')
    out={'scope':'development only; seed 42; one repeat; no independent generalization claim','complete':True,'rows':rows,'means':means,'audits':audits,'usage_usd':float(spend(paid,False)),'budget_usd':float(spend(paid)),'total_cap_usd':c['total_llm_caps_usd'],'api_responses':len(paid),'test_access':False,'audit_selection_lock_sha256':sha(lp)}
    write_json_atomic(BASE/'comparison.json',out);print(json.dumps({k:v for k,v in out.items() if k not in ('rows','audits')},indent=2))

if __name__=='__main__':main()
