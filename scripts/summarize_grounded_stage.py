"""Offline, per-case usage/score curves; no inferred group ceilings."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.grounded_runtime.budget import spend, prior_spend
from scripts.grounded_suite import read, sha
from scripts.run_budget_calibration import read_rows
from scripts.attainable_target_gate import verify_hashes, verified_score
from src.storage import write_json_atomic

OUT = ROOT/'artifacts/week7/grounded_stage1_v2'


def analyze():
    contract = read(OUT/'live_contract.json')
    config = contract['config']
    verify_hashes(ROOT, contract['sources'])
    for relative, digest in contract['sources'].items():
        if sha(OUT/'source_archive'/relative) != digest:
            raise ValueError('Source archive mismatch')
    ledger = read_rows(OUT/'ledger.jsonl')
    if any(row['status'] != 'response' for row in ledger):
        raise ValueError('Do not summarize unresolved API attempts as measured costs')
    case_map = {e['request']['request_id']: e for e in read(ROOT/'configs/grounded_requests_v2.json')['cases']}
    rows = []
    for case_id in config['allowed_case_ids']:
        case = case_map[case_id]
        request = case['request']
        folder = OUT/'live'/case_id
        summary = read(folder/'summary.json')
        results = read_rows(folder/'results.jsonl')
        if sha(folder/'results.jsonl') != read(folder/'committed.json')['sha256']:
            raise ValueError('Results changed')
        by_id = {result['experiment_id']: result for result in results[1:]}
        entries = [e for e in read_rows(folder/'decisions.jsonl') if e.get('source') == 'llm']
        by_response = {e['response_id']: e for e in entries if e.get('response_id')}
        calls = [row for row in ledger if row['session'] == case_id]
        best = verified_score(results[0])
        curve = [{'api_calls': 0, 'cost_usd': 0., 'best_cv': best, 'source': 'reused_baseline'}]
        first_hit = None
        first_hit_call = None
        for index, call in enumerate(calls, 1):
            entry = by_response[call['response_id']]
            result = by_id.get(entry.get('experiment_id'))
            if result is not None and result['status'] == 'success':
                best = max(best, verified_score(result))
            cost = float(spend(calls[:index], False))
            curve.append({'api_calls': index, 'cost_usd': cost, 'best_cv': best,
                          'decision_status': entry['status'], 'experiment_id': entry.get('experiment_id'),
                          'model': result['config']['model_id'] if result else None,
                          'experiment_status': result['status'] if result else None})
            if request['objective'] == 'reach_target' and best >= request['target_cv'] and first_hit is None:
                first_hit = cost
                first_hit_call = index
        if abs(best - summary['best_cv']) > 1e-12:
            raise ValueError('Curve disagrees with session best')
        post_target = len(calls) - first_hit_call if first_hit_call is not None else 0
        if post_target:
            raise ValueError('Calls occurred after reaching target')
        rows.append({'case_id': case_id, 'group': case['group'], 'dataset': request['dataset'],
                     'objective': request['objective'], 'role': request['role'],
                     'baseline_cv': request['baseline_cv'], 'target_cv': request.get('target_cv'),
                     'best_cv': best, 'gain_cv': best-request['baseline_cv'],
                     'status': summary['status'], 'api_calls': len(calls), 'new_ml_runs': len(results)-1,
                     'successful_new_ml_runs': sum(r['status']=='success' for r in results[1:]),
                     'cost_usd': float(spend(calls, False)), 'first_target_cost_usd': first_hit,
                     'post_target_calls': post_target,
                     'structured_claims_checked': sum(e.get('evidence_validation',{}).get('claims_checked',0) for e in entries),
                     'full_reasoning_quality_verified': False, 'curve': curve})
    result = {'scope': 'six calibration representatives, one seed; not validated group caps',
              'cases': rows, 'total_api_calls': len(ledger),
              'new_ml_runs': sum(r['new_ml_runs'] for r in rows),
              'successful_new_ml_runs': sum(r['successful_new_ml_runs'] for r in rows),
              'known_stage_usd': float(spend(ledger, False)),
              'new_study_conservative_usd': float(prior_spend(ROOT, config)+spend(ledger)),
              'new_study_remaining_usd': float(config['shared_cap_usd'])-float(prior_spend(ROOT,config)+spend(ledger)),
              'targets_met': sum(r['first_target_cost_usd'] is not None for r in rows),
              'target_cases': sum(r['objective']=='reach_target' for r in rows),
              'six_group_caps_validated': False,
              'source_archive_verified': True,
              'artifacts_sha256': {str(p.relative_to(ROOT)): sha(p) for p in [OUT/'ledger.jsonl', OUT/'live_contract.json', OUT/'initial_review.json']}}
    write_json_atomic(OUT/'analysis.json', result)
    lines = ['# Kết quả giai đoạn 1 — bộ case có witness', '',
             'Số tiền đo từ usage, chưa phải trần đã xác nhận cho nhóm. Chỉ gồm case hiệu chỉnh.', '',
             '| Case | Nhóm | LR | Target | Best CV | API | USD | Trạng thái |',
             '| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |']
    for row in rows:
        target = 'maximize' if row['target_cv'] is None else f"{row['target_cv']:.6f}"
        lines.append(f"| [{row['case_id']}](live/{row['case_id']}/decisions.jsonl) | {row['group']} | {row['baseline_cv']:.6f} | {target} | {row['best_cv']:.6f} | {row['api_calls']} | {row['cost_usd']:.8f} | {row['status']} |")
    lines += ['', f"Giai đoạn này: **{result['known_stage_usd']:.8f} USD**. Tổng đợt mới gồm probe: **{result['new_study_conservative_usd']:.8f} USD**.",
              '', 'Phiên `paused` dừng ở checkpoint vận hành, có thể tiếp tục cùng hợp đồng; không coi là đã tìm tối ưu hoặc Agent không thể đạt target.',
              'Mỗi nhóm chỉ có một case/seed ở giai đoạn này. Chưa chạy phía xác nhận; không lấy phí một case làm trần cho cả nhóm.',
              '', '[Quỹ đạo điểm–chi phí và kiểm tra](analysis.json) · [Review lượt đầu](initial_review.json)']
    (OUT/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('cases','artifacts_sha256')}))


if __name__ == '__main__':
    analyze()
