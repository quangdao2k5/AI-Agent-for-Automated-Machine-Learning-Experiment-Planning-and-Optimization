"""Versioned replacement of one timed-out validation session; preserves both ledgers."""
import copy
import hashlib
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import recover_request_policy_v2 as base
from scripts import run_request_policy_study_v2 as study

ORIGINAL_CASE = 'validation_moons_maximize'
SEED = 901
REPLACEMENT_CASE = ORIGINAL_CASE + '__infrastructure_replacement1'
PLAN = study.OUT / 'validation_recovery_plan.json'
_base_path, _base_run, _base_verify = base.session_path, base.run_task, base.verify_recovery


def effective_task(task):
    result = copy.deepcopy(task)
    if result['case']['id'] == ORIGINAL_CASE and result['seed'] == SEED:
        result['case']['id'] = REPLACEMENT_CASE
    return result


def session_path(task, config):
    return _base_path(effective_task(task), config)


def run_task(task, config, cap):
    return _base_run(effective_task(task), config, cap)


def verify_recovery():
    _base_verify()
    plan = json.loads(PLAN.read_text())
    assert plan['original_case'] == ORIGINAL_CASE and plan['seed'] == SEED
    assert plan['replacement_case'] == REPLACEMENT_CASE
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == plan['script_sha256']
    for name, digest in plan['preserved_files'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
    calls = [r for r in study.cal.read_rows(study.OUT/'ledger.jsonl') if r['session'] == plan['original_session']]
    assert hashlib.sha256(json.dumps(calls,sort_keys=True).encode()).hexdigest() == plan['original_calls_sha256']
    assert sum(r['status'] == 'unknown' for r in calls) == 1
    return plan


if __name__ == '__main__':
    verify_recovery()
    study.session_path, study.run_task = session_path, run_task
    if '--operating' in sys.argv:
        # The operating selector remains byte-for-byte frozen. Only its session
        # resolver/runner receives the predeclared infrastructure mapping.
        base.session_path, base.run_task, base.verify_recovery = session_path, run_task, verify_recovery
        runpy.run_path(str(ROOT/'scripts/operating_request_caps.py'), run_name='__main__')
    else:
        study.main()
