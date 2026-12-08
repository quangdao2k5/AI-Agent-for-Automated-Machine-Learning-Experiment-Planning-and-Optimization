"""Offline matched-target audit and dataset-balanced cost frontiers. No API/ML.

This is a diagnostic of frozen v4 trajectories, not a replacement live policy.
Witnesses are evaluator-only; no request/prompt is modified by this script.
"""
from collections import defaultdict
from decimal import Decimal, ROUND_CEILING
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.freeze_grounded_cases import collect_rows, make_entries
from scripts.grounded_groups import classify, data_profile
from scripts.grounded_suite import read, sha
from scripts.replay_budget_v2 import records, CONFIG
from scripts.budget_v2.guard import quote
from scripts.attainable_target_gate import verified_score
from src.storage import write_json_atomic

OUT = ROOT / 'artifacts/budget_pair_audit_v1'


def cost_to_target(baseline, target, steps):
    """First hit in one common trajectory; failed hits remain unresolved (None)."""
    if not all(math.isfinite(x) for x in (baseline, target)) or not 0 <= baseline < target <= 1:
        raise ValueError('Require a witnessed improvement target')
    best, cost, admission = baseline, 0., 0.
    for step in steps:
        values = [step[k] for k in ('best_cv', 'upper_usd', 'admission_cap_usd')]
        if not all(math.isfinite(x) for x in values):
            raise ValueError('Non-finite curve')
        if not best <= values[0] <= 1 or values[1] < cost or values[2] < admission or values[2] < values[1]:
            raise ValueError('Non-monotonic or under-accounted curve')
        best, cost, admission = values
        if best >= target - 1e-12:
            return {k: step[k] for k in ('calls', 'best_cv', 'known_usd', 'upper_usd', 'admission_cap_usd')}
    return None


