"""Verify final all-group operating allocation independently against raw artifacts."""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit_request_policy_v2 import audit
from scripts.run_request_policy_study_v2 import OUT
from scripts.recover_request_policy_validation import session_path
from scripts.run_budget_calibration import read_rows
from scripts.continue_budget_calibration import bounded_costs
from scripts.request_policy_core import meets_quality, classify
from scripts.apply_request_budget import assign_operating_budget
from src.storage import write_json_atomic


def verify():
    raw = audit(export=True)
    config = json.loads((OUT/'contract.json').read_text())['config']
    protocol = json.loads((OUT/'operating_protocol.json').read_text())
    assert protocol['registered_validation_sessions'] == 0
    assert hashlib.sha256((ROOT/'scripts/operating_request_caps.py').read_bytes()).hexdigest() == protocol['script_sha256']
    selected = json.loads((OUT/'selected_caps.json').read_text())
    allocation = json.loads((OUT/'operating_selected_caps.json').read_text())
    policy = json.loads((OUT/'operating_policy.json').read_text())
    assert allocation['training_evidence_sha256'] == hashlib.sha256((OUT/'selected_caps.json').read_bytes()).hexdigest()
    assert len(policy['groups']) == 6 and len(policy['outcomes']) == 18
    assert raw['sessions_by_partition'] == {'gate':3, 'train':36, 'validation':18}
    for group, row in policy['groups'].items():
        training = [r for r in selected['evidence'] if r['group'] == group]
        assert len(training) == 18 and all(r['usable'] for r in training)
        cap = selected['groups'][group]
        if cap is None:
            ranked = []
            for candidate in config['candidate_caps_usd']:
                options = [r for r in training if r['cap_usd'] == candidate]
                ranked.append((sum(r['quality_met'] for r in options),
                               sum(r['replay']['best_cv'] for r in options)/6, -candidate))
            cap = -max(ranked)[2]
        assert row['operating_cap_usd'] == cap == allocation['groups'][group]['operating_cap_usd']
        observed = [r for r in policy['outcomes'] if r['group'] == group]
        successes = sum(r['quality_met'] for r in observed)
        assert len(observed) == row['validation_n'] == 3
        assert row['validation_successes'] == successes
        assert row['quality_gate_passed'] == (selected['groups'][group] is not None and successes == 3)
    tasks = json.loads((OUT/'tasks.json').read_text())
    ledger = read_rows(OUT/'ledger.jsonl')
    interruptions = json.loads((OUT/'validation_interruptions.json').read_text())
    amendment=json.loads((OUT/'validation_execution_protocol.json').read_text())
    assert hashlib.sha256((ROOT/'scripts/validation_execution.py').read_bytes()).hexdigest()==amendment['script_sha256']
    for interrupted in interruptions.values():
        for name,digest in interrupted['preserved_files'].items():
            assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest
        retained_calls = [c for c in ledger if c['session'] == interrupted['session']]
        assert hashlib.sha256(json.dumps(retained_calls,sort_keys=True).encode()).hexdigest() == interrupted['calls_sha256']
    examples = []
    for task in tasks:
        if task['partition'] != 'validation': continue
        path = session_path(task, config)
        row = json.loads((path/'summary.json').read_text())
        ref = json.loads((OUT/task['reference_file']).read_text())
        outcome = next(r for r in policy['outcomes'] if r['task'] == task['case']['id'] and r['seed'] == task['seed'])
        assert outcome['quality_met'] == (row['successful_ml'] >= 2 and meets_quality(row['best_cv'],task['request'],ref['reference_cv'],config['maximize_reference_tolerance']))
        assert outcome['best_cv'] == row['best_cv'] and outcome['cost_usd'] == row['cost_usd']
        calls = [c for c in ledger if c['session'] == row['session']]
        unknown = [c for c in calls if c['status'] != 'response']
        if unknown:
            assert row['session'] in interruptions and len(unknown) == 1
            interrupted=interruptions[row['session']]
            assert unknown[0]['status'] == 'unknown' and row['status'] == 'infrastructure_interrupted'
            assert hashlib.sha256((path/'summary.json').read_bytes()).hexdigest() == interrupted['summary_sha256']
        upper = 0.
        for call in calls:
            assert upper + call['reserved_usd'] <= outcome['cap_usd'] + 1e-12
            upper += call['upper_cost_usd'] if call['status'] == 'response' else call['reserved_usd']
        assert upper <= outcome['cap_usd']
        outcome['usage_complete'] = not unknown
        outcome['conservative_cost_usd'] = upper
        assigned = assign_operating_budget(task['request'],ref['metadata'],policy)
        assert assigned['group'] == classify(task['request'],ref['metadata']) == task['group']
        assert assigned['session_cap_usd'] == outcome['cap_usd']
        examples.append({'task': task['case']['id'], 'request':task['request'],
                         'metadata': ref['metadata'], 'assigned': assigned})
    result = {'all_checks_passed':True,'groups':6,'prospective_validation_cases':18,
              'combined_known_usd':bounded_costs(ledger)+config['prior_study_known_usd'],
              'combined_conservative_usd':raw['combined_conservative_usd'],
              'passed_quality_groups':[g for g,r in policy['groups'].items() if r['quality_gate_passed']],
              'best_effort_groups':[g for g,r in policy['groups'].items() if not r['quality_gate_passed']],
              'no_validation_used_for_selection':True,
              'retained_infrastructure_interrupted_cases':list(interruptions)}
    policy['cost_note']='Cost fields are recorded usage, lower bounds for retained interrupted cases; conservative_cost_usd includes full unknown reservations.'
    policy['execution_amendment']='validation_execution_protocol.json: later target sessions stop on success; transport waits 180s. Earlier sessions retained.'
    for group,row in policy['groups'].items():
        group_outcomes=[r for r in policy['outcomes'] if r['group']==group]
        row['usage_complete']=all(r['usage_complete'] for r in group_outcomes)
        row['conservative_validation_cost_usd']=sum(r['conservative_cost_usd'] for r in group_outcomes)
    write_json_atomic(OUT/'operating_policy.json',policy)
    write_json_atomic(OUT/'operating_verification.json',result)
    write_json_atomic(OUT/'routing_examples.json',examples)
    print(json.dumps(result,indent=2))


if __name__ == '__main__': verify()
