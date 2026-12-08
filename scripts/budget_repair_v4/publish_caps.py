"""Publish all six measured caps with per-group independent test status.

This never turns a failed group into a pass, tunes a cap, or rewrites historical
benchmarks. The new policy is opt-in and only eligible if every group passes.
"""
from pathlib import Path
from scripts.budget_repair_v4 import final_validation as f,analysis
from scripts.budget_repair_v4 import final_recovered_results as combined,final_recovery as recovery
from scripts.grounded_suite import read,sha,require
from scripts.attainable_target_gate import verify_hashes
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.storage import write_json_atomic


def main():
    c=f.contract();revision=read(f.BASE/'revised_caps.json')
    old=read(f.OLD/'confirmation.json');cal=read(f.OLD/'frozen_caps.json');new=read(f.BASE/'confirmation.json')
    for result in (old,cal,new):verify_hashes(f.ROOT,result['source_sha256'])
    for p in (f.OLD/'audit_all.json',f.BASE/'audit_all.json'):
        audit=read(p);require(audit['status']=='verified','Audit incomplete');verify_hashes(f.ROOT,audit['source_sha256'])
    groups={}
    for g in analysis.GROUPS:
        revised=revision['groups'][g]['revised'];proof=new if revised else old
        require(proof['groups'][g]['cap_usd']==revision['groups'][g]['cap_usd'],'Tested cap differs')
        rr=[r for r in proof['rows'] if r['group']==g];cap=revision['groups'][g]['cap_usd']
        rate=analysis.weighted_rate(rr,cap);passed=bool(rr) and rate['rate']>=.8-1e-12
        groups[g]={'cap_usd':cap,'status':'pilot_pass' if passed else 'not_confirmed',
            'independent_of_cap_fit_rate':rate['rate'],'by_dataset':rate['by_dataset'],'requests':len(rr),
            'hits':sum(r['required_cap_usd'] is not None and r['required_cap_usd']<=cap+1e-12 for r in rr),
            'datasets':len({r['data_id'] for r in rr}),'flat_baseline_requests':sum(r.get('flat_baseline',False) for r in rr),
            'evidence_path':str((f.BASE/'confirmation.json' if revised else f.OLD/'confirmation.json').relative_to(f.ROOT)),
            'revision_after_first_confirmation':revised,
            'limitations':'Small pilot; independent of this cap fit, not necessarily unseen in all project history; no population coverage guarantee'}
    # Reconcile only each effective ledger, never the copied original prefixes.
    original=read(f.study.BASE/'contract.json');amendment=read(f.OLD/'amendment.json')
    paths=[f.cp.effective_folder(case,amendment)/'ledger.jsonl' for case in original['cases']]
    for case in c['cases']:paths.extend(combined.view(case)[4])
    allowed_holds={str(f.BASE/'sessions'/id/'ledger.jsonl') for id in recovery.IDS}
    ids=set();totals={'budget_usd':0.,'usage_usd':0.,'requests':0,'sessions':len(original['cases'])+len(c['cases']),
                     'unknown_requests':0,'unknown_hold_usd':0.,'known_responses':0}
    for p in paths:
        rows=read_rows(p)
        for i,row in enumerate(rows):
            if row['status']=='unknown':
                require(str(p) in allowed_holds and i==len(rows)-1,'Unreviewed unknown request')
                totals['unknown_requests']+=1;totals['unknown_hold_usd']+=row['reserved_usd'];continue
            require(row['status']=='response' and not row.get('budget_anomaly'),'Anomalous API usage')
            require(row['response_id'] not in ids,'Duplicate paid response');ids.add(row['response_id'])
            totals['known_responses']+=1
        totals['budget_usd']+=float(spend(rows));totals['usage_usd']+=float(spend(rows,False));totals['requests']+=len(rows)
    require(abs(totals['budget_usd']-new['all_stage_budget_usd'])<1e-9 and totals['budget_usd']<=f.TOTAL,'Budget mismatch')
    accepted=all(v['status']=='pilot_pass' for v in groups.values())
    artifacts=[f.OLD/'frozen_caps.json',f.OLD/'confirmation.json',f.OLD/'audit_all.json',f.BASE/'revised_caps.json',
               f.BASE/'contract.json',f.BASE/'confirmation.json',f.BASE/'audit_all.json',f.BASE/'reference_verification.json',
               recovery.BASE/'contract.json',Path(__file__),f.ROOT/'scripts/budget_repair_v4/final_recovered_results.py']
    out={'version':'grounded-cost-policy-v4','date':'2026-11-28',
        'status':'six_group_pilot_pass_not_population_guarantee' if accepted else 'six_caps_measured_some_groups_not_confirmed',
        'eligible_for_prospective_pilot':accepted,'active_by_default':False,
        'unit':'USD API per complete optimization request; excludes CPU; no-cache usage plus holds for unresolved requests',
        'groups':groups,'model':c['model'],'input_profile':c['input_profile'],'optimizer':c['optimizer'],
        'max_ml_slots':24,'normal_output_tokens':4000,'repair_output_tokens':2000,'max_requests':46,
        'partition_path':'configs/grounded_partition_v1.json','partition_sha256':sha(f.ROOT/'configs/grounded_partition_v1.json'),
        'target_execution':'External stopping at measured target; target/config witness/cap are not passed to LLM',
        'maximize_reference':'95% of improvement of a complete 24-slot trace; not global optimum',
        'historical_benchmarks_recomputed':False,'totals':totals,'authorized_total_usd':f.TOTAL,
        'source_sha256':{str(p.relative_to(f.ROOT)):sha(p) for p in artifacts}}
    write_json_atomic(f.ROOT/'configs/grounded_cost_policy_v4.json',out)
    write_json_atomic(f.BASE/'release.json',{'policy_path':'configs/grounded_cost_policy_v4.json','policy_sha256':sha(f.ROOT/'configs/grounded_cost_policy_v4.json'),
        'all_six_pass':accepted,'totals':totals,'all_paid_response_ids_unique':True,'new_policy_default_activated':False})
    print({g:(v['cap_usd'],v['status'],v['hits'],v['requests']) for g,v in groups.items()});print(totals)


if __name__=='__main__':main()