def balanced_frontier(cases, coverage=.8, min_datasets=3):
    """Smallest millidollar cap covering a dataset-balanced fraction of ALL cases.

    None means no observed hit, never a zero cost. Incomplete cases stay in the
    denominator. This returns a development candidate only, never a guarantee.
    """
    if not cases or not 0 < coverage <= 1 or min_datasets < 1:
        raise ValueError('Invalid frontier input')
    ids = [c['case_id'] for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate case')
    if any(c['role'] != 'calibration' for c in cases):
        raise ValueError('Confirmation data must not fit caps')
    groups = defaultdict(list)
    for c in cases:
        amount = c['required_cap_usd']
        if amount is not None and (type(amount) not in (int, float) or not math.isfinite(amount) or amount < 0):
            raise ValueError('Invalid cost')
        groups[c['dataset']].append(c)
    levels = sorted({0.} | {float(Decimal(str(c['required_cap_usd'])).quantize(Decimal('.001'), rounding=ROUND_CEILING))
                           for c in cases if c['required_cap_usd'] is not None})
    curve = []
    for cap in levels:
        rates = {d: sum(c['required_cap_usd'] is not None and c['required_cap_usd'] <= cap + 1e-12
                        for c in cs) / len(cs) for d, cs in groups.items()}
        curve.append({'cap_usd': cap, 'dataset_balanced_hit_rate': sum(rates.values()) / len(rates),
                      'by_dataset': rates})
    candidate = next((p['cap_usd'] for p in curve if p['dataset_balanced_hit_rate'] >= coverage - 1e-12), None)
    sufficient = len(groups) >= min_datasets
    return {'curve': curve, 'datasets': len(groups), 'cases': len(cases), 'required_coverage': coverage,
            'unreached_cases': sum(c['required_cap_usd'] is None for c in cases),
            'candidate_cap_usd': candidate if sufficient else None,
            'status': 'candidate_needs_independent_confirmation' if sufficient and candidate is not None
                      else 'insufficient_dataset_coverage' if not sufficient else 'coverage_not_attained',
            'new_policy_activated': False}


def replay_steps(raw, profile):
    # Rebuild quotes from actual messages, including the accumulated costs of
    # rejected/unknown calls, instead of trusting a precomputed cap column.
    pairs = records(raw)
    indices = raw.get('response_curve_indices', list(range(1, len(pairs) + 1)))
    steps, floor = [], 0.
    for (call, decision), idx in zip(pairs, indices):
        point = raw['curve'][idx]
        q = quote(decision['messages'], decision['response_schema'], CONFIG, profile)
        if call['prompt_tokens'] > q['input_tokens_reserved']:
            raise ValueError('Input underestimate: do not certify replay')
        floor = max(floor, raw['curve'][idx-1]['upper_usd'] + q['reserved_usd'], point['upper_usd'])
        steps.append({**point, 'admission_cap_usd': floor})
    return steps


def main():
    rows, manifests = collect_rows()  # verifies hashes, registry and measured fold scores
    entries, witnesses = make_entries(rows)
    refs = {w['request_id']: w['reference'] for w in witnesses}
    partition = read(ROOT / 'configs/grounded_partition_v1.json')
    policy = read(ROOT / 'configs/grounded_cost_policy_v2.json')
    source = ROOT / 'artifacts/week7/budget_recovery_v2/recovered_conclusions.json'
    old = read(source)
    trajectories = {(c['dataset'], c['seed']): c for role in old.values() for c in role if c['objective'] == 'maximize'}
    by_case = defaultdict(list)
    for e in entries:
        if e['request']['objective'] == 'reach_target':
            by_case[e['request']['dataset'], e['request']['seed']].append(e)
    pairs = []
    sources = {**manifests, str(source.relative_to(ROOT)): sha(source),
               'scripts/budget_pair_audit.py': sha(Path(__file__)),
               'configs/grounded_partition_v1.json': sha(ROOT / 'configs/grounded_partition_v1.json'),
               'configs/grounded_cost_policy_v2.json': sha(ROOT / 'configs/grounded_cost_policy_v2.json')}
    for (dataset, seed), es in sorted(by_case.items()):
        es.sort(key=lambda e: e['request']['target_cv'])
        if len(es) < 2:
            continue
        lo, hi = es[0], es[-1]
        lr, hr = lo['request'], hi['request']
        wr = [refs[r['request_id']] for r in (lr, hr)]
        if wr[0]['split_sha256'] != wr[1]['split_sha256'] or wr[0]['data_sha256'] != wr[1]['data_sha256']:
            raise ValueError('Witness pair uses different data/folds')
        if lr['baseline_cv'] != hr['baseline_cv']:
            raise ValueError('Different baseline')
        raw = trajectories.get((dataset, seed))
        if raw and abs(raw['baseline_cv'] - lr['baseline_cv']) > 1e-12:
            raise ValueError('Trajectory baseline differs')
        if raw:
            folder = ROOT / raw['folder']
            contract = read(folder / 'session.json')['contract']
            provenance = contract['provenance']
            if any(provenance[k] != wr[0][k] for k in ('data_sha256', 'split_sha256')):
                raise ValueError('Trajectory/witness data or folds differ')
            if contract['case']['request']['metric'] != lr['metric']:
                raise ValueError('Trajectory/witness metric differs')
            if read(folder / 'committed.json')['sha256'] != sha(folder / 'results.jsonl'):
                raise ValueError('Committed ML results changed')
            results = [json.loads(line) for line in (folder / 'results.jsonl').read_text().splitlines() if line]
            scores = [verified_score(r) for r in results if r['status'] == 'success']
            if results[0]['mean_cv_macro_f1'] != lr['baseline_cv'] or max(scores) != raw['best_cv']:
                raise ValueError('Trajectory metrics differ from analyzed curve')
        steps = replay_steps(raw, policy['input_profile']) if raw else []
        if raw:
            for name in ('decisions.jsonl', 'api_calls.jsonl', 'results.jsonl', 'session.json', 'committed.json'):
                path = ROOT / raw['folder'] / name
                sources[str(path.relative_to(ROOT))] = sha(path)
        hits = [cost_to_target(r['baseline_cv'], r['target_cv'], steps) for r in (lr, hr)]
        if hits[1] and (not hits[0] or hits[0]['admission_cap_usd'] > hits[1]['admission_cap_usd']):
            raise ValueError('Higher target reached before lower on common trajectory')
        groups = [classify(e['request'], e['metadata'], partition) for e in (lo, hi)]
        pairs.append({'dataset': dataset, 'seed': seed, 'original_role': lr['role'],
                      'current_role': 'development_only_previously_inspected', 'profile': data_profile(lo['metadata']),
                      'request_ids': [lr['request_id'], hr['request_id']], 'targets': [lr['target_cv'], hr['target_cv']],
                      'old_groups': groups, 'straddles_old_boundary': groups[0] != groups[1],
                      'witness_files': [w['result_file'] for w in wr],
                      'public_sources': [w['source']['url'] for w in wr],
                      'data_sha256': wr[0]['data_sha256'], 'split_sha256': wr[0]['split_sha256'],
                      'trajectory': raw['folder'] if raw else None,
                      'trajectory_status': raw['status'] if raw else 'not_available', 'hits': hits,
                      'interpretation': 'shared maximize path, not a target-conditioned live comparison'})
    coverage = []
    for profile in ('numeric', 'structured'):
        ps = [p for p in pairs if p['profile'] == profile]
        coverage.append({'profile': profile, 'matched_pairs': len(ps), 'datasets': sorted({p['dataset'] for p in ps}),
                         'boundary_crossing_pairs': sum(p['straddles_old_boundary'] for p in ps),
                         'both_targets_reached_pairs': sum(all(p['hits']) for p in ps)})
    out = {'version': 'budget-pair-audit-v1', 'scope': 'offline diagnostic, no cap fitting or activation',
           'verified_reference_rows': len(rows), 'requests': len(entries), 'pairs': pairs, 'coverage': coverage,
           'sources': sources, 'api_calls': 0, 'new_ml_runs': 0, 'new_api_cost_usd': 0,
           'new_policy_activated': False, 'independent_confirmation': False}
    OUT.mkdir(parents=True, exist_ok=True)
    write_json_atomic(OUT / 'audit.json', out)
    lines = ['# Kiểm tra target ghép cặp trên log có sẵn', '',
             'Hai target cùng dataset/seed/folds, lấy từ cấu hình tham chiếu công khai đã đo lại. Chi phí bên dưới là mức cần để guard cho chạy tới mốc trên cùng quỹ đạo Maximize; không phải phiên biết target từ đầu.', '',
             '| Dataset | Seed | Target thấp / cao | USD tới thấp / cao | Khác nhóm cũ? | Quỹ đạo |',
             '| --- | ---: | --- | --- | --- | --- |']
    for p in pairs:
        costs = ' / '.join(f"{h['admission_cap_usd']:.8f}" if h else 'chưa quan sát đạt' for h in p['hits'])
        lines.append(f"| {p['dataset']} | {p['seed']} | {p['targets'][0]:.6f} / {p['targets'][1]:.6f} | {costs} | {p['straddles_old_boundary']} | {p['trajectory_status']} |")
    lines += ['', 'Chưa quan sát đạt có thể do không có quỹ đạo, phiên chưa hoàn tất hoặc agent chưa chạm target; phân biệt bằng `trajectory_status` trong audit. Không thay bằng chi phí 0, không loại khỏi mẫu để tính tỷ lệ đẹp hơn.',
              '', 'Các dữ liệu cũ đã dùng phát triển, không đổi tên thành tập xác nhận mới. Chưa tạo trần v3.', '', '[Bằng chứng và hash nguồn](audit.json)']
    (OUT / 'RESULTS.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps({'coverage': coverage, 'pairs': len(pairs), 'new_api_cost_usd': 0}, indent=2))


if __name__ == '__main__':
    main()
