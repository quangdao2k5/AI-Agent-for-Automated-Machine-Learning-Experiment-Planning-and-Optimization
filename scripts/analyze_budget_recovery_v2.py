"""Finalize recovery evidence without overwriting frozen v1 or initial replay."""
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import replay_budget_v2 as replay
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend, prior_spend
from scripts.finalize_grounded_budget_v2 import analyze_folder
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/week7/budget_recovery_v2'

def main():
    contract=read(BASE/'contract.json')
    for name,digest in contract['sources'].items():
        assert sha(ROOT/name)==digest
        assert sha(BASE/'source_archive'/name)==digest
    old=read(ROOT/'artifacts/week7/grounded_budget_final_v3/conclusions.json')
    original_ledger=read_rows(BASE/'ledger.jsonl')
    continuation=BASE/'continuation_02'
    ledger=original_ledger+read_rows(BASE/'continuation_01/ledger.jsonl')+read_rows(continuation/'ledger.jsonl');replacements={}
    extra=read(continuation/'contract.json')
    assert sha(ROOT/'scripts/continue_budget_qsar_isolated.py')==extra['source_sha256']
    assert sha(ROOT/'scripts/budget_v2/transport_isolated.py')==extra['transport_sha256']
    for name,digest in extra['parent_files'].items():
        assert sha(ROOT/extra['parent']/name)==digest
    assert sum(r['status']=='unknown' for r in ledger)==2
    assert all(not r.get('budget_anomaly') for r in ledger)
    for cid in contract['case_ids']:
        folder=(continuation if cid=='case_1494_42_maximize' else BASE)/'live'/cid
        row=analyze_folder(folder,ledger)
        assert row['status']=='completed' and row['new_ml_runs']==23
        calls=[r for r in ledger if r['session']==cid]
        row['response_curve_indices']=[i for i,r in enumerate(calls,1) if r['status']=='response']
        replacements[cid]=row
        # Every response is paid exactly once and all decision-bound results match.
        decisions=read_rows(folder/'decisions.jsonl')
        results={r['experiment_id']:r for r in read_rows(folder/'results.jsonl')}
        runtime=__import__('scripts.grounded_runtime_v4.runtime',fromlist=['validate_bound_decision'])
        from src.registry import get_registry
        from src.schemas import ExperimentResult
        for d in decisions:
            if d.get('source')=='llm' and d.get('status')=='executed':
                runtime.validate_bound_decision(d,ExperimentResult.from_dict(results[d['experiment_id']]).config,get_registry())
        write_json_atomic(folder/'analysis.json',row)
    merged={role:[replacements.get(c['case_id'],c) for c in old[role]] for role in ('calibration','validation')}
    write_json_atomic(BASE/'recovered_conclusions.json',merged)
    replay.SOURCE=BASE/'recovered_conclusions.json';replay.BASE=BASE/'replay'
    replay.main()
    analysis=read(replay.BASE/'replay.json')
    # Original profile remains frozen for live runs; refit replay must not require new allowance.
    assert analysis['profile']['overhead_tokens']==contract['profile']['overhead_tokens']
    groups=[]
    for g in analysis['groups']:
        assert g['candidate_cap_usd'] is not None
        cases=[]
        for c in analysis['cases']:
            if c['role']!='validation' or c['group']!=g['group']:continue
            raw=next(r for r in merged['validation'] if r['case_id']==c['case_id'])
            flat=raw['objective']=='maximize' and raw['status']=='completed' and raw['gain_cv']<=0
            b=g['candidate_cap_usd'];first=c['first_quality']
            cases.append({'case_id':c['case_id'],'no_observed_gain':flat,
                          'trajectory_status':raw['status'],
                          'quality_milestone_evaluable':c['quality_threshold'] is not None,
                          'quality_milestone_reachable':None if c['quality_threshold'] is None else bool(first and first['admission_cap_usd']<=b+1e-12),
                          'required_cap_usd':first['admission_cap_usd'] if first else None,
                          'original_full_trajectory_best_cv':raw['best_cv']})
        groups.append({**g,'retrospective_validation':cases})
    result={'method':'calibration-only caps; fresh rerun replaces interrupted trajectory by predetermined ID, old costs retained',
            'status':'six empirical caps; retrospective quality checks, not new full live benchmark',
            'groups':groups,'recovery_known_usd':float(spend(ledger,False)),
            'recovery_upper_usd':float(spend(ledger)),
            'retained_unknown_reservation_usd':float(spend([r for r in ledger if r['status']=='unknown'])),
            'study_upper_usd':float(prior_spend(ROOT,contract['config'])+spend(ledger)),
            'no_observed_gain_policy':'Keep baseline result; do not label infrastructure failure or rerun to force improvement',
            'replacements':{cid:{'new_folder':r['folder'],'reason':'old APITimeoutError; completed fresh recovery'} for cid,r in replacements.items()}}
    write_json_atomic(BASE/'results.json',result)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
