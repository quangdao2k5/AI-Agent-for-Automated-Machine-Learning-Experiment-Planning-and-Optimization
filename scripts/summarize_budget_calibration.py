"""Verify saved calibration results and produce per-request/model tables; no API calls."""
import json,csv,hashlib,statistics,math
from collections import Counter
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.llm.memory import validate_evidence
from src.llm.integrity import decode_config
from src.registry import get_registry
from src.validator import normalize_config,validate_config
from scripts.run_budget_calibration import achieved,read_rows
from scripts.continue_budget_calibration import bounded_costs


def summarize(out):
    contract=json.loads((out/'contract.json').read_text());config=contract['config']
    for name,digest in contract['sources'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    ledger=read_rows(out/'ledger.jsonl');registry=get_registry();rows=[];checks=0;initials={};grouped={};manifests={};errors=Counter()
    response_ids=set()
    for call in ledger:
        price=next(s for s in config['models'] if s['id']==call['model'])
        reserve=(price['context']*price['input']+config['max_output_tokens']*price['output'])/1e6
        assert math.isclose(call['reserved_usd'],reserve,abs_tol=1e-12)
        if call['status']=='response':
            assert 0<=call['cached_tokens']<=call['prompt_tokens']
            assert 0<=(call.get('reasoning_tokens') or 0)<=call['completion_tokens']
            upper=(call['prompt_tokens']*price['input']+call['completion_tokens']*price['output'])/1e6
            actual=((call['prompt_tokens']-call['cached_tokens'])*price['input']+call['cached_tokens']*price['cached']+call['completion_tokens']*price['output'])/1e6
            assert math.isclose(call['cost_usd'],actual,abs_tol=1e-12)
            assert math.isclose(call['upper_cost_usd'],upper,abs_tol=1e-12)
            assert upper<=reserve+1e-12
            assert call['response_id'] not in response_ids
            response_ids.add(call['response_id'])
        else: assert call['status']=='unknown'
    for file in sorted((out/'sessions').rglob('summary.json')):
        row=json.loads(file.read_text());folder=file.parent
        case=next(c for c in config['cases'] if c['id']==row['case'])
        results=read_rows(folder/'results.jsonl');entries=read_rows(folder/'decisions.jsonl')
        errors.update(e.get('error','unspecified').split(':')[0] for e in entries if e.get('status')=='invalid_output')
        calls=[c for c in ledger if c['session']==row['session']]
        manifest=json.loads((folder/'data_manifest.json').read_text())
        data_key=(row['case'],row['seed'])
        if data_key in manifests: assert manifest==manifests[data_key],data_key
        manifests[data_key]=manifest
        assert math.isclose(row['cost_usd'],bounded_costs(calls),abs_tol=1e-12)
        successes=[r for r in results if r['status']=='success']
        assert row['slots']==len(results)
        assert row['successful_ml']==len(successes)
        assert row['api_calls']==len(calls)
        if row['status']=='completed': assert len(results)==case['slots']
        if successes:
            assert row['best_cv']==max(r['mean_cv_macro_f1'] for r in successes)
            key=(row['case'],row['seed']); initial=results[0]['mean_cv_macro_f1']
            if key in initials: assert math.isclose(initial,initials[key],abs_tol=1e-12)
            initials[key]=initial
        previous_cost=0.
        for p in row['checkpoints']:
            prefix=[r for r in results[:p['slot']] if r['status']=='success']
            best=max((r['mean_cv_macro_f1'] for r in prefix),default=None)
            assert p['best_cv']==best
            assert p['met_goal']==achieved(case,best,row['initial_cv'],len(prefix))
            assert previous_cost<=p['cost_usd']<=row['cost_usd']+1e-12
            previous_cost=p['cost_usd']
        if row['checkpoints']: assert row['met_goal']==row['checkpoints'][-1]['met_goal']
        for r in results:
            if r['config'] is None: continue
            conf=decode_config(r['config'],registry)
            assert validate_config(conf,registry).is_valid
            bound=[e for e in entries if e.get('status')=='executed' and e.get('experiment_id')==r['experiment_id']]
            assert len(bound)==1,(row['session'],r['experiment_id'])
            e=bound[0]; assert e['outcome']['mean_cv_macro_f1']==r['mean_cv_macro_f1']
            if e.get('source')=='llm':
                memory=json.loads(e['messages'][1]['content'].split('\n',1)[1])['memory']
                v=validate_evidence(e['decision'],memory); checks+=v['claims_checked']
                proposed=decode_config(e['proposed_config'],registry)
                assert normalize_config(proposed,registry).signature()==normalize_config(conf,registry).signature()
                assert any(c.get('response_id')==e.get('response_id') for c in calls)
        row['first_goal_cost_usd']=next((p['cost_usd'] for p in row['checkpoints'] if p['met_goal'] is True),None)
        row['last_improvement_cost_usd']=next((p['cost_usd'] for p in row['checkpoints'] if p['best_cv']==row['best_cv']),None)
        rows.append(row);grouped.setdefault((row['case'],row['model']),[]).append(row)
    agg=[]
    for (case,model),group in grouped.items():
        complete=[r for r in group if r['status']=='completed']
        met=[r for r in complete if r['met_goal'] is True]
        spec=next(s for s in config['models'] if s['id']==model)
        reserve=(spec['context']*spec['input']+config['max_output_tokens']*spec['output'])/1e6
        worst=max((r['conservative_spend_usd'] for r in complete),default=0)
        agg.append({'case':case,'model':model,'sessions':len(group),'completed':len(complete),
            'goal_met':len(met) if group[0]['met_goal'] is not None else None,
            'mean_cost_usd':statistics.mean(r['cost_usd'] for r in group),
            'max_known_cost_usd':max(r['cost_usd'] for r in group),
            'mean_completed_cost_usd':statistics.mean(r['cost_usd'] for r in complete) if complete else None,
            'mean_completed_best_cv':statistics.mean(r['best_cv'] for r in complete) if complete else None,
            'mean_completed_gain':statistics.mean(r['gain'] for r in complete) if complete else None,
            'initial_goal_met':sum(achieved(next(c for c in config['cases'] if c['id']==case),r['initial_cv'],r['initial_cv'],1) is True for r in complete),
            'min_first_goal_cost_usd':min((r['first_goal_cost_usd'] for r in met),default=None),
            'max_first_goal_cost_usd':max((r['first_goal_cost_usd'] for r in met),default=None),
            'mean_gain':statistics.mean(r['gain'] for r in group if r['gain'] is not None),
            'mean_best_cv':statistics.mean(r['best_cv'] for r in group if r['best_cv'] is not None),
            'invalid_outputs':sum(r['invalid_outputs'] for r in group),'duplicates':sum(r['duplicates'] for r in group),
            'unknown_calls':sum(r.get('usage_incomplete',False) for r in group),
            'observed_completed_upper_usd':worst,
            'guard_compatible_cap_usd':math.ceil((worst+reserve)*100)/100 if complete else None,
            'cap_is_provisional_observed_envelope_not_success_guarantee':True})
    audit={'sessions':len(rows),'expected':len(config['cases'])*len(config['seeds'])*len(config['models']),
        'completed':sum(r['status']=='completed' for r in rows),'successful_ml':sum(r['successful_ml'] for r in rows),
        'validated_claims':checks,'api_attempts':len(ledger),'known_cost_usd':bounded_costs(ledger),
        'unknown_attempts':sum(r['status']!='response' for r in ledger),
        'conservative_current_usd':bounded_costs(ledger,conservative=True),
        'prior_reserve_usd':config['prior_attempt_reserve_usd'],
        'prior_calibration_conservative_usd':contract.get('prior_conservative_usd',0.),
        'combined_conservative_usd':bounded_costs(ledger,conservative=True)+config['prior_attempt_reserve_usd']+contract.get('prior_conservative_usd',0.),
        'main_benchmark_data_used':False,'test_evaluated':False,'rubric_scored':False}
    assert audit['conservative_current_usd']<=config['total_cap_usd']+1e-12
    assert audit['combined_conservative_usd']<=1.+1e-12
    for name,data in [('analysis.json',{'audit':audit,'invalid_output_categories':dict(errors),'aggregates':agg,'sessions':rows}),('verification.json',audit)]:
        (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    with (out/'comparison.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(agg[0]));w.writeheader();w.writerows(agg)
    print(json.dumps(audit,indent=2))
    return audit,agg

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/week7/budget_calibration_v2_20261025')
    summarize(parser.parse_args().output)
