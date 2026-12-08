"""Run the approved stages, stop at quality/budget failures, and maintain a live report."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_request_policy_study import OUT
from scripts.run_budget_calibration import read_rows
from scripts.continue_budget_calibration import bounded_costs
from src.storage import write_json_atomic

REPORT=ROOT/'reports/020-request-policy-quality-first.md'

def publish(state):
    rows=[json.loads(p.read_text()) for p in (OUT/'sessions').rglob('summary.json')]
    calls=read_rows(OUT/'ledger.jsonl');known=bounded_costs(calls);upper=bounded_costs(calls,conservative=True)
    counts={part:sum(r['case'].startswith(part+'_') for r in rows) for part in ['gate','train','validation']}
    gate=json.loads((OUT/'quality_gate.json').read_text()) if (OUT/'quality_gate.json').exists() else None
    text=f'''# 020 — Chính sách trần theo yêu cầu, ưu tiên chất lượng

**Ngày:** 27/10/2026  
**Liên quan roadmap:** hiệu chỉnh chính sách trước benchmark tuần 7  
**Trạng thái thực thi:** `{state}`. Báo cáo này cập nhật khi tiến trình chạy; không coi công việc đang chạy là hoàn thành.

## Kết quả chính

- Đã chuẩn bị 57 yêu cầu: 3 kiểm tra model, 36 hiệu chỉnh và 18 xác nhận; sáu nhóm theo mục tiêu và metadata. Chạy thành công 168 ML tham chiếu trên 21 dataset phát triển.
- Đã có kết quả: kiểm tra model **{counts['gate']}/3**, hiệu chỉnh **{counts['train']}/36**, xác nhận **{counts['validation']}/18**. Các nhóm không chọn được trần sẽ không chạy xác nhận trả phí.
- API có usage: **{known:.6f} USD**; tổng bảo thủ kể cả request đang chờ/chưa rõ: **{upper:.6f} USD**, trong giới hạn **5 USD** được duyệt. Các con số này chỉ thuộc đợt mới.

## Công việc và quyết định

Phân nhóm bằng mục tiêu (tìm best, ngưỡng gần/xa baseline) kết hợp đặc tính dữ liệu có sẵn trước khi tối ưu. Mọi nhóm đều chạy cùng quy trình Agent. Không dùng số lượt ML làm loại yêu cầu. Model khởi đầu là GPT-5 mini; chất lượng được kiểm tra trước khi chọn trần, cho phép thay model/prompt bằng version mới nếu không đạt, không chọn chỉ vì rẻ.

Bộ tham chiếu tám model mặc định chỉ dùng kiểm tra chất lượng; Agent chỉ biết baseline LR và kết quả chính nó đã chạy. Hiệu chỉnh dùng seed 301/302; xác nhận seed 901 và tham số sinh dữ liệu khác. Bảng trần được khóa từ training trước khi xem kết quả xác nhận.

Lưới 0,12/0,16/0,24 USD là **ứng viên để thử**, chưa phải kết luận. Hiệu chỉnh dùng replay guard theo từng prefix vì planner không nhận USD; xác nhận chạy trực tiếp ở trần đã chọn. Các ngưỡng phân nhóm/chấp nhận là tiêu chí thiết kế khai báo trước, không được gán thành kết luận từ paper. Xem [giao thức đầy đủ](../docs/REQUEST_BUDGET_STUDY.md).

## Kiểm tra và bằng chứng

- [Cấu hình](../configs/request_policy_study.json), [contract](../artifacts/week7/request_policy_v1/contract.json), [danh sách 57 yêu cầu](../artifacts/week7/request_policy_v1/tasks.json), [checksum task/reference](../artifacts/week7/request_policy_v1/prepared_integrity.json).
- [Runner theo giai đoạn](../scripts/run_request_policy_study.py), [phân nhóm/chọn trần](../scripts/request_policy_core.py), [áp policy cho yêu cầu mới](../scripts/apply_request_budget.py), [audit/export offline](../scripts/audit_request_policy.py).
- [Ledger API](../artifacts/week7/request_policy_v1/ledger.jsonl), [log kiểm tra model](../artifacts/week7/request_policy_v1/gate.log), [test policy](../tests/test_request_policy.py).
'''
    if gate:
        text+='\n### Kiểm tra chất lượng model\n\nKết quả gate: **'+('đạt' if gate['passed'] else 'không đạt; dừng để xem lại model/context')+'**. [Chi tiết](../artifacts/week7/request_policy_v1/quality_gate.json).\n\n'
        text+='| Phiên | Tăng F1 so LR | Gần mốc tham chiếu | ML thành công | USD |\n| --- | ---: | --- | ---: | ---: |\n'
        for r in gate['rows']:
            text+=f"| {r['session'].split('/')[0]} | {r['gain']:.5f} | {r['reference_match']} | {r['ml_fraction']:.0%} | {r['cost_usd']:.5f} |\n"
    for name,label in [('selected_caps.json','Bảng chọn trên hiệu chỉnh'),('training_quality_gate.json','Gate chất lượng sau hiệu chỉnh'),('validated_policy.json','Kết quả xác nhận'),('verification.json','Kiểm chứng độc lập'),('policy.json','Policy được xuất')]:
        if (OUT/name).exists():text+=f'\n- [{label}](../artifacts/week7/request_policy_v1/{name}).\n'
    if (OUT/'policy.json').exists():
        policy=json.loads((OUT/'policy.json').read_text());text+='\n### Trần theo nhóm sau xác nhận\n\n| Nhóm | Trần đã xác nhận (USD) | Đạt / số mẫu xác nhận |\n| --- | ---: | --- |\n'
        for group,row in policy['groups'].items():
            text+=f"| {group} | {row['validated_cap_usd'] if row['validated_cap_usd'] is not None else 'Chưa có'} | {row['success_rate']:.0%} / {row['validation_n']} |\n"
    text+='''
## Hạn chế và việc chưa làm

Sáu mẫu hiệu chỉnh và ba mẫu xác nhận mỗi nhóm là pilot, chưa bảo đảm tỷ lệ thành công trên mọi bài toán thực. Các ngưỡng pressure mới thử ở 0,10/0,40; phân nhóm giá trị trung gian là giả thuyết cần tiếp tục xác nhận. Bài toán ngoài phạm vi/nhóm chưa đạt không được tự cấp trần. Chưa chấm rubric định tính hoặc chạy benchmark chính.

## Bước tiếp theo

Tiến trình chỉ đi tiếp khi các gate đạt. Lỗi chất lượng/hạ tầng/ngân sách thì lưu bằng chứng và dừng để xử lý; không tự tăng chi. Khi policy có kết quả, rà soát các nhóm đạt/chưa đạt và phạm vi áp dụng trước benchmark tuần 7.
'''
    REPORT.write_text(text)
    write_json_atomic(OUT/'progress.json',{'state':state,'counts':counts,'known_cost_usd':known,'conservative_usd':upper})
    index=ROOT/'reports/README.md';s=index.read_text();row=f'| 020 | 27/10/2026 | [Chính sách trần theo yêu cầu, ưu tiên chất lượng](020-request-policy-quality-first.md) | {state}; gate {counts["gate"]}/3, hiệu chỉnh {counts["train"]}/36, xác nhận {counts["validation"]}/18; chưa benchmark chính |'
    if '| 020 |' in s:s='\n'.join(row if l.startswith('| 020 |') else l for l in s.splitlines())+'\n'
    else:s=s.replace('\n## Quy ước','\n'+row+'\n\n## Quy ước')
    index.write_text(s)


def command(stage,argv):
    log=(OUT/f'{stage}.log').open('a')
    proc=subprocess.Popen([sys.executable,'-u',*argv],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    while proc.poll() is None:
        publish(stage);time.sleep(20)
    log.close();publish(stage+'_finished')
    return proc.returncode==0


def main():
    if '--snapshot' in sys.argv:publish('quality_gate_running');return
    gate=json.loads((OUT/'quality_gate.json').read_text())
    if not gate['passed']:publish('quality_gate_failed');return
    if not command('audit_inputs',['scripts/audit_request_policy.py']):publish('audit_failed');return
    if not command('training',['scripts/run_request_policy_study.py','--stage','train']):publish('training_interrupted_review_required');return
    if not json.loads((OUT/'training_quality_gate.json').read_text())['passed']:
        publish('training_quality_failed_review_model');return
    if not command('validation',['scripts/run_request_policy_study.py','--stage','validate']):publish('validation_interrupted_review_required');return
    if not command('export',['scripts/audit_request_policy.py','--export']):publish('verification_failed_no_release');return
    publish('pilot_policy_complete_review_group_coverage')

if __name__=='__main__':main()
