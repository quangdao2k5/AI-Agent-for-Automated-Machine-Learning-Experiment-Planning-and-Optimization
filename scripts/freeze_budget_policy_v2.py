"""Persist the already locked policy only after the declared confirmation gate passes."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.grounded_suite import read,sha
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/week7/budget_policy_v2_confirmation'

def main():
    plan=read(BASE/'plan.json');result=read(BASE/'confirmation.json')
    assert result['plan_sha256']==sha(BASE/'plan.json')
    assert result['accepted_all_maximize'] and len(result['cases'])==4
    assert all(c['status']=='completed' and c['ml_results']==24 for c in result['cases'])
    assert result['study_upper_usd']<=5 and result['confirmation_upper_usd']<=.8
    path=ROOT/'configs/grounded_cost_policy_v2.json'
    policy={'version':'grounded-cost-policy-v2','status':'pilot_confirmed_for_next_runs_not_retroactive',
            'unit':'USD API per optimization session; excludes CPU; no-cache usage plus holds for unresolved calls',
            'model':plan['config']['model'],'max_ml_slots':24,'max_output_tokens':4000,
            'partition_path':'configs/grounded_partition_v1.json','partition_sha256':sha(ROOT/'configs/grounded_partition_v1.json'),
            'groups':{g:{'cap_usd':x['cap_usd'],'evidence_scope':('fresh 4-case confirmation for Maximize' if g.startswith('maximize') else 'retrospective target replay, preserves all 6 old successes')} for g,x in plan['groups'].items()},
            'guard':'scripts.budget_v2.transport_isolated.IsolatedConnectionClient; pass selected group cap as case_cap',
            'input_profile':plan['input_profile'],'confirmation_path':str((BASE/'confirmation.json').relative_to(ROOT)),
            'confirmation_sha256':sha(BASE/'confirmation.json'),'plan_sha256':sha(BASE/'plan.json'),
            'limitations':['small pilot, not population success guarantee','EEG seeds correlated; random CV is not time-forward prediction',
                           'model-selection and main benchmarks previously published used v1, not v2',
                           'Maximize B calibration includes 0.019998 USD retained for two unresolved historical requests']}
    if path.exists():assert read(path)==policy,'Do not overwrite a frozen policy'
    else:write_json_atomic(path,policy)
    print({g:x['cap_usd'] for g,x in policy['groups'].items()})

if __name__=='__main__':main()
