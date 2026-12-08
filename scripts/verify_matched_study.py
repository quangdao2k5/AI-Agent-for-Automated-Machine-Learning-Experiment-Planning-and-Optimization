"""Recompute evidence bindings, selection and aggregates; no new API or model fitting."""
import sys,json,math,statistics
from pathlib import Path
from dataclasses import replace
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.matched_v1.data import BASE,bundle
from scripts.grounded_suite import read,sha,validate_result_context
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from scripts.quality_v1.selection import shortlist,confirmation_winner
from scripts.planning_v5.runtime import effective_signature
from scripts.evaluate_matched_study import aggregate,locked_inputs
from src.schemas import ExperimentResult
from src.registry import get_registry
from src.storage import write_json_atomic
from src.validator import normalize_config
from src.proposers.random_search import RandomSearchProposer
from src.proposers.optuna_search import OptunaSearchProposer
from src.proposers.rule_based import RuleBasedProposer


def replay_cpu(state,b):
    reg=get_registry();method=state['session']['method']
    classes={'random_search':RandomSearchProposer,'optuna_tpe':OptunaSearchProposer,'rule_based':RuleBasedProposer}
    records=[ExperimentResult.from_dict(r) for r in state['results']];initial=records[0]
    prop=classes[method](initial.config.dataset,initial.config.seed)
    key=lambda cfg:effective_signature(cfg,b['X'].shape[1],not bool(b['X'].isna().any().any()),reg)
    cfg=prop.propose([],24);assert key(cfg)==key(initial.config)
    prop.observe(replace(initial,config=cfg,experiment_id=cfg.experiment_id));history=[initial];cache={key(cfg):initial}
    for event in state['events']:
        cfg=normalize_config(prop.propose(history,24-len(history)),reg)
        signature=key(cfg);assert signature==event['signature'] and event['turn']==len(history)+1
        if event['status']=='executed':
            result=records[len(history)]
            assert key(result.config)==signature and result.config.to_dict()==event['config']
            prop.observe(replace(result,config=cfg,experiment_id=cfg.experiment_id));history.append(result);cache[signature]=result
        elif event['status']=='cached':
            assert cache[signature].experiment_id==event['cached_from']
            prop.observe(replace(cache[signature],config=cfg,experiment_id=cfg.experiment_id))
        elif event['status']=='rejected':prop.reject(cfg,event['reason'])
        else:raise ValueError('Unresolved CPU event')
    assert len(history)==len(records)


def main():
    matrix,locked=locked_inputs();result=read(BASE/'test_comparison.json')
    assert result['complete'] and len(result['rows'])==72
    evaluation=read(BASE/'evaluation_contract.json')
    assert evaluation['source_sha256']==sha(ROOT/'scripts/evaluate_matched_study.py')
    assert evaluation['selection_sha256']==sha(BASE/'test_selections.json')
    reg=get_registry();logical_confirmation=0;statuses=Counter();rejections=Counter();total_ml=0
    for case in matrix['cases']:
        b=bundle(case['data_id'],case['seed'])
        for session in [s for s in matrix['sessions'] if s['case_id']==case['case_id']]:
            path=BASE/'sessions'/session['id']/'state.json';state=read(path)
            statuses[session['method']+' / '+state['status']]+=1
            if session['cap_usd']==0:replay_cpu(state,b)
            else:
                for e in state['events']:
                    if e['status']=='rejected':rejections[e['error']]+=1
            history=[ExperimentResult.from_dict(r) for r in state['results']]
            for raw in state['results']:
                validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':b['folds']});total_ml+=1
            selected=next(s for s in locked['selections'] if s['session']==session)
            candidates=shortlist(history);scores={}
            assert [r.config.to_dict() for r in candidates]==[c['config'] for c in selected['confirmation_candidates']]
            for candidate,detail in zip(candidates,selected['confirmation_candidates']):
                measured=[]
                for seed,folds in case['confirmation_folds'].items():
                    path=BASE/'confirmation'/case['case_id']/f"{detail['cache_key']}_{seed}.json"
                    raw=read(path);r=ExperimentResult.from_dict(raw)
                    assert r.config.dataset==candidate.config.dataset and r.config.seed==candidate.config.seed
                    assert effective_signature(r.config,b['X'].shape[1],not bool(b['X'].isna().any().any()),reg)==effective_signature(candidate.config,b['X'].shape[1],not bool(b['X'].isna().any().any()),reg)
                    validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
                    measured.append(r.mean_cv_macro_f1 if r.status=='success' else None);logical_confirmation+=1
                assert measured==detail['scores'];scores[candidate.experiment_id]=measured
            winner=confirmation_winner(candidates,scores) or candidates[0]
            assert winner.config.to_dict()==selected['selected_config']
    for row in result['rows']:
        final=read(ROOT/row['evaluation'])
        assert final['selection_sha256']==sha(BASE/'test_selections.json')
        assert final['config']=={k:v for k,v in row['config'].items() if k!='experiment_id'}
        assert final.get('test_macro_f1')==row['test_macro_f1'] and final['status']==row['status']
        if final['status']=='success':
            assert sha((ROOT/row['evaluation']).parent/'model.joblib')==final['model_sha256']
            cm=final['test_confusion_matrix'];tn,fp=cm[0];fn,tp=cm[1]
            f1=statistics.mean([2*tn/(2*tn+fp+fn) if 2*tn+fp+fn else 0,2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0])
            assert math.isclose(f1,row['test_macro_f1'],abs_tol=1e-12)
    for key,value in aggregate(result['rows']).items():assert value==result[key]
    ledgers=[BASE/'ledger.jsonl',*sorted((BASE/'shards').glob('*/ledger.jsonl'))]
    rows=[r for p in ledgers for r in read_rows(p)]
    assert all(r['status']=='response' and not r.get('budget_anomaly') for r in rows)
    assert len({r['response_id'] for r in rows})==len(rows)
    for s in matrix['sessions']:
        assert float(spend([r for r in rows if r['session']==s['id']]))<=s['cap_usd']+1e-12
    cost={'scope':'full_matrix','usage_usd':float(spend(rows,False)),'budget_usd':float(spend(rows)),
          'authorized_matrix_cap_usd':matrix['total_session_caps_usd'],'requests':len(rows),
          'ledgers':{str(p.relative_to(BASE)):sha(p) for p in ledgers},'prior_study_excluded':True}
    oldcost=BASE/'cost.json';archive=BASE/'stage1_cost.json'
    if not archive.exists():write_json_atomic(archive,read(oldcost))
    write_json_atomic(oldcost,cost)
    report={'passed':True,'search_sessions':63,'logical_search_ml_results':total_ml,'initial_refits_reused':9,
            'cpu_journals_replayed':27,'llm_sessions_audited':36,
            'logical_confirmation_runs':logical_confirmation,'unique_confirmation_runs':len(list((BASE/'confirmation').glob('*/*.json'))),
            'test_rows_verified':len(result['rows']),'unique_test_refits':len(list((BASE/'test_evaluations').glob('*/result.json'))),
            'test_failures':sum(r['status']!='success' for r in result['rows']),
            'termination_counts':dict(statuses),'llm_rejection_reasons':dict(rejections),'cost':cost,
            'test_comparison_sha256':sha(BASE/'test_comparison.json'),'api_calls_in_verification':0}
    write_json_atomic(BASE/'verification.json',report);print(json.dumps(report,indent=2))


if __name__=='__main__':main()
