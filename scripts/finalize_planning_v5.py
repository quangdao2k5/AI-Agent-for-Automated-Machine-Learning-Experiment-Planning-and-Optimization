"""Audit all five frozen searches, then compare CV and test with historical v2."""
import json,sys,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_planning_v5 import BASE,CASES
from scripts.planning_v5.runtime import make_agent,effective_signature,old
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend,prior_spend
from src.schemas import ExperimentResult
from src.storage import get_best_so_far,write_json_atomic
from src.registry import get_registry
from scripts import main_benchmark as b
from types import SimpleNamespace


def main():
    contract=read(BASE/'contract.json');config=contract['config'];ledger=read_rows(BASE/'ledger.jsonl');reg=get_registry()
    for name,digest in contract['sources'].items():assert sha(ROOT/name)==digest and sha(BASE/'source_archive'/name)==digest
    # Transport dependencies were already frozen in the earlier selection study.
    deps=read(ROOT/'artifacts/week7/model_selection_v2/extension_contract.json')['source_hashes']
    for n,d in deps.items():
        if n.startswith('scripts/selection_v2/'):
            assert sha(ROOT/n)==d
    prior=read(ROOT/'artifacts/main_benchmark_v2/summary.json');rows=[];all_ids=set()
    for cid in CASES:
        folder=BASE/'sessions'/cid;summary=read(folder/'summary.json')
        assert summary['status'] in ('completed','budget_exhausted','invalid_output_stop')
        bundle=old.load_case(cid);history=[ExperimentResult.from_dict(r) for r in read_rows(folder/'results.jsonl')]
        assert sha(folder/'results.jsonl')==read(folder/'committed.json')['sha256']
        assert history[0].to_dict()==bundle.baseline.to_dict()
        entries=read_rows(folder/'decisions.jsonl');calls=[c for c in ledger if c['session']==cid]
        assert all(c['status']=='response' and not c.get('budget_anomaly') for c in calls)
        assert float(spend(calls))<=contract['caps'][cid]+1e-12
        responses={c['response_id']:c for c in calls}
        for i,e in enumerate(entries):
            if e.get('source')!='llm':continue
            if not e.get('response_id'):
                assert e['status']=='api_failed' and summary['status']=='budget_exhausted';continue
            assert e['response_id'] in responses and e['response_id'] not in all_ids;all_ids.add(e['response_id'])
            hist=[r for r in history if r.experiment_id in e['history_ids']]
            # Reconstruct schema and planning facts exactly, including retry context.
            agent=make_agent(bundle,SimpleNamespace(settings=lambda:{}));agent._entries=entries[:i]
            previous=entries[i-1] if i else {}
            agent._pending_rejection=previous.get('rejection_reason',previous.get('error')) if previous.get('status') in ('rejected','invalid_output') else None
            messages=agent._build_messages(hist,e['budget_remaining'])
            assert messages==e['messages']
            assert old.decision.constrain_evidence_schema(agent._response_schema,agent._memory)==e['response_schema']
            if e['status']=='executed':
                result=next(r for r in history if r.experiment_id==e['experiment_id'])
                old.validate_bound_decision(e,result.config,reg)
                assert effective_signature(result.config,agent.n_features,agent.no_missing,reg) not in {effective_signature(r.config,agent.n_features,agent.no_missing,reg) for r in hist}
                untried=set(reg.get_model_ids())-{r.config.model_id for r in hist}
                if untried:assert result.config.model_id in untried
        assert set(responses)=={e['response_id'] for e in entries if e.get('response_id')}
        best=get_best_so_far(history);oldrow=next(r for r in prior['runs'] if r['case_id']==cid and r['method']=='llm_agent')
        rows.append({'case_id':cid,'status':summary['status'],'ml_results':len(history),'families':len({r.config.model_id for r in history}),
            'selected_config':best.config.to_dict(),'cv':best.mean_cv_macro_f1,'old_cv':oldrow['best_cv'],'old_test':oldrow['test_macro_f1'],
            'old_ml_results':oldrow['ml_results'],'old_folder':oldrow['folder'],'upper_usd':float(spend(calls)),'usage_usd':float(spend(calls,False))})
    assert len(all_ids)==len(ledger)
    # All selections fixed together before accessing new test outcomes.
    locked={'rows':rows,'contract_sha256':sha(BASE/'contract.json'),'sources':{str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))}}
    path=BASE/'test_selections.json'
    if path.exists():assert read(path)==locked
    else:write_json_atomic(path,locked)
    b.BASE=BASE
    for r in rows:
        final=b.final_test(BASE/'sessions'/r['case_id']);assert final['status']=='success'
        r['test']=final['test_macro_f1'];r['cv_delta']=r['cv']-r['old_cv'];r['test_delta']=r['test']-r['old_test']
    result={'complete':True,'scope':'Exploratory historical comparison, not independent validation or proof of causality','runs':rows,
      'mean_cv_delta':statistics.mean(r['cv_delta'] for r in rows),'mean_test_delta':statistics.mean(r['test_delta'] for r in rows),
      'test_win_tie_loss':[sum(r['test_delta']>1e-12 for r in rows),sum(abs(r['test_delta'])<=1e-12 for r in rows),sum(r['test_delta']< -1e-12 for r in rows)],
      'responses':len(ledger),'usage_usd':float(spend(ledger,False)),'budget_usd':float(spend(ledger)),
      'study_usd':float(prior_spend(ROOT,config)+spend(ledger)),'all_schema_planning_memory_bindings_verified':True}
    assert result['study_usd']<=5;write_json_atomic(BASE/'comparison.json',result)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
