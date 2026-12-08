"""Publish the final pilot report only from completed, audited conclusions."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'artifacts/week7/grounded_budget_final_v3'
NAME='028-grounded-budget-ceilings.md'

def main():
 r=json.loads((BASE/'conclusions.json').read_text())
 if r['status']!='pilot_operating_caps_finalized_and_heldout_evaluated':raise ValueError('Not finalized')
 rows=[]
 for g in r['groups']:
  outcome=f"{g['validation_targets_met']}/{g['validation_n']} đạt ngưỡng" if g['group'].startswith('target') else f"{g['validation_improved']}/{g['validation_n']} tăng điểm so với LR"
  rows.append(f"| {g['label']} | **{g['cap_usd']:.2f} USD** | {g['basis_max_upper_usd']:.8f} USD | {outcome} |")
 table='\n'.join(['| Nhóm yêu cầu | Trần API/phiên | Căn cứ chi phí bảo thủ | Xác nhận trên dataset riêng |','| --- | ---: | ---: | --- |',*rows])
 budget=f"Tổng đợt mới: **{r['study_known_usd']:.8f} USD theo usage đã biết / {r['study_conservative_usd']:.8f} USD bảo thủ**, còn **{r['study_remaining_usd']:.8f} USD** trong hạn mức 5 USD. Có **{r['unknown_api_attempts']} request lỗi kết nối/timeout chưa rõ usage**, đã giữ toàn bộ reservation, không tính như miễn phí. Đây là quy đổi theo bảng giá khóa, không phải đối soát hóa đơn nhà cung cấp."
 results=f"Xác nhận: **{r['validation_target_hits']}/{r['validation_target_n']} target đạt**, **{r['validation_maximize_improved']}/{r['validation_maximize_n']} maximize cải thiện LR**; **13/13 trường hợp nằm trong trần** (QSAR bị API timeout sau 18 kết quả, giữ trong mẫu; không đủ dự phòng để gọi tiếp). Có **{r['validation_successful_ml_runs']}/{r['validation_new_ml_runs']} lượt train mới thành công**. Trần vận hành đã chốt; các tỷ lệ này mô tả chất lượng quan sát, không bảo đảm thành công cho mọi yêu cầu mới."
 definition='A: dữ liệu numeric không thiếu, tối đa 30 feature, lớp thiểu số ít nhất 20%. B: vẫn numeric nhưng có thiếu, nhiều hơn 30 feature hoặc lớp thiểu số dưới 20%. Khoảng cải thiện thấp/cao phân theo `(target − LR)/(1 − LR)`, với điểm chia đã khóa riêng từng profile. Không dùng nhãn nhóm để mặc định nhóm nào đắt hơn.'
 method='Trần = làm tròn lên cent của **chi phí căn cứ lớn nhất trong nhóm + 0,022548 USD dự phòng một request**. Với target, căn cứ là phí tới lần đầu đạt. Với maximize hoàn tất, căn cứ là phí lần đầu giữ 95% phần cải thiện của cả quỹ đạo. Riêng MAGIC maximize gián đoạn sau 21 kết quả: dùng toàn bộ chi phí bảo thủ của phiên, gồm reservation timeout, không coi đó là quỹ đạo 24 kết quả hoàn chỉnh. Vì vậy trần maximize A bị ảnh hưởng bởi chi phí dự phòng hạ tầng; không kết luận A khó hơn B từ mức tiền này.'
 failure_notes=[]
 for case in r['validation']:
  if case['objective']!='reach_target' or case['target_met']:continue
  cap=next(g['cap_usd'] for g in r['groups'] if g['group']==case['group'])
  failure_notes.append(f"- `{case['case_id']}`: best {case['best_cv']:.6f}, target {case['target_cv']:.6f}; phí bảo thủ {case['upper_usd']:.8f} USD / trần {cap:.2f} USD. Còn {cap-case['upper_usd']:.8f} USD, không đủ reservation 0,022548 USD cho call kế tiếp. {case['successful_ml_runs']}/{case['new_ml_runs']} lượt train mới thành công. Không kết luận target bất khả thi hoặc tăng tiền chắc chắn giải quyết được.")
 failures='\n'.join(failure_notes) or 'Không có phiên target xác nhận chưa đạt.'
 report=f'''# 028 — Chốt trần ngân sách cho bộ case có witness

**Ngày:** 2026-11-13  
**Liên quan roadmap:** tuần 7 — ngân sách trước benchmark  
**Trạng thái:** hoàn thành policy vận hành sáu nhóm và phép kiểm tra held-out của pilot; chưa benchmark chính

## Kết quả chính

{table}

{results}

{budget}

{definition}

## Công việc và quyết định

- Giữ Agent v4, GPT-5 mini snapshot, reasoning low, tám model ML và target có cấu hình chứng minh trên cùng dữ liệu/fold/metric. Không gửi witness cho Agent.
- Có **18 case hiệu chỉnh trên năm dataset**, ba case mỗi nhóm; **13 case xác nhận trên sáu dataset khác**. Một phiên hiệu chỉnh bị gián đoạn, được giữ trong mẫu và chi phí. Không gọi 31 case này là toàn bộ bộ 64 yêu cầu.
- Khóa policy trước mọi lần gọi Agent phía xác nhận; không sửa prompt/model/trần từ kết quả xác nhận. Ba nhóm target hiệu chỉnh chỉ có một dataset; seed và target khác nhau không biến thành dataset độc lập.
- Ngày 05/11, đợt bổ sung có tám target đạt và MAGIC maximize bị API timeout. Ngày 08/11 tiếp tục ba maximize còn lại trong ledger mới, không chạy lại các phiên cũ; tăng thời gian chờ API lên 180 giây, vẫn tắt retry HTTP tự động của SDK (retry đề xuất bị validator từ chối vẫn theo giới hạn đã khóa). Sau lỗi kết nối ở request đầu Breast-w, kiểm tra kết nối không sinh completion thành công rồi mở phiên Breast-w mới từ baseline; chưa có train mới ở phiên bị lỗi, chi phí không rõ vẫn giữ đủ reservation. Chi phí lỗi validator ở các giai đoạn trước cũng giữ nguyên trong tổng.

{method}

Đây là quy tắc vận hành có số đo làm căn cứ, không phải ước lượng đảm bảo một xác suất thành công thống kê. Tiêu chí 95%, giới hạn request và làm tròn là lựa chọn kỹ thuật được ghi rõ; không gán cho bài báo bên ngoài.

## Kiểm tra và bằng chứng

- **57 test liên quan đã chạy lại và đạt**; [log kiểm tra](../artifacts/week7/grounded_budget_final_tail/tests_final.log). Sửa test fixture để không tranh khóa ledger thật với phiên đang chạy; không thay runner/Agent đã khóa. Kiểm tra chặn trước transport, nguồn cũ bất biến, tiền dự phòng không bị bỏ, phân vai trò và định tuyến các case.
- [Đối soát cuối](../artifacts/week7/grounded_budget_final_v3/verification.json) kiểm tra source archive, hash policy, ledger và liên kết. Audit tái dựng **361 bản ghi đề xuất** (gồm hai lần bị chặn trước transport), kiểm tra **1.304 claim số liệu** và đối chiếu cấu hình với phản hồi thực tế. Chi tiết số quyết định/claim, lỗi ML và từng phiên ở [kết quả thực nghiệm](../artifacts/week7/grounded_budget_final_v3/RESULTS.md) và [kết luận JSON](../artifacts/week7/grounded_budget_final_v3/conclusions.json).
- Không có call tiếp sau khi đạt target; cost mỗi phiên xác nhận không vượt policy. Kiểm tra numeric/ID/schema không chứng minh toàn bộ văn bản reasoning đúng.
- Ba request không có usage (MAGIC, Breast-w và QSAR) giữ tổng reservation 0,067644 USD; không tự suy luận đã trả 0 USD, không lặp lại cùng request để làm đẹp kết quả. Dùng [quy tắc phương pháp](../docs/GROUNDED_CAP_METHOD.md) để phân biệt số đo, lựa chọn thiết kế và phần chưa quan sát.

## Phiên target chưa đạt trong trần

{failures}

## Căn cứ nghiên cứu

[COCO](https://numbbo.github.io/coco-doc/perf-assessment/) phân biệt chi phí tới target với chất lượng dưới ngân sách, có cách trình bày các phiên chưa đạt. [Auto-sklearn 2.0](https://jmlr.org/papers/v23/21-0992.html) nghiên cứu cách lựa chọn/vận hành AutoML và phân bổ tài nguyên. Đây là căn cứ phương pháp, **không nguồn nào công bố đúng sáu nhóm hoặc mức USD của project**. Phép chia cụ thể và cách fit hai điểm chia nằm trong [phân nhóm](../docs/GROUNDED_CASE_GROUPS.md).

## Đầu ra

- [Policy hiện hành](../configs/grounded_cost_policy_v1.json), [bảng trần ngắn](../docs/BUDGET_POLICY.md), [kế hoạch và ID case](../configs/grounded_budget_completion_v3.json).
- [Runner có chặn trần](../scripts/finalize_grounded_budget_v3.py), [định tuyến yêu cầu](../scripts/resolve_grounded_budget.py), [tổng hợp kết quả](../scripts/report_grounded_caps_v3.py).
- [Ledger hiệu chỉnh tiếp nối](../artifacts/week7/grounded_budget_final_v3/calibration/ledger.jsonl), [ledger xác nhận](../artifacts/week7/grounded_budget_final_v3/validation/ledger.jsonl), source archive/live contract tương ứng.
- `configs/grounded_partition_v1.json` là snapshot phân nhóm cũ, giữ nguyên các trường cap `null` để bảo toàn hash. Trần hiện hành nằm ở policy riêng, không đọc cap từ snapshot này.

## Hạn chế và việc chưa làm

- Mẫu nhỏ, chọn theo độ phủ và dữ liệu có reference thực thi được, không đại diện ngẫu nhiên cho mọi bài toán. Policy chỉ áp dụng phạm vi numeric binary classification, phiên bản Agent/model/registry/giá đã khóa.
- Phần maximize xác nhận đo gain trong trần; chưa chạy đối chứng dài hơn trên cùng phiên để xác nhận giữ 95% lợi ích ngoài mẫu. Không khẳng định tối ưu toàn cục hoặc kết quả test giữ riêng.
- API cap được client thực thi; Agent vẫn nhận tối đa 24 kết quả trong context, chưa có chiến lược reasoning mới theo USD. Chi phí CPU/baseline/witness không gộp thành phí API của yêu cầu mới.
- Phiên target không đạt được giữ nguyên trong tỷ lệ. Kết quả đó không chứng minh target bất khả thi; có witness, nhưng Agent có thể không tìm thấy trong giới hạn.

QSAR xác nhận bị API timeout sau 18 kết quả. Tổng phí bảo thủ 0,09571550 USD / trần 0,10 USD; còn 0,00428450 USD, không đủ reservation 0,022548 USD để gọi thêm. Giữ trạng thái gián đoạn và phí chưa rõ, không chạy lại hoặc tăng trần. Phiên APS maximize cuối chạy riêng trong [ledger tiếp nối](../artifacts/week7/grounded_budget_final_tail/validation/ledger.jsonl).

## Bước tiếp theo

Dùng sáu trần đã khóa để thiết kế benchmark lựa chọn LLM/phương pháp. So sánh chất lượng đạt mục tiêu, reasoning, lỗi và chi phí thực; nếu đổi Agent/model/prompt thì ghi phiên bản mới, không tuyên bố chất lượng của model mới đã được policy hiện tại xác nhận. Không tự mở benchmark trong đầu việc này.
'''
 (ROOT/'reports'/NAME).write_text(report)
 old=ROOT/'docs/BUDGET_POLICY.md';archive=ROOT/'docs/BUDGET_POLICY_HISTORY_20261105.md'
 if not archive.exists():archive.write_bytes(old.read_bytes())
 old.write_text(f'''# Trần API hiện hành — bộ case có witness

**Tổng kết ngày 13/11/2026, phạm vi pilot.** Đã khóa trần trước khi chạy 13 case xác nhận trên sáu dataset riêng. Đây là trần vận hành theo giá/model đã khóa, không phải cam kết luôn đạt target.

{table}

{results}

{definition}

## Vì sao ra các số tiền này?

{method}

Dùng giá không cache để fit trần; phí usage có cache báo riêng. Một request chỉ được gửi khi còn đủ reservation trong trần phiên, giai đoạn và tổng đợt. Vì vậy có thể dừng trước khi tiêu hết tiền. Target đạt thì dừng ngay; retry/lỗi vẫn tính phí.

## Bằng chứng và cách dùng

- [Từng case, điểm, phí và quỹ đạo](../artifacts/week7/grounded_budget_final_v3/RESULTS.md).
- [Policy máy đọc được](../configs/grounded_cost_policy_v1.json) và [báo cáo 028](../reports/{NAME}).
- [Phép chia sáu nhóm](GROUNDED_CASE_GROUPS.md), [quy tắc chọn trần và nguồn nghiên cứu](GROUNDED_CAP_METHOD.md).
- `scripts/resolve_grounded_budget.py` nhận JSON gồm `request` và `metadata`, phân nhóm rồi trả trần. Router không tự chứng minh target khả thi; evaluator của bộ thực nghiệm kiểm tra witness riêng. Agent không nhận witness.
- Registry/prompt/model/giá thay đổi phải đo lại. Không áp cho categorical hoặc tự coi đây là trần đảm bảo thành công ngoài phạm vi pilot.

{budget}

Snapshot phân nhóm giữ nguyên `cap=null` để truy vết; dùng `configs/grounded_cost_policy_v1.json` cho trần hiện hành. [Các quyết định và số liệu lịch sử](BUDGET_POLICY_HISTORY_20261105.md) giữ nguyên, không áp policy target tổng hợp cũ cho bộ case mới.
''')
 p=ROOT/'reports/README.md';s=p.read_text();line=f'| 028 | 13/11/2026 | [Chốt trần bộ case có witness]({NAME}) | 18 hiệu chỉnh, 13 xác nhận; sáu trần vận hành và số liệu chất lượng riêng |'
 if line not in s:
  pos=s.find('\n| 027');end=s.find('\n',pos+1);s=s[:end]+ '\n'+line+s[end:] if pos>=0 else s+'\n'+line+'\n'
 p.write_text(s)
 p=ROOT/'ROADMAP.md';s=p.read_text().replace('- [ ] Hiệu chỉnh và xác nhận ngân sách cho bộ task mới trước benchmark.',f'- [x] Chốt sáu trần vận hành cho bộ task có witness: 18 case hiệu chỉnh (một gián đoạn), 13 xác nhận trên dataset riêng; chất lượng và giới hạn báo riêng. [Báo cáo 028](reports/{NAME}), 13/11/2026. Chưa chạy benchmark chính.')
 p.write_text(s)
 updates={'README.md':f'**13/11/2026 — hoàn thành chốt trần pilot:** sáu trần API đã khóa và kiểm tra trên 13 case thuộc sáu dataset riêng; {r["validation_target_hits"]}/7 target đạt, {r["validation_maximize_improved"]}/6 maximize cải thiện. Tổng bảo thủ đợt mới {r["study_conservative_usd"]:.8f} USD / 5 USD. [Bảng trần](docs/BUDGET_POLICY.md), [báo cáo 028](reports/{NAME}). Các mốc bên dưới là lịch sử; benchmark chính chưa chạy.',
 'docs/GROUNDED_CASE_GROUPS.md':f'**13/11/2026 — đã chốt trần vận hành:** giữ nguyên phân nhóm, policy USD hiện hành ở [grounded_cost_policy_v1.json](../configs/grounded_cost_policy_v1.json); xem [bảng trần và xác nhận](BUDGET_POLICY.md). Các mô tả “chưa gán trần” phía dưới phản ánh mốc khóa phân nhóm 05/11, không phải trạng thái hiện tại.',
 'docs/GROUNDED_BUDGET_STUDY.md':f'**13/11/2026 — hoàn thành pilot ngân sách:** 18 case hiệu chỉnh (một quỹ đạo bị gián đoạn), 13 xác nhận, sáu trần vận hành; [kết luận](BUDGET_POLICY.md), [báo cáo 028](../reports/{NAME}). Không đổi trần theo kết quả xác nhận. Phần dưới giữ lịch sử các giai đoạn.',
 'docs/COST_OPTIMIZATION.md':f'**13/11/2026 — trần hiện hành đã chốt:** xem [bảng sáu trần](BUDGET_POLICY.md) và [báo cáo 028](../reports/{NAME}); tổng bảo thủ đợt mới {r["study_conservative_usd"]:.8f} USD. Các số liệu phía dưới là lịch sử theo phiên bản.'}
 for name,text in updates.items():
  p=ROOT/name;s=p.read_text();first,rest=s.split('\n',1)
  if text not in s:p.write_text(first+'\n\n'+text+'\n'+rest)
 print('Published report 028 and current policy documentation; weekly report unchanged')

if __name__=='__main__':main()
