"""Explicit infrastructure replacement; frozen scientific protocol stays unchanged.

Only the predeclared exhausted-credit session is replaced. The original files
and all of its ledger charges/reservations remain untouched. No score-based retry.
"""
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import scripts.run_request_policy_study_v2 as study

ORIGINAL_CASE = 'train_noisy_0p1'
SEED = 302
REPLACEMENT_CASE = ORIGINAL_CASE + '__infrastructure_replacement1'
PLAN = study.OUT / 'recovery_plan.json'
_session_path = study.session_path
_run_task = study.run_task


def effective_task(task):
    result = copy.deepcopy(task)
    if result['case']['id'] == ORIGINAL_CASE and result['seed'] == SEED:
        result['case']['id'] = REPLACEMENT_CASE
    return result


def session_path(task, config):
    return _session_path(effective_task(task), config)


def verify_recovery():
    plan = json.loads(PLAN.read_text())
    assert plan['original_case'] == ORIGINAL_CASE and plan['seed'] == SEED
    assert plan['replacement_case'] == REPLACEMENT_CASE
    for name, digest in plan['preserved_files'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == plan['recovery_script_sha256']
    rows = study.cal.read_rows(study.OUT / 'ledger.jsonl')
    original = plan['original_session']
    saved = [r for r in rows if r['session'] == original]
    assert hashlib.sha256(json.dumps(saved, sort_keys=True).encode()).hexdigest() == plan['original_calls_sha256']
    assert len(saved) == plan['original_api_attempts']
    assert sum(r['status'] == 'unknown' for r in saved) == 1
    return plan


def run_task(task, config, cap):
    return _run_task(effective_task(task), config, cap)


if __name__ == '__main__':
    verify_recovery()
    study.session_path = session_path
    study.run_task = run_task
    study.main()
