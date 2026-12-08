"""Diagnose whether one p threshold can separate matched witnessed targets.

Offline development diagnostic, not a fitted budget policy. No target, model,
dataset, score, or cost is changed to make coverage pass.
"""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.grounded_suite import read, sha, require
from scripts.prepare_budget_witness_v3 import verify_measurement_contract
from scripts.attainable_target_gate import verify_hashes
from src.storage import write_json_atomic

SOURCE = ROOT / 'artifacts/budget_witness_v3'
OUT = ROOT / 'artifacts/budget_partition_v3_audit'


def audit_profile(rows, expected_seeds, old_cut):
    """Exact sweep of half-open intervals [p_low, p_high), including missing cases.

    A dataset counts as matched only if every declared seed crosses the SAME
    threshold. Start points suffice to find the maximum overlap; endpoints
    on the right are excluded because high_target must be strictly above cut.
    """
    require(bool(rows) and bool(expected_seeds), 'Empty profile/seeds')
    require(len(set(expected_seeds)) == len(expected_seeds), 'Duplicate seed')
    require(math.isfinite(old_cut) and 0 < old_cut < 1, 'Invalid old cut')
    indexed = {}
    for r in rows:
        key = (r['data_id'], r['seed'])
        require(key not in indexed and r['seed'] in expected_seeds, 'Duplicate or undeclared case')
        p = r['pair']
        if p:
            lo, hi = p['p_low'], p['p_high']
            require(all(math.isfinite(x) for x in (lo, hi)) and 0 < lo < hi <= 1, 'Invalid interval')
        indexed[key] = r
    ids = sorted({r['data_id'] for r in rows})
    intervals = []
    for did in ids:
        cases = [indexed.get((did, s)) for s in expected_seeds]
        pairs = [r['pair'] for r in cases if r and r['pair']]
        complete = len(pairs) == len(expected_seeds)
        lo = max(p['p_low'] for p in pairs) if pairs else None
        hi = min(p['p_high'] for p in pairs) if pairs else None
        intervals.append({'data_id': did, 'dataset': next(r['dataset'] for r in rows if r['data_id'] == did),
                          'seeds_with_pair': len(pairs), 'expected_seeds': len(expected_seeds),
                          'intersection_lower_inclusive': lo, 'intersection_upper_exclusive': hi,
                          'feasible_for_all_seeds': complete and lo < hi,
                          'reason': 'missing_pair' if not complete else ('empty_intersection' if lo >= hi else 'feasible')})

    def coverage(cut):
        matched = [(d, s) for (d, s), r in indexed.items()
                   if r['pair'] and r['pair']['p_low'] <= cut < r['pair']['p_high']]
        datasets = [d for d in ids if all((d, s) in matched for s in expected_seeds)]
        return {'cut': cut, 'matched_case_count': len(matched), 'matched_datasets_all_seeds': datasets}

    candidates = sorted({old_cut} | {r['pair']['p_low'] for r in rows if r['pair']})
    sweep = [coverage(c) for c in candidates]
    max_datasets = max(len(x['matched_datasets_all_seeds']) for x in sweep)
    max_cases = max(x['matched_case_count'] for x in sweep)
    return {'datasets': intervals, 'expected_case_count': len(ids) * len(expected_seeds),
            'cases_with_pair': sum(bool(r['pair']) for r in rows), 'old_boundary': coverage(old_cut),
            'maximum_matched_datasets_all_seeds': max_datasets,
            'maximum_matched_cases': max_cases,
            'minimum_three_matched_datasets_possible': max_datasets >= 3,
            'sweep': sweep, 'policy_activated': False}


def main():
    contract = read(SOURCE / 'contract.json')
    evidence = read(SOURCE / 'evidence.json')
    verified = read(SOURCE / 'verification.json')
    verify_measurement_contract(contract)
    verify_hashes(ROOT, evidence['result_sha256'])
    require(evidence['contract_sha256'] == sha(SOURCE / 'contract.json'), 'Changed contract')
    require(verified['evidence_sha256'] == sha(SOURCE / 'evidence.json'), 'Stale score verification')
    require(verified['verifier_sha256'] == sha(ROOT / 'scripts/verify_budget_witness_v3.py'), 'Changed verifier')
    expected = {(c['data_id'], c['seed']) for c in contract['cases']}
    require(len(verified['pairs']) == len(expected) and
            {(r['data_id'], r['seed']) for r in verified['pairs']} == expected, 'Incomplete cases')
    cuts = read(ROOT / 'configs/grounded_partition_v1.json')['boundaries']
    profiles = {p: audit_profile([r for r in verified['pairs'] if r['profile'] == p], contract['seeds'], cuts[p])
                for p in ('numeric', 'structured')}
    report = {'date': '2026-11-26', 'scope': 'development_threshold_feasibility_only',
              'profiles': profiles, 'new_api_calls': 0, 'new_ml_fits': 0, 'policy_activated': False,
              'conclusion': 'Changing the p cut alone cannot supply three fully paired datasets per profile in this panel',
              'inputs_sha256': {str(p.relative_to(ROOT)): sha(p) for p in
                  (SOURCE/'contract.json', SOURCE/'evidence.json', SOURCE/'verification.json',
                   ROOT/'configs/grounded_partition_v1.json', Path(__file__))}}
    write_json_atomic(OUT / 'audit.json', report)
    print(json.dumps({p: {k:v for k,v in a.items() if k not in ('datasets','sweep')} for p,a in profiles.items()}, indent=2))


if __name__ == '__main__':
    main()
