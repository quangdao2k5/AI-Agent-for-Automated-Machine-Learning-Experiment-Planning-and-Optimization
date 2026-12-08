"""Training-only operating ceilings for all groups, separate from quality certification.

Rule recorded before held-out execution. Never tunes a cap from validation scores.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import scripts.run_request_policy_study_v2 as study
from scripts import recover_request_policy_v2 as recovery
from scripts.request_policy_core import VERSION, meets_quality
from src.storage import write_json_atomic

RULE = 'operating-caps-quality-first-v1'


def choose_operating_caps(proposal):
    groups = {}
    for group, strict in proposal['groups'].items():
        rows = [r for r in proposal['evidence'] if r['group'] == group]
        if len(rows) != 18 or not all(r['usable'] for r in rows):
            raise ValueError('Need all six usable training tasks at each of three caps')
        options = []
        for cap in sorted({r['cap_usd'] for r in rows}):
            at_cap = [r for r in rows if r['cap_usd'] == cap]
            assert len(at_cap) == 6
            options.append({'cap_usd': cap, 'successes': sum(r['quality_met'] for r in at_cap),
                            'mean_best_cv': sum(r['replay']['best_cv'] for r in at_cap)/6})
        # If no candidate reaches the original 80% rule, choose best observed
        # quality, then lower cost on exact ties. Do not call this a passing cap.
        best = max(options, key=lambda r: (r['successes'], r['mean_best_cv'], -r['cap_usd']))
        groups[group] = {'operating_cap_usd': strict if strict is not None else best['cap_usd'],
                         'training_quality_cap_usd': strict,
                         'selection_reason': 'smallest_cap_passing_training' if strict is not None else 'best_observed_quality_no_passing_cap',
                         'training_options': options}
    return groups


def validate_operating(tasks, config, proposal):
    out = study.OUT
    protocol = json.loads((out/'operating_protocol.json').read_text())
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == protocol['script_sha256']
    assert protocol['rule'] == RULE
    selection = {'rule': RULE, 'groups': choose_operating_caps(proposal),
                 'training_evidence_sha256': hashlib.sha256((out/'selected_caps.json').read_bytes()).hexdigest(),
                 'rule_registered_before_validation': True}
    chosen = out/'operating_selected_caps.json'
    if chosen.exists():
        assert json.loads(chosen.read_text()) == selection
    else:
        write_json_atomic(chosen, selection)
    outcomes = []
    for task in tasks:
        if task['partition'] != 'validation':
            continue
        cap = selection['groups'][task['group']]['operating_cap_usd']
        # Reuses the same prospective validation where strict selection exists;
        # runs the previously skipped groups at their training-only fallback.
        row = study.run_task(task, config, cap)
        ref = json.loads((out/task['reference_file']).read_text())
        outcomes.append({'group': task['group'], 'task': task['case']['id'], 'seed': task['seed'],
                         'cap_usd': cap, 'cost_usd': row['cost_usd'], 'status': row['status'],
                         'best_cv': row['best_cv'], 'target_cv': task['request'].get('target_cv'),
                         'reference_cv': ref['reference_cv'], 'session': row['session'],
                         'quality_met': row['successful_ml'] >= 2 and meets_quality(row['best_cv'], task['request'],
                                          ref['reference_cv'], config['maximize_reference_tolerance'])})
        write_json_atomic(out/'operating_validation_progress.json', outcomes)
    groups = {}
    for group, selected in selection['groups'].items():
        rows = [r for r in outcomes if r['group'] == group]
        assert len(rows) == 3
        success = sum(r['quality_met'] for r in rows)
        groups[group] = {**selected, 'validation_successes': success, 'validation_n': len(rows),
                         'quality_gate_passed': selected['training_quality_cap_usd'] is not None and success == 3,
                         'mean_validation_spend_usd': sum(r['cost_usd'] for r in rows)/len(rows),
                         'max_validation_spend_usd': max(r['cost_usd'] for r in rows)}
    metas = [json.loads((out/t['reference_file']).read_text())['metadata'] for t in tasks if t['partition'] != 'gate']
    bounds = {k: [min(m[k] for m in metas), max(m[k] for m in metas)] for k in
              ('n_samples', 'n_features', 'minority_fraction', 'missing_fraction')}
    policy = {'version': RULE, 'status': 'prospectively_evaluated_operating_policy', 'classifier_version': VERSION,
              'model': config['model']['id'], 'max_ml_slots': config['max_ml_slots'], 'metadata_bounds': bounds,
              'groups': groups, 'outcomes': outcomes,
              'scope': 'Pilot synthetic tasks; a spend ceiling, not a promise to reach the target. Failed quality gates remain failed.'}
    write_json_atomic(out/'operating_policy.json', policy)
    print(json.dumps(groups, indent=2), flush=True)


if __name__ == '__main__':
    recovery.verify_recovery()
    study.session_path = recovery.session_path
    study.run_task = recovery.run_task
    study.validate = validate_operating
    sys.argv = [sys.argv[0], '--stage', 'validate']
    study.main()
