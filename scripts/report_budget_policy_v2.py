"""Evaluate locked caps against new full trajectories; never fit caps here."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.finalize_budget_policy_v2 import BASE,load_new
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend,prior_spend
from scripts.budget_v2.guard import quote
from scripts.grounded_runtime_v4.runtime import validate_bound_decision
from src.registry import get_registry
from src.schemas import ExperimentResult
from src.storage import write_json_atomic

def main():
    plan=read(BASE/'plan.json');recovery=BASE/'recovery_01'
    ledger=read_rows(BASE/'ledger.jsonl')+read_rows(recovery/'ledger.jsonl')
    rc=read(recovery/'contract.json');assert rc['plan_sha256']==sha(BASE/'plan.json')
    assert rc['source_sha256']==sha(ROOT/'scripts/resume_budget_confirmation.py')
    for name,digest in rc['parent_files'].items():assert sha(ROOT/rc['parent']/name)==digest
    for name,digest in {**plan['sources'],**plan['data_sources']}.items():assert sha(ROOT/name)==digest
    cases=[]
    for did,seed in plan['cases']:
        b=load_new(did,seed);cid=b.case['request']['request_id']
        folder=(recovery if (recovery/'live'/cid).exists() else BASE)/'live'/cid
        if cid=='new_1471_991_maximize':
            assert (folder/'results.jsonl').read_bytes().startswith((ROOT/rc['parent']/'results.jsonl').read_bytes())
        if not (folder/'summary.json').exists():raise ValueError('Unfinished: '+cid)
        summary=read(folder/'summary.json');results=read_rows(folder/'results.jsonl')
        assert read(folder/'committed.json')['sha256']==sha(folder/'results.jsonl')
        by_id={r['experiment_id']:r for r in results};decisions=read_rows(folder/'decisions.jsonl')
        for d in decisions:
            if d.get('source')=='llm' and d.get('status')=='executed':
                validate_bound_decision(d,ExperimentResult.from_dict(by_id[d['experiment_id']]).config,get_registry())
        by_response={d['response_id']:d for d in decisions if d.get('response_id')}
        calls=[r for r in ledger if r['session']==cid];group=b.case['group'];cap=plan['groups'][group]['cap_usd']
        base=b.baseline.mean_cv_macro_f1;best=base;prefix_best=base;cost=0.;accessible=True;curve=[]
        max_required=0.;first_milestone=None
        full_best=max(r['mean_cv_macro_f1'] for r in results if r['status']=='success')
        gain=full_best-base;threshold=base+.95*gain
        for i,c in enumerate(calls,1):
            if c['status']=='unknown':
                required=cost+c['reserved_usd'];max_required=max(max_required,required)
                if required>cap+1e-12:accessible=False
                cost+=c['reserved_usd']
                curve.append({'call':i,'status':'unknown','retained_reservation_usd':c['reserved_usd'],
                              'cumulative_upper_usd':cost,'best_cv':best,'accessible_under_locked_cap':accessible})
                continue
            assert c['status']=='response'
            d=by_response[c['response_id']];q=quote(d['messages'],d['response_schema'],plan['config'],plan['input_profile'])
            assert abs(q['reserved_usd']-c['reserved_usd'])<1e-12
            assert not c.get('budget_anomaly')
            required=cost+q['reserved_usd'];max_required=max(max_required,required)
            if required>cap+1e-12:accessible=False
            r=by_id.get(d.get('experiment_id'))
            if r and r['status']=='success':best=max(best,r['mean_cv_macro_f1'])
            if accessible:prefix_best=best
            cost+=c['upper_cost_usd']
            point={'call':i,'best_cv':best,'cumulative_upper_usd':cost,'required_cap_usd':max_required,'accessible_under_locked_cap':accessible}
            curve.append(point)
            if first_milestone is None and best>=threshold-1e-12:first_milestone=point
        completed=summary['status']=='completed' and len(results)==24
        preserved=completed and prefix_best>=threshold-1e-12
        cases.append({'case_id':cid,'group':group,'status':summary['status'],'ml_results':len(results),
                      'successful_ml_results':sum(r['status']=='success' for r in results),'cap_usd':cap,
                      'baseline_cv':base,'full_best_cv':full_best,'best_under_cap':prefix_best,
                      'threshold_95_gain':threshold,'gain_retained_fraction':(prefix_best-base)/gain if gain>0 else None,
                      'no_observed_gain':gain<=0,'passes_locked_quality_rule':preserved,
                      'first_milestone':first_milestone,'curve':curve,'usage_usd':float(spend(calls,False)),
                      'upper_usd':float(spend(calls)),'unknown_requests':sum(c['status']=='unknown' for c in calls),
                      'test_evaluated':False})
    groups={}
    for g in sorted({c['group'] for c in cases}):
        cs=[c for c in cases if c['group']==g];hits=sum(c['passes_locked_quality_rule'] for c in cs)
        groups[g]={'cap_usd':plan['groups'][g]['cap_usd'],'hits':hits,'n':len(cs),
                   'accepted_in_small_confirmation':hits/len(cs)>=.8,
                   'no_gain_cases':sum(c['no_observed_gain'] for c in cs)}
    report={'plan_sha256':sha(BASE/'plan.json'),'cases':cases,'groups':groups,
            'confirmation_known_usd':float(spend(ledger,False)),'confirmation_upper_usd':float(spend(ledger)),
            'unknown_reservations_usd':float(spend([r for r in ledger if r['status']=='unknown'])),
            'study_upper_usd':float(prior_spend(ROOT,plan['config'])+spend(ledger)),
            'evaluation':'locked-cap retrospective prefixes of new 24-slot live trajectories; no claim of new live capped benchmark',
            'generalization_limit':'4 cases on 3 datasets; EEG two seeds are correlated, not two independent datasets',
            'accepted_all_maximize':all(g['accepted_in_small_confirmation'] for g in groups.values())}
    write_json_atomic(BASE/'confirmation.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))

if __name__=='__main__':main()
