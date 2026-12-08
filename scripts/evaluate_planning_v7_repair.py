"""Verify repair prefixes and report combined results without hiding failed parents."""
import sys,json,statistics,hashlib
from pathlib import Path
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_planning_v7 import freeze
from scripts.planning_v7.repeated import BASE as PARENT,aggregate
from scripts.repair_planning_v7 import BASE
from scripts.planning_v7_repair.decision import build_request,validate_response
from scripts.planning_v6.decision import key
from scripts.matched_v1.data import bundle
from scripts.grounded_suite import read,sha,validate_result_context
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from scripts.selection_v2.guard import quote
from src.schemas import ExperimentResult
from src.storage import write_json_atomic,get_best_so_far
from src.runner import run_experiment
from src.data_manager import validate_cv_folds


def main():
    c=freeze();parent=read(PARENT/'comparison.json');assert parent['complete'];rows=parent['rows'];extra=[];repaired=[]
    for cp in sorted((BASE/'sessions').rglob('contract.json')):
        rc=read(cp);folder=cp.parent;s=rc['session'];original=read(PARENT/'sessions'/s['id']/'state.json');state=read(folder/'state.json');selected=read(folder/'selection.json')
        assert sha(PARENT/'sessions'/s['id']/'state.json')==rc['parent_state_sha256']
        assert sha(PARENT/'sessions'/s['id']/'ledger.jsonl')==rc['parent_ledger_sha256']
        for name,digest in rc['sources'].items():assert sha(ROOT/name)==digest
        n=rc['parent_result_count'];offset=rc['parent_event_count']
        assert state['results'][:n]==original['results'] and state['events'][:offset]==original['events']
        assert len(state['results'])<=24 and state['status'] in ('completed','budget_exhausted','invalid_output_stop')
        assert selected['state_sha256']==sha(folder/'state.json') and selected['repair_contract_sha256']==sha(cp)
        history=[ExperimentResult.from_dict(r) for r in state['results']];best=get_best_so_far(history)
        assert selected['selected_config']==best.config.to_dict()
        case=next(x for x in c['cases'] if x['case_id']==s['case_id']);b=bundle(case['data_id'],case['seed'])
        ledger=read_rows(folder/'ledger.jsonl');prior=read_rows(PARENT/'sessions'/s['id']/'ledger.jsonl')
        assert all(r['status']=='response' and not r.get('budget_anomaly') and r['session']==s['id'] and r['model']==c['model']['id'] for r in ledger)
        assert float(spend(prior+ledger))<=s['cap_usd']+1e-12
        paid={r['response_id']:r for r in ledger};plans=[{'experiment_id':e['experiment_id'],**{k:e['decision'][k] for k in ('hypothesis','expected_outcome','reflection','next_plan')}} for e in original['events'] if e['status']=='executed']
        checked=0
        for e in state['events'][offset:]:
            prefix=history[:e['turn']-1];errors=[x['error'] for x in state['events'][offset:] if x['turn']==e['turn'] and x['attempt']<e['attempt'] and 'error' in x]
            msgs,schema,ctx=build_request(prefix,b['metadata'],feedback=s['method']=='with_feedback',previous_plans=plans,validation_errors=errors)
            assert msgs==e['messages'] and schema==e['schema'] and ctx==e['supplied']
            if e['status']=='executed':
                cfg,d,a=validate_response(e['raw_response'],schema,ctx,prefix,dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=e['experiment_id'])
                r=next(r for r in history if r.experiment_id==e['experiment_id']);assert cfg==r.config and d==e['decision'] and a==e['audit']
                assert paid[e['response_id']]['request_quote']==quote(msgs,schema,rc['config'],c['profile'])
                digest=hashlib.sha256(key(cfg,b['metadata']).encode()).hexdigest();parts=[]
                for tag,f in {'search42':case['split']['cv_folds'],**case['confirmation_folds']}.items():
                    raw=read(PARENT/'cache'/case['case_id']/f'{digest}_{tag}.json');validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':f});parts.append(ExperimentResult.from_dict(raw))
                merged=aggregate(cfg,parts,0)
                for field in ('mean_cv_macro_f1','std_cv_macro_f1','cv_scores','train_scores','confusion_matrices'):assert getattr(merged,field)==getattr(r,field)
                plans.append({'experiment_id':e['experiment_id'],**{k:d[k] for k in ('hypothesis','expected_outcome','reflection','next_plan')}});checked+=1
            else:assert e['status'] in ('budget_exhausted','rejected')
        assert checked==len(history)-n
        lock={'selection_sha256':sha(folder/'selection.json'),'state_sha256':sha(folder/'state.json'),'evaluator_sha256':sha(Path(__file__))}
        lp=folder/'audit_lock.json'
        if lp.exists():assert read(lp)==lock
        write_json_atomic(lp,lock)
        groups=b['X'].groupby(list(b['X'].columns),dropna=False,sort=False).ngroup().to_numpy();scores=[];evidence=[]
        for seed in c['audit_cv_seeds']:
            folds=list(StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=seed).split(b['X'],b['y'],groups));validate_cv_folds(folds,len(b['X']),b['y'].to_numpy(),groups)
            path=folder/f'audit_{seed}.json'
            if not path.exists():
                marker=path.with_suffix('.started')
                if marker.exists():raise ValueError('Interrupted repair audit; inspect')
                marker.write_text('CPU started');write_json_atomic(path,run_experiment(best.config,b['X'],b['y'],folds,list(b['X'].columns),[],timeout=120).to_dict())
            raw=read(path);validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds});scores.append(raw['mean_cv_macro_f1']);evidence.append({'path':str(path.relative_to(ROOT)),'sha256':sha(path)})
        row=next(r for r in rows if r['case_id']==s['case_id'] and r['method']==s['method'])
        row.update(audit_cv=sum(scores)/2,search_cv=best.mean_cv_macro_f1,measurements=evidence,config=best.config.to_dict(),repair_applied=True)
        repaired.append({'session':s['id'],'original_trials':n,'final_trials':len(history),'additional_responses':len(ledger),'additional_usage_usd':float(spend(ledger,False)),'combined_budget_usd':float(spend(prior+ledger)),'cap_usd':s['cap_usd'],'verification':'passed'})
        extra.extend(ledger)
    means={m:statistics.mean(r['audit_cv'] for r in rows if r['method']==m) for m in parent['means']}
    out={'scope':parent['scope'],'complete':True,'rows':rows,'means':means,'repairs':repaired,
         'usage_usd':parent['usage_usd']+float(spend(extra,False)),'budget_usd':parent['budget_usd']+float(spend(extra)),
         'cap_usd':c['total_llm_caps_usd'],'api_responses':parent['api_responses']+len(extra),
         'parent_comparison_sha256':sha(PARENT/'comparison.json'),'parent_results_preserved':True,'test_access':False}
    write_json_atomic(BASE/'comparison.json',out);print(json.dumps({k:v for k,v in out.items() if k!='rows'},indent=2))

if __name__=='__main__':main()
