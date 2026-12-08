"""Offline budget sensitivity; never writes a deployable policy or calls APIs."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'artifacts/week7/grounded_budget_final_v3/conclusions.json'
POLICY = ROOT / 'configs/grounded_cost_policy_v1.json'
OUT = ROOT / 'artifacts/week7/budget_revision_v2'


def quality_threshold(case):
    if case['objective'] == 'reach_target':
        return case['target_cv']
    if case['censored'] or case['status'] != 'completed' or case['gain_cv'] <= 0:
        return None
    return case['baseline_cv'] + .95 * case['gain_cv']


def required_budgets(case, reserve):
    threshold = quality_threshold(case)
    if threshold is None:
        return None
    # Each curve point is the recorded cumulative state after an API call.
    points = case['curve']
    admission_floor = 0.
    previous = 0.
    for point in points:
        if point['calls'] > 0:
            admission_floor = max(admission_floor, previous + reserve)
        previous = point['upper_usd']
        if point['best_cv'] + 1e-12 >= threshold:
            return {'observed_spend': point['upper_usd'],
                    'current_guard_required_cap': admission_floor,
                    'calls': point['calls']}
    return None


def main():
    source = json.loads(SOURCE.read_text())
    policy = json.loads(POLICY.read_text())
    groups = []
    for group, spec in policy['groups'].items():
        cases = [c for c in source['calibration'] if c['group'] == group]
        reserve = spec['reserve_margin_usd']
        records = [{'case_id': c['case_id'], 'dataset': c['dataset'],
                    'status': c['status'], 'censored': c['censored'],
                    'required': required_budgets(c, reserve)} for c in cases]
        thresholds = sorted({0., spec['cap_usd']} |
                            {v for r in records if r['required'] for k,v in r['required'].items() if k != 'calls'})
        curve = [{'cap_usd': b,
                  'observed_cost_covered': sum(r['required'] is not None and r['required']['observed_spend'] <= b+1e-12 for r in records),
                  'current_guard_admits_prefix': sum(r['required'] is not None and r['required']['current_guard_required_cap'] <= b+1e-12 for r in records),
                  'denominator': len(records)} for b in thresholds]
        groups.append({'group': group, 'old_cap': spec['cap_usd'], 'reserve': reserve,
                       'calibration_cases': records, 'curve': curve})
    OUT.mkdir(exist_ok=True, parents=True)
    result = {'status': 'offline_calibration_diagnostic_not_validated_policy',
              'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              'policy_sha256': hashlib.sha256(POLICY.read_bytes()).hexdigest(),
              'quality_fraction_for_complete_maximize': .95,
              'validation_used_to_select_caps': False,
              'warning': 'Observed prefix cost is retrospective, not an online request-admission guarantee. Censored maximize quality is unknown and remains in denominator.',
              'groups': groups}
    (OUT/'analysis.json').write_text(json.dumps(result, indent=2)+'\n')
    lines=['# Chi phí tới mốc chất lượng và tác động của guard hiện tại', '',
           'Chỉ dùng 18 case hiệu chỉnh. Không sửa policy, không gọi API, không dùng test hoặc kết quả xác nhận để chọn trần.', '',
           'Target: lần đầu đạt. Maximize hoàn tất: lần đầu giữ 95% gain quan sát; MAGIC bị gián đoạn ghi chưa xác định, không biến chi phí lỗi thành mức đủ để tối ưu.', '',
           '| Nhóm / case | Chi phí đã đo tới mốc | Trần tối thiểu để guard cũ cho đi tới mốc | Trần nhóm cũ |',
           '| --- | ---: | ---: | ---: |']
    for g in groups:
        for r in g['calibration_cases']:
            q=r['required']
            values=f"{q['observed_spend']:.8f} | {q['current_guard_required_cap']:.8f}" if q else 'Chưa xác định | Chưa xác định'
            lines.append(f"| {g['group']} / {r['case_id']} | {values} | {g['old_cap']:.2f} |")
    lines += ['', 'Cột guard tính max(chi đã tính trước call + reservation) trên tiền tố đã lưu. Chỉ phản ánh guard phiên, giả định còn tiền ở giai đoạn/tổng đợt và giữ nguyên context/output; không phải một lần chạy mới.', '',
              'Mọi điểm ngân sách và tỷ lệ case được bao phủ nằm trong [analysis.json](analysis.json). Case chưa xác định vẫn ở mẫu số. Với ba case, độ phủ chỉ nhảy theo 0%, 33,3%, 66,7%, 100%; chọn 80% hoặc 90% đều đòi đủ ba case.']
    (OUT/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
