"""Publish final budget decisions only after all 18 prospective runs pass audit."""
import json
import shutil
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.run_request_policy_study_v2 import OUT
from scripts.summarize_request_policy import LABELS
from src.storage import write_json_atomic


def main():
    current = ROOT/'configs/request_budget_policy.json'
    if current.exists() and json.loads(current.read_text()).get('status', '').startswith('suspended_'):
        raise RuntimeError('Historical publisher cannot reactivate a suspended policy; create a new calibration version')
    verification=json.loads((OUT/'operating_verification.json').read_text())
    assert verification['all_checks_passed'] and verification['prospective_validation_cases']==18
    policy=json.loads((OUT/'operating_policy.json').read_text())
    evidence=json.loads((OUT/'group_evidence.json').read_text())
    raw=json.loads((OUT/'verification.json').read_text())
    assert all(g['training_complete'] for g in evidence['groups'].values())
    write_json_atomic(ROOT/'configs/request_budget_policy.json',policy)
    table='| Nhóm | Trần USD/phiên | Hiệu chỉnh tại trần | Xác nhận | Trạng thái chất lượng |\n| --- | ---: | --- | --- | --- |\n'
    reasons=[]
    for group,label in LABELS.items():
        row=policy['groups'][group];cap=row['operating_cap_usd']
        rates=evidence['groups'][group]['training_caps']
        selected=next(r for r in rates if r['cap_usd']==cap)
        status='Đạt gate pilot' if row['quality_gate_passed'] else 'Best effort; không đạt gate'
        table+=f"| {label} | **{cap:.2f}** | {selected['passed']}/6 | {row['validation_successes']}/3 | {status} |\n"
        sequence='; '.join(f"{r['cap_usd']:.2f} USD: {r['passed']}/6" for r in rates)
        why=('Mức thấp nhất đạt ít nhất 5/6 trên hiệu chỉnh.' if row['training_quality_cap_usd'] is not None
             else 'Không mức nào đạt 5/6; chọn mức có nhiều ca đạt nhất, rồi mean best CV cao hơn, rồi mức rẻ hơn khi hòa. Đây là trần best effort, không phải bằng chứng đạt yêu cầu với tỷ lệ 80%.')
        means='; '.join(f"{o['cap_usd']:.2f}: {o['mean_best_cv']:.5f}" for o in row['training_options'])
        reasons.append(f"- **{label}:** {sequence}. {why} Mean best CV theo mức tiền: {means}. Xác nhận độc lập: {row['validation_successes']}/3; usage đã ghi nhận trung bình {row['mean_validation_spend_usd']:.5f} USD, lớn nhất {row['max_validation_spend_usd']:.5f} USD.")
    known=verification['combined_known_usd'];upper=verification['combined_conservative_usd']
    passed=len(verification['passed_quality_groups'])
    interrupted_n=len(verification['retained_infrastructure_interrupted_cases'])
    unknown_n=raw['unknown_attempts']
    ledger=[json.loads(line) for line in (OUT/'ledger.jsonl').read_text().splitlines()]
    unknown_reserved=sum(r['reserved_usd'] for r in ledger if r['status']!='response')
    old=ROOT/'docs/BUDGET_POLICY_20261027_HISTORY.md'
    if not old.exists():
        shutil.copyfile(ROOT/'docs/BUDGET_POLICY.md',old)
    doc=f'''# Trần chi phí theo sáu nhóm yêu cầu

**Chốt 01/11/2026 — phạm vi pilot.** Dùng `gpt-5-mini-2025-08-07`, reasoning low,
registry tám model, tối đa 24 lượt ML và guard API của bản hiệu chỉnh này.
Đây là trần cho **cả phiên**, không phải từng quyết định; tiền thực chi thường thấp hơn trần.

## 1. Bảng trần được chốt

{table}
Trong lưới đã thử, A/B nhận cùng trần cho từng mục tiêu. Chưa có bằng chứng
để gán mức tiền khác nhau chỉ vì metadata; sáu nhóm vẫn được giữ để theo dõi
chất lượng riêng. Không khẳng định phân nhóm metadata đã giúp giảm chi phí.

**{passed}/6 nhóm đạt cả gate hiệu chỉnh và xác nhận.** Nhóm best effort vẫn có
trần vận hành cụ thể; hệ thống phải báo đúng việc chưa đạt mục tiêu và giữ
incumbent thực đo, không tự tăng tiền hoặc gọi kết quả đó là thành công.

A: toàn số, không thiếu, ≤30 feature, lớp thiểu số ≥20%. B: có categorical,
missing, >30 feature hoặc lớp thiểu số <20%. Đây là nhóm đặc tính, không phải
nhãn dễ/khó. Với mục tiêu đạt ngưỡng, p=(target−baseline)/(1−baseline):
nhỏ là 0<p≤0,10, lớn là 0,10<p≤0,40. Ví dụ baseline 0,80 thì mục tiêu 0,82
và 0,88 lần lượt thuộc hai mức. Baseline phải có CV tương thích và được cung cấp.

## 2. Vì sao mỗi nhóm nhận mức tiền đó?

{chr(10).join(reasons)}

Các số được chọn trong lưới 0,12/0,16/0,24 USD đã khảo sát; không khẳng định
đó là mức tối thiểu trên mọi giá trị USD liên tục.

Tiêu chí gốc: chọn mức thấp nhất đạt ≥80% case hiệu chỉnh (5/6), rồi kiểm tra
trên ba case mới (cần 3/3). Nhóm không có mức đạt gate dùng quy tắc best effort
đã ghi trước validation, chỉ từ training. Không chọn lại trần từ kết quả
validation, không thay tiêu chí để làm đẹp bảng.

[Toàn bộ bảng theo case và link log](../artifacts/week7/request_policy_v2/GROUP_EVIDENCE.md) ·
[JSON xác nhận 18 case](../artifacts/week7/request_policy_v2/operating_policy.json) ·
[Kiểm chứng độc lập](../artifacts/week7/request_policy_v2/operating_verification.json).

## 3. Vì sao là sáu nhóm, tham khảo từ đâu?

- **Mục tiêu:** COCO phân biệt đánh giá theo ngân sách cố định và theo điểm đích.
  Ta tách đạt ngưỡng và tìm best trong trần, khảo sát thêm hai mức yêu cầu cải thiện.
  [Hansen và cộng sự, COCO Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/).
- **Dữ liệu:** meta-learning sử dụng số feature, tỷ lệ categorical, missing và
  phân bố lớp để mô tả task. Ta dùng các tín hiệu biết trước để chia A/B.
  [Vanschoren, §3.1/Table 1](https://arxiv.org/html/1810.03548#S3.SS1).
- **Hiệu chỉnh rồi áp dụng:** Auto-sklearn 2.0 đánh giá chính sách offline và
  dùng metadata chọn chính sách cho dataset mới. Ta dùng bảng luật 3×2 nhỏ,
  không triển khai lại selector của họ. [Feurer và cộng sự, JMLR 2022](https://jmlr.org/papers/v23/21-0992.html).

**Không nguồn nào trong số này quy định đúng sáu nhóm hay số USD của ta.**
Cách kết hợp 3×2 và các ngưỡng là thiết kế project; tiền được chọn từ log thực.
[Bản giải thích chi tiết, giới hạn và nguồn](REQUEST_GROUPING_RATIONALE.md).

## 4. Bằng chứng và chi phí của đợt hiệu chỉnh

- Hoàn tất 36 case hiệu chỉnh và đánh giá 18 case xác nhận (gồm {interrupted_n} case
  timeout được giữ trong mẫu số), sáu họ dữ liệu tổng hợp.
  Seed hiệu chỉnh 301/302; xác nhận 901 với số dòng, nhiễu/missing/tỷ lệ lớp
  thay đổi. Không trộn dataset; không dùng test của benchmark chính.
- Audit {raw['verified_sessions']} phiên đóng: {raw['successful_ml']} lượt ML
  thành công và {raw['claims_checked']} claim số liệu đã đối chiếu. Đây không
  thay thế chấm rubric định tính. Bộ tham chiếu tám model gồm 168 lượt ML riêng.
- Tổng API quy đổi usage của đợt request-policy v1+v2: **{known:.6f} USD**;
  tổng bảo thủ gồm dự phòng chưa rõ: **{upper:.6f} USD**, dưới 5 USD đã duyệt.
  Chi phí này gồm gate cũ và phiên bị ngắt, không cộng đợt khảo sát cũ 0,5466 USD.
- Giữ {unknown_n} reservation lỗi chưa rõ tổng {unknown_reserved:.3f} USD và toàn bộ phí đã biết.
  Hai phiên đầu được thay thế; {interrupted_n} phiên validation gián đoạn tiếp theo
  giữ trong mẫu số. Không gọi usage đã biết của chúng là tổng hóa đơn đầy đủ.

Riêng nhóm có case timeout, thống kê usage là phần đã ghi nhận, chưa gồm phí
request không rõ; tổng bảo thủ vẫn giữ đủ reservation.

Giá quy đổi Standard: input 0,25; cached input 0,025; output 2 USD/triệu token,
đối chiếu 31/10/2026 tại [OpenAI pricing](https://developers.openai.com/api/docs/pricing).
Không phải hóa đơn của dịch vụ cung cấp API. Client dự phòng tối đa 0,108 USD
trước mỗi call; vì vậy trần 0,16 cho phép khoảng 0,052 USD đã chi trước khi
không còn đủ dự phòng call kế tiếp. Call cuối có thể đưa thực chi vượt 0,052
nhưng vẫn nằm trong trần 0,16. Không diễn giải dự phòng là tiền task phải tiêu.

**Điều chỉnh thực thi khi xác nhận:** các target còn lại dừng ngay khi đã đạt
ngưỡng sau ít nhất hai ML thành công; tăng timeout transport lên 180 giây,
SDK vẫn không retry. Không đổi prompt, cap hoặc định nghĩa đạt mục tiêu.
Các phiên trước sửa giữ nguyên. Vì vậy không dùng thống kê phí này làm so sánh
thời gian/chi phí có kiểm soát giữa hai chế độ dừng. Hai timeout giữ lại là
thất bại quan sát của hệ thống, không quy hoàn toàn cho model hoặc ngân sách.
[Manifest thay đổi](../artifacts/week7/request_policy_v2/validation_execution_protocol.json).

## 5. Cách áp dụng và giới hạn

[Cấu hình policy](../configs/request_budget_policy.json) và
[hàm `assign_operating_budget`](../scripts/apply_request_budget.py) nhận yêu cầu
+ metadata, trả nhóm, trần, model và trạng thái chất lượng; không chạy thử
Agent để tìm ngân sách. [18 ví dụ định tuyến](../artifacts/week7/request_policy_v2/routing_examples.json).

Phạm vi đo: binary tabular classification, macro-F1, development 800–960 dòng,
2–80 feature, lớp thiểu số khoảng 10,6–50%, missing tối đa khoảng 12,2%.
Các khoảng này chỉ là miền quan sát, không chứng minh mọi tổ hợp trong miền.
Ba case xác nhận/nhóm là bằng chứng pilot, không bảo đảm tỷ lệ thành công trên
mọi dataset. p chỉ được thử tại 0,10 và 0,40; nội suy trong nhóm là giả thuyết.
Yêu cầu ngoài miền, p>0,40, thiếu baseline hoặc ràng buộc chưa hỗ trợ bị từ chối
định tuyến; không tự áp cap. Đổi model/prompt/guard cần đánh giá lại.

Maximize được kiểm tra với best của tám cấu hình tham chiếu −0,01 F1;
không khẳng định đạt optimum. Benchmark chọn model tiếp theo chưa chạy.

[Giao thức đầy đủ](REQUEST_BUDGET_STUDY.md) ·
[Lịch sử quyết định trước khi chốt](BUDGET_POLICY_20261027_HISTORY.md).
'''
    (ROOT/'docs/BUDGET_POLICY.md').write_text(doc)
    report=f'''# 021 — Chốt trần vận hành cho sáu nhóm yêu cầu

**Ngày:** 2026-11-01  
**Liên quan roadmap:** hiệu chỉnh ngân sách trước benchmark tuần 7  
**Trạng thái:** hoàn tất 36 phiên hiệu chỉnh, đánh giá 18 case xác nhận ({interrupted_n} case gián đoạn được giữ trong mẫu số) và kiểm toán; chưa chạy benchmark chính.

## Kết quả chính

{table}
Sáu nhóm dẫn tới hai mức tiền; A/B chưa cho mức trần khác nhau trong lưới đã thử.
Không suy ra mọi yêu cầu có target đều được đáp ứng ở các trần này.

Tổng usage **{known:.6f} USD**, tổng bảo thủ **{upper:.6f} USD**, không vượt 5 USD.
Có {passed}/6 nhóm đạt gate chất lượng; các nhóm khác chỉ được kết luận là trần
best effort đã đo, không phải ngân sách bảo đảm đạt mục tiêu.

## Công việc và quyết định

- Giữ sáu nhóm theo mục tiêu và metadata đã được người dùng duyệt; bổ sung
  căn cứ COCO, meta-learning, Auto-sklearn 2.0 và FLAML, nêu rõ phần tự thiết kế.
- Khôi phục bằng hai phiên thay thế cho lỗi hết số dư và timeout; giữ nguyên phiên cũ,
  checksum và toàn bộ chi phí. {interrupted_n} timeout validation tiếp theo giữ trong mẫu số,
  không loại khỏi mẫu số. Không chạy lại các case chất lượng thấp để chọn điểm đẹp.
- Giữ quy tắc chọn cap đạt ≥80% từ training và kiểm tra validation; bổ sung
  trần vận hành best effort theo yêu cầu cần ngân sách cho đủ sáu nhóm. Quy tắc
  bổ sung ghi sau một phần training nhưng trước validation, không nhận là
  đăng ký từ đầu. Trạng thái gate thất bại được giữ nguyên.

## Đầu ra

- [Bảng trần, lý do từng con số và phạm vi áp dụng](../docs/BUDGET_POLICY.md).
- [Căn cứ phân nhóm từ nghiên cứu](../docs/REQUEST_GROUPING_RATIONALE.md).
- [Policy để định tuyến](../configs/request_budget_policy.json),
  [hàm áp policy](../scripts/apply_request_budget.py),
  [ví dụ định tuyến từ input](../artifacts/week7/request_policy_v2/routing_examples.json).
- [Số liệu từng nhóm/từng case và link log](../artifacts/week7/request_policy_v2/GROUP_EVIDENCE.md).

## Kiểm tra và bằng chứng

- Audit nguồn đóng băng, dữ liệu/fold, ràng buộc cấu hình, raw response với
  config thực thi, bằng chứng số liệu, giá/token/ledger và cả reservation lỗi:
  {raw['verified_sessions']} phiên, {raw['successful_ml']} ML thành công,
  {raw['claims_checked']} claim được đối chiếu.
- Tái tính lựa chọn cap từ training, kiểm tra đủ 18 validation và guard trước
  từng call; định tuyến lại 18 input ra đúng nhóm/cap. Không dùng điểm validation
  để chọn mức mới. [Audit chính sách](../artifacts/week7/request_policy_v2/operating_verification.json).
- Kiểm tra mã tập trung vào phân loại, replay, JSON numeric adapter, thay thế
  phiên hạ tầng, chọn cap và tách best effort khỏi chứng nhận chất lượng.
  [Log kiểm tra](../artifacts/week7/request_policy_v2/final_unit_tests.log).

## Hạn chế và việc chưa làm

- Do lỗi API, tăng timeout lên 180 giây (không retry) và cho các target còn lại
  dừng khi đạt ngưỡng. Giữ phiên cũ; không suy ra chênh lệch chi phí do một yếu
  tố duy nhất. Hai timeout giữ lại làm giảm tỷ lệ thành công quan sát, không
  phải bằng chứng thuần túy về chất lượng LLM.
- Mẫu tổng hợp nhỏ; không suy rộng thành cam kết thành công trên mọi dataset
  thực, không khẳng định sáu nhóm là cách phân loại tối ưu.
- Không đổi model/registry để cứu các target chưa đạt. Chưa có bằng chứng
  rằng chỉ tăng chi phí sẽ giải được chúng. Chưa chấm rubric định tính hoặc
  chạy benchmark so sánh model.

## Bước tiếp theo

Dùng bảng trần hiện hành để thiết kế benchmark tiếp theo trong đúng miền đã
thử, tách riêng tỷ lệ đạt mục tiêu và chất lượng reasoning. Nếu mở rộng sang
miền dữ liệu/model/guard khác, cần hiệu chỉnh hoặc xác nhận bổ sung có phiên bản.
'''
    (ROOT/'reports/021-six-group-budget-ceilings.md').write_text(report)
    index=ROOT/'reports/README.md';s=index.read_text()
    row=f'| 021 | 01/11/2026 | [Trần vận hành sáu nhóm có thực nghiệm](021-six-group-budget-ceilings.md) | 36 hiệu chỉnh + 18 case xác nhận ({interrupted_n} gián đoạn); đủ sáu trần, phân biệt đạt gate và best effort; chưa benchmark |'
    if '| 021 |' not in s:
        lines=s.splitlines();at=next(i for i,l in enumerate(lines) if l.startswith('| 020 |'));lines.insert(at+1,row);s='\n'.join(lines)+'\n'
    index.write_text(s)
    roadmap=ROOT/'ROADMAP.md';s=roadmap.read_text()
    update=f'**Chốt hiệu chỉnh 01/11/2026:** hoàn tất 36 case hiệu chỉnh + đánh giá 18 case xác nhận ({interrupted_n} gián đoạn được giữ trong mẫu số); có trần vận hành cho sáu nhóm và trạng thái chất lượng riêng. Tổng usage '+f'{known:.6f} USD'+', trong giới hạn 5 USD. [Bảng trần](docs/BUDGET_POLICY.md), [báo cáo 021](reports/021-six-group-budget-ceilings.md). Benchmark chính chưa chạy.\n\n'
    marker='**Điều chỉnh sau feedback 27/10/2026:**'
    if '**Chốt hiệu chỉnh 01/11/2026:**' not in s:s=s.replace(marker,update+marker,1)
    s=s.replace('Chưa chốt trần hoặc chạy benchmark chính. [Giao thức]', 'Tại thời điểm đó chưa chốt trần hoặc chạy benchmark chính; kết quả chốt hiện hành ở mục 01/11 phía trên. [Giao thức]')
    roadmap.write_text(s)
    readme=ROOT/'README.md';s=readme.read_text()
    marker='**Hướng hiện hành sau feedback 27/10/2026:**'
    if '**01/11/2026 — trần sáu nhóm:**' not in s:
        s=s.replace(marker,'**01/11/2026 — trần sáu nhóm:** đã hiệu chỉnh và xác nhận; xem [bảng ngân sách và lý do](docs/BUDGET_POLICY.md), [báo cáo 021](reports/021-six-group-budget-ceilings.md). Phân biệt trần vận hành với đạt gate chất lượng; chưa chạy benchmark chính.\n\n'+marker,1)
    s=s.replace('[khuyến nghị trần theo phạm vi yêu cầu](docs/BUDGET_POLICY.md)', '[khuyến nghị cũ theo phạm vi yêu cầu](docs/BUDGET_POLICY_20261027_HISTORY.md)')
    readme.write_text(s)
    history_report=ROOT/'reports/019-diverse-budget-calibration.md'
    s=history_report.read_text().replace('../docs/BUDGET_POLICY.md#','../docs/BUDGET_POLICY_20261027_HISTORY.md#');history_report.write_text(s)
    protocol=ROOT/'docs/REQUEST_BUDGET_STUDY.md'
    s=protocol.read_text().replace('Mức 0,12 có mốc tham khảo nghiên cứu ở [BUDGET_POLICY](BUDGET_POLICY.md)', 'Mức 0,12 có mốc tham khảo nghiên cứu ở [lịch sử lựa chọn lưới](BUDGET_POLICY_20261027_HISTORY.md)')
    protocol.write_text(s)
    print('Published docs/BUDGET_POLICY.md, reports/021-six-group-budget-ceilings.md and configs/request_budget_policy.json')

if __name__=='__main__':main()
