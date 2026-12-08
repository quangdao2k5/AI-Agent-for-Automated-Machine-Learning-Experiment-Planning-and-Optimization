"""Derive provisional whole-request caps from completed calibration and confirmation.

Does not change production configuration or make API calls.
"""
import json
import math
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODEL='gpt-5-nano-2025-08-07'

def read(path): return json.loads(path.read_text())
def ledger(path): return [json.loads(line) for line in path.read_text().splitlines()]
def required_cap(calls):
    prior=0.; required=0.
    for call in calls:
        required=max(required,prior+call['reserved_usd'])
        prior+=call['upper_cost_usd'] if call['status']=='response' else call['reserved_usd']
    return required

def main():
    base=ROOT/'artifacts/week7/budget_calibration_v2_20261025'
    confirmation=ROOT/'artifacts/week7/budget_confirmation_20'
    a=read(base/'analysis.json'); b=read(confirmation/'analysis.json')
    if a['audit']['sessions']!=48 or b['audit']['sessions']!=4:
        raise ValueError('Finish both matrices and run offline verification first')
    contract=read(confirmation/'contract.json')
    assert contract['prior_ledger_sha256']==hashlib.sha256((base/'ledger.jsonl').read_bytes()).hexdigest()
    assert math.isclose(a['audit']['conservative_current_usd'],b['audit']['prior_calibration_conservative_usd'],abs_tol=1e-12)
    profiles=[]
    for name,slots,analysis,folder,predicate in [
        ('discovery',4,a,base,lambda r:r['case']=='bootstrap'),
        ('search',10,a,base,lambda r:r['case']!='bootstrap'),
        ('extended_search',20,b,confirmation,lambda r:True)]:
        rows=[r for r in analysis['sessions'] if r['model']==MODEL and predicate(r)]
        complete=[r for r in rows if r['status']=='completed']
        if not complete: raise ValueError('No completed evidence for '+name)
        records=ledger(folder/'ledger.jsonl')
        needed=max(required_cap([c for c in records if c['session']==r['session']]) for r in complete)
        # First two are retrospective rounded bounds; last is the prospective tested cap.
        cap=.05 if slots==20 else math.ceil(needed*100)/100
        assert all(required_cap([c for c in records if c['session']==r['session']])<=cap+1e-12 for r in complete)
        profiles.append({'id':name,'max_ml_slots':slots,'session_cap_usd':cap,
            'basis':'prospectively tested cap' if slots==20 else 'retrospective admission replay, rounded up to one cent',
            'completed':len(complete),'attempted':len(rows),'case_ids':sorted({r['case'] for r in rows}),
            'min_observed_cost_usd':min(r['cost_usd'] for r in complete),
            'max_observed_cost_usd':max(r['cost_usd'] for r in complete),
            'observed_required_admission_usd':needed,
            'measured_target_successes':sum(r['met_goal'] is True for r in complete),
            'target_bearing_completed_sessions':sum(r['met_goal'] is not None for r in complete),
            'evidence':str((folder/'analysis.json').relative_to(ROOT)),
            'guarantees_target_success':False})
    result={'date':'2026-10-27','status':'provisional recommendation; production configuration unchanged',
        'unit':'USD API per complete optimization request, including repairs and retries',
        'model_for_these_caps':MODEL,'model_selection_scope':'cost-oriented candidate; not a reasoning-quality winner',
        'profiles':profiles,'automatic_difficulty_classifier_implemented':False,
        'limitations':['Two data/ML seeds, no fixed API seed','Most data synthetic and small',
                       '20-slot confirmation only mixed_search and high_dim_target',
                       'Unmet targets have no demonstrated sufficient budget',
                       'Caps include conservative full-context admission reservation, not just observed spend'],
        'known_api_cost_usd':a['audit']['known_cost_usd']+b['audit']['known_cost_usd'],
        'combined_conservative_usd':b['audit']['combined_conservative_usd']}
    assert result['combined_conservative_usd']<1.
    (confirmation/'budget_recommendations.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
