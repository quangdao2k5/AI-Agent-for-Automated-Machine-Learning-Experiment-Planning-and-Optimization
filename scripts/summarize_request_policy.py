"""Build reproducible, per-group budget evidence from saved sessions; no API."""
import json
import sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_request_policy_study_v2 import OUT
from scripts.recover_request_policy_validation import session_path, verify_recovery
from scripts.run_budget_calibration import read_rows
from scripts.request_policy_core import replay_cap, meets_quality, select_cap
from src.storage import write_json_atomic

LABELS = {
    'target_modest__numeric': '1 — Ngưỡng cải thiện nhỏ, dữ liệu A',
    'target_modest__structured': '2 — Ngưỡng cải thiện nhỏ, dữ liệu B',
    'target_stretch__numeric': '3 — Ngưỡng cải thiện lớn, dữ liệu A',
    'target_stretch__structured': '4 — Ngưỡng cải thiện lớn, dữ liệu B',
    'maximize__numeric': '5 — Tìm best, dữ liệu A',
    'maximize__structured': '6 — Tìm best, dữ liệu B',
}


def build():
    verify_recovery()
    config = json.loads((OUT / 'contract.json').read_text())['config']
    tasks = json.loads((OUT / 'tasks.json').read_text())
    ledger = read_rows(OUT / 'ledger.jsonl')
    records = []
    for task in tasks:
        if task['partition'] == 'gate':
            continue
        path = session_path(task, config)
        if not (path / 'summary.json').exists():
            continue
        row = json.loads((path / 'summary.json').read_text())
        ref = json.loads((OUT / task['reference_file']).read_text())
        calls = [r for r in ledger if r['session'] == row['session']]
        first_hit = next((c for c in row['checkpoints'] if c['slot'] >= 2
                          and meets_quality(c['best_cv'], task['request'], ref['reference_cv'],
                                            config['maximize_reference_tolerance'])), None)
        target = task['request'].get('target_cv', ref['reference_cv'] - config['maximize_reference_tolerance'])
        record = {'group': task['group'], 'partition': task['partition'],
                  'task': task['case']['id'], 'seed': task['seed'],
                  'session': row['session'], 'summary_file': str((path / 'summary.json').relative_to(ROOT)),
                  'reference_file': str((OUT / task['reference_file']).relative_to(ROOT)),
                  'baseline_cv': row['initial_cv'], 'reference_cv': ref['reference_cv'],
                  'acceptance_cv': target, 'best_cv': row['best_cv'], 'gap_to_acceptance': row['best_cv'] - target,
                  'cost_usd': row['cost_usd'], 'status': row['status'],
                  'usage_complete': row.get('usage_complete', True),
                  'conservative_cost_usd': row.get('conservative_cost_usd'),
                  'successful_ml': row['successful_ml'], 'first_quality_hit': first_hit,
                  'quality_met': row['successful_ml'] >= 2 and row['best_cv'] >= target}
        if task['partition'] == 'train':
            record['caps'] = []
            for cap in config['candidate_caps_usd']:
                replay = replay_cap(read_rows(path / 'results.jsonl'), read_rows(path / 'decisions.jsonl'), calls, cap)
                record['caps'].append({'cap_usd': cap, 'usable': replay is not None,
                    'quality_met': replay is not None and replay['successful_ml'] >= 2 and replay['best_cv'] >= target,
                    'replay': replay})
        records.append(record)
    validation_path = OUT / 'validated_policy.json'
    validation = json.loads(validation_path.read_text()) if validation_path.exists() else None
    groups = {}
    for group, label in LABELS.items():
        rows = [r for r in records if r['group'] == group and r['partition'] == 'train']
        caps = []
        for cap in config['candidate_caps_usd']:
            candidates = [next(c for c in r['caps'] if c['cap_usd'] == cap) for r in rows]
            spent = [r['replay']['cost_usd'] for r in candidates if r['replay']]
            caps.append({'cap_usd': cap, 'n': len(rows), 'passed': sum(r['quality_met'] for r in candidates),
                         'mean_spend_usd': sum(spent)/len(spent) if spent else None,
                         'max_spend_usd': max(spent) if spent else None})
        chosen = select_cap([c for r in rows for c in r['caps']], config['candidate_caps_usd'],
                            config['required_group_success_rate']) if len(rows) == 6 else None
        groups[group] = {'label': label, 'training_complete': len(rows) == 6, 'training_caps': caps,
                         'training_selected_cap_usd': chosen,
                         'validation': validation['groups'][group] if validation else None}
    result = {'groups': groups, 'records': records,
              'note': 'Candidate selection only final when all 6 training tasks are present. Validation kept independent.'}
    write_json_atomic(OUT / 'group_evidence.json', result)
    text = '# Minh chứng trần theo sáu nhóm\n\n'
    text += 'Sinh từ log bằng `scripts/summarize_request_policy.py`; không gọi API. '
    text += 'Trần dưới đây gắn với GPT-5 mini, registry và guard đã khóa.\n\n'
    operating_path = OUT / 'operating_policy.json'
    if operating_path.exists():
        operating = json.loads(operating_path.read_text())
        text += '## Trần vận hành cho đủ sáu nhóm\n\n'
        text += '| Nhóm | Trần USD/phiên | Xác nhận tại trần | Đạt cả hai gate chất lượng |\n'
        text += '| --- | ---: | --- | --- |\n'
        for key, label in LABELS.items():
            row = operating['groups'][key]
            text += f"| {label} | {row['operating_cap_usd']:.2f} | {row['validation_successes']}/3 | {'Có' if row['quality_gate_passed'] else 'Không; best effort'} |\n"
        text += '\nTrần vận hành được chọn từ hiệu chỉnh và giữ nguyên khi xác nhận. '
        text += 'Có trần không đồng nghĩa bảo đảm đạt target; case gián đoạn vẫn nằm trong mẫu số.\n\n'
    text += '## Quy tắc chứng nhận chất lượng ban đầu\n\n'
    text += '| Nhóm | 0,12 USD: đạt/đã chạy | 0,16 USD | 0,24 USD | Chọn từ hiệu chỉnh | Xác nhận | Trần đạt tiêu chí pilot |\n'
    text += '| --- | ---: | ---: | ---: | ---: | --- | ---: |\n'
    for g in groups.values():
        counts = [f"{c['passed']}/{c['n']}" for c in g['training_caps']]
        v = g['validation']
        validation_label = f"{round(v['success_rate']*v['validation_n'])}/{v['validation_n']}" if v and v['candidate_cap_usd'] is not None else ('Không chạy: không đạt hiệu chỉnh' if v else 'Đang chờ')
        final = v['validated_cap_usd'] if v else None
        text += f"| {g['label']} | {' | '.join(counts)} | {g['training_selected_cap_usd'] or 'Không chọn'} | {validation_label} | {final or 'Không đạt/chưa xác nhận'} |\n"
    text += '\nChọn mức thấp nhất đạt ≥80% trên hiệu chỉnh (5/6) rồi xác nhận riêng (3/3). '
    text += 'Không chứng nhận mức lớn nhất nếu chất lượng vẫn không đạt. '
    text += '“Không chạy” trong bảng này chỉ nói quy trình chứng nhận gốc; kết quả xác nhận bổ sung cho trần best effort nằm ở bảng vận hành phía trên.\n\n'
    text += '## Chi tiết từng case\n\nUsage là phần phí đã ghi nhận; case gián đoạn có thể còn request chưa rõ phí, được giữ reservation trong ledger. Trạng thái và chi phí bảo thủ nằm trong log liên kết.\n\n'
    text += '| Case / seed | Nhóm | Baseline | Ngưỡng nghiệm thu | Best CV | Đạt | USD theo usage | Lượt đầu đạt | Bằng chứng |\n'
    text += '| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |\n'
    for r in records:
        hit = r['first_quality_hit']
        link = Path(r['summary_file']).relative_to('artifacts/week7/request_policy_v2').as_posix()
        text += f"| {r['task']} / {r['seed']} | {r['group']} | {r['baseline_cv']:.5f} | {r['acceptance_cv']:.5f} | {r['best_cv']:.5f} | {'Có' if r['quality_met'] else 'Không'} | {r['cost_usd']:.6f} | {hit['slot'] if hit else '—'} | [Log]({link}) |\n"
    text += '\nVới maximize, ngưỡng nghiệm thu = best của tám cấu hình tham chiếu −0,01; '
    text += 'đây là kiểm tra chất lượng, không phải optimum. Với target, dùng đúng ngưỡng yêu cầu.\n'
    (OUT / 'GROUP_EVIDENCE.md').write_text(text)
    print(json.dumps({g: {k: v for k, v in row.items() if k != 'label'} for g, row in groups.items()}, indent=2))
    return result


if __name__ == '__main__':
    build()
