"""Read-only diagnosis of all 18 validation cases; never calls API or changes caps."""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'artifacts/week7/request_policy_v2'
OUT = ROOT / 'artifacts/week7/model_comparison_preflight'


def stop_category(status, achieved):
    if achieved:
        return 'quality_met'
    if status == 'infrastructure_interrupted':
        return 'infrastructure_interrupted'
    if status == 'Session USD reservation limit':
        return 'dollar_guard_stopped'
    if status == 'completed':
        return 'ml_horizon_exhausted'
    return 'other_stop'


def summarize_trace(results, target):
    valid = [(i, r) for i, r in enumerate(results, 1) if r['status'] == 'success']
    if not valid:
        raise ValueError('No successful ML result')
    best = max(r['mean_cv_macro_f1'] for _, r in valid)
    first_best = next(i for i, r in valid if r['mean_cv_macro_f1'] == best)
    return dict(best_cv=best, successful_ml=len(valid), best_first_slot=first_best,
                subsequent_slots_without_improvement=len(results)-first_best,
                gap_to_target=best-target, quality_met=len(valid) >= 2 and best >= target,
                models_tried=sorted({r['config']['model_id'] for _, r in valid}))


def main():
    hashes = {}

    def read(path, jsonl=False):
        hashes[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
        return [json.loads(s) for s in path.read_text().splitlines()] if jsonl else json.loads(path.read_text())

    verification = read(SOURCE / 'operating_verification.json')
    assert verification['all_checks_passed']
    records = read(SOURCE / 'group_evidence.json')['records']
    rows, packets = [], []
    for record in records:
        if record['partition'] != 'validation':
            continue
        path = ROOT / record['summary_file']
        summary = read(path)
        results = read(path.parent / 'results.jsonl', True)
        decisions = read(path.parent / 'decisions.jsonl', True)
        ref = read(ROOT / record['reference_file'])
        manifest = read(path.parent / 'data_manifest.json')
        assert manifest['data_sha256'] == ref['data_sha256']
        trace = summarize_trace(results, record['acceptance_cv'])
        assert trace['best_cv'] == summary['best_cv'] and trace['quality_met'] == record['quality_met']
        row = {k: record[k] for k in ('task', 'group', 'seed', 'baseline_cv', 'acceptance_cv', 'reference_cv', 'summary_file')}
        row.update(trace, status=summary['status'], stop_category=stop_category(summary['status'], trace['quality_met']),
                   reference_reaches_target=ref['reference_cv'] >= record['acceptance_cv'],
                   invalid_outputs=summary['invalid_outputs'], duplicates=summary['duplicates'],
                   cost_usd=summary['cost_usd'], data_sha256=manifest['data_sha256'])
        rows.append(row)
        # Follow the existing rubric: slots 2/10/20 plus first decision after non-improvement/failure.
        chosen = {2, 10, 20}
        best = None
        added_non_improvement = added_failure = False
        for i, r in enumerate(results, 1):
            if r['status'] != 'success':
                if not added_failure:
                    chosen.add(i+1); added_failure = True
                continue
            score = r['mean_cv_macro_f1']
            if best is not None and score <= best and not added_non_improvement:
                chosen.add(i+1); added_non_improvement = True
            best = score if best is None else max(best, score)
        for slot in sorted(chosen):
            result = results[slot-1] if slot <= len(results) else None
            decision = next((d for d in decisions if result and d.get('experiment_id') == result['experiment_id']
                             and d.get('status') == 'executed' and d.get('source') == 'llm'), None)
            packets.append({'task': record['task'], 'slot': slot,
                            'missing_reason': None if decision else 'No executed LLM decision at this slot',
                            'decision': decision, 'outcome': result, 'history_before': results[:slot-1],
                            'next_executed_decision': next((d for d in decisions if slot < len(results)
                                and d.get('experiment_id') == results[slot]['experiment_id']
                                and d.get('status') == 'executed'), None),
                            'rubric_scores': None, 'review_status': 'not_scored'})
    assert len(rows) == 18 and len({r['task'] for r in rows}) == 18
    # Cross-request lookup is diagnostic only: no scores are fed back to the planner.
    for row in rows:
        same_data = [r for r in rows if r['data_sha256'] == row['data_sha256']]
        observed = max([row['reference_cv']] + [r['best_cv'] for r in same_data])
        row.update(best_observed_on_same_data=observed,
                   another_observed_run_reaches_target=observed >= row['acceptance_cv'])
    counts = dict(Counter(r['stop_category'] for r in rows))
    result = {'date': '2026-11-02', 'cases': rows, 'counts': counts,
              'known_cost_usd': verification['combined_known_usd'],
              'conservative_cost_usd': verification['combined_conservative_usd'],
              'remaining_old_authorization_usd': 5-verification['combined_conservative_usd'],
              'source_sha256': hashes, 'qualitative_rubric_scored': False,
              'note': 'Stop categories describe observations, not causal attribution. Reference and pooled best are not optima.'}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'failure_analysis.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    (OUT / 'rubric_packet.json').write_text(json.dumps(packets, ensure_ascii=False, indent=2)+'\n')
    text = '# Phân tích độc lập 18 case xác nhận\n\n'
    text += f"Kết quả: {counts}. Các nhãn chỉ mô tả điểm dừng, không khẳng định nguyên nhân.\n\n"
    text += '| Case | Đích | Best CV | Chênh lệch | ML thành công | Điểm dừng | Nguồn |\n| --- | ---: | ---: | ---: | ---: | --- | --- |\n'
    for r in rows:
        link = '../request_policy_v2/' + Path(r['summary_file']).relative_to('artifacts/week7/request_policy_v2').as_posix()
        text += f"| {r['task']} | {r['acceptance_cv']:.6f} | {r['best_cv']:.6f} | {r['gap_to_target']:+.6f} | {r['successful_ml']} | {r['stop_category']} | [Log]({link}) |\n"
    text += '\nNăm case cải thiện lớn không đạt đã chạy đủ 24 ML. Tăng trần USD nhưng giữ 24 lượt sẽ không tự tạo thêm lượt tìm kiếm. '
    text += 'Không có cấu hình đã quan sát nào đạt đích của năm case này; điều đó không chứng minh target bất khả thi.\n\n'
    text += 'Case linear cải thiện nhỏ bị guard dừng, thiếu 0,000196 macro-F1; một phiên khác trên cùng dữ liệu đã vượt target này. '
    text += 'Đây là bằng chứng target từng đạt được, không phải chứng minh tăng tiền cho phiên đó chắc chắn thành công.\n\n'
    text += 'Bộ rubric được trích theo quy tắc hiện hành ở lượt 2/10/20 và lượt đầu sau không cải thiện/lỗi. '
    text += 'Giữ cả ca thiếu; điểm vẫn null, chưa chấm chất lượng reasoning.\n'
    (OUT / 'FAILURE_ANALYSIS.md').write_text(text)
    print(json.dumps({'counts': counts, 'rubric_entries': len(packets),
                      'available_rubric_decisions': sum(p['decision'] is not None for p in packets),
                      'remaining_old_authorization_usd': result['remaining_old_authorization_usd']}, indent=2))


if __name__ == '__main__':
    main()
