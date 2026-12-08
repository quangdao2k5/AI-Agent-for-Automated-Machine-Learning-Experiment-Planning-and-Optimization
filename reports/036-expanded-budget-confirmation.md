# 036 — Hiệu chỉnh mở rộng và xác nhận lại trần Maximize

**Ngày hoàn tất:** 2026-11-16  
**Trạng thái:** hoàn tất xác định lại sáu trần trong phạm vi pilot; policy v2 đã lưu cho các lượt chạy tiếp theo. Benchmark cũ vẫn thuộc v1.

> **Cập nhật tiếp theo 16/11:** đã hoàn tất benchmark chọn LLM theo v2, xem [báo cáo 037](037-llm-selection-under-budget-v2.md). Chi phí ở báo cáo 036 là số tại thời điểm chốt trần.

## Kết quả chính

Đã chốt bộ trần v2 bên dưới. Hai nhóm Maximize đạt 2/2 case mới mỗi nhóm; bốn nhóm Target giữ kết quả hồi cứu: cả sáu target từng đạt vẫn đạt. Không mô tả bốn nhóm Target là vừa được xác nhận trên dữ liệu mới.

| Nhóm | Trần v2 cho cả phiên (USD) | Bằng chứng |
| --- | ---: | --- |
| Target thấp hơn — A | **0,021** | Giữ 2/2 target cũ |
| Target cao hơn — A | **0,071** | Giữ 2/2 target cũ |
| Target thấp hơn — B | **0,041** | Giữ 1/1 target cũ |
| Target cao hơn — B | **0,022** | Giữ 1 target cũ; case còn lại vốn chưa đạt |
| Maximize — A | **0,089** | 2/2 case xác nhận mới giữ ≥95% gain |
| Maximize — B | **0,104** | 2/2 case xác nhận mới giữ ≥95% gain |

[Cấu hình đã khóa](../configs/grounded_cost_policy_v2.json), [kết quả xác nhận chi tiết](../artifacts/week7/budget_policy_v2_confirmation/confirmation.json). Đây là trần vận hành được chọn bằng thực nghiệm nhỏ, không phải bảo đảm tối ưu toàn cục hoặc thành công trên mọi yêu cầu.

## Công việc và quyết định

Giữ nguyên sáu nhóm và model GPT-5 mini snapshot 2025-08-07, reasoning low, tối đa output 4.000 token. Không thay tiêu chí chất lượng sau khi xem kết quả mới.

Để mở rộng hiệu chỉnh mà không chạy lại dữ liệu đã có, chuyển rõ các quỹ đạo từng là xác nhận ở báo cáo 035 sang tập phát triển. Có 7 quỹ đạo Maximize A và 4 quỹ đạo Maximize B đủ mốc chất lượng. APS chưa đủ 24 kết quả không được giả định là quỹ đạo hoàn chỉnh. Tập này chỉ dùng để hiệu chỉnh, không còn là bằng chứng xác nhận độc lập.

Tính trần bằng mức nhỏ nhất cho phép thực thi đến mốc giữ 95% phần cải thiện quan sát, xét reservation theo request thực tế, rồi làm tròn lên 0,001 USD. Không cộng một khoản request cố định vào chi phí lớn nhất.

Hai ứng viên khóa trước khi chạy mới: **Maximize A 0,089 USD; Maximize B 0,104 USD**. Mức B chịu ảnh hưởng của 0,019998 USD giữ cho hai call QSAR chưa rõ usage. Đây là khoản của sự cố đã xảy ra, không phải chi phí usage đã biết và không phải allowance giả định áp cho mọi call. Không che khoản này trong nhãn “chi phí thực đo”. Các khoản này cũng vẫn được tính đúng một lần trong tổng ngân sách nghiên cứu.

## Thiết kế xác nhận mới

| Dataset | OpenML ID | Seed | Nhóm |
| --- | ---: | ---: | --- |
| EEG Eye State | 1471 | 731 | A |
| EEG Eye State | 1471 | 991 | A |
| Gina Agnostic | 1038 | 731 | B |
| Ozone Level 8hr | 1487 | 991 | B |

Chưa có session Agent trên ba dataset này trước khi khóa kế hoạch. Dữ liệu ARFF và metadata đã lưu được kiểm tra checksum OpenML. Không tự tạo nhãn hoặc target: đây là các yêu cầu Maximize; LR được đo trên đúng split/fold/seed trước khi Agent chạy. Giữ split test riêng và không mở test để chọn trần.

EEG và Ozone có nguồn gốc chuỗi thời gian. Giao thức hiện tại là tabular CV với split ngẫu nhiên và nhóm hàng trùng như các case trước, **không đánh giá dự báo tương lai theo thời gian**. Hai seed EEG cũng không phải hai dataset độc lập.

Thu đủ quỹ đạo 24 kết quả bằng hạn mức thu thập tối đa 0,20 USD/case, 0,80 USD cả đợt. Đây là hạn mức thí nghiệm, không phải trần cấp cho người dùng. Sau đó replay guard theo trần ứng viên đã khóa và so chất lượng prefix với toàn phiên. Phân biệt đây với benchmark mới chạy live dưới trần thấp.

Tiêu chí khóa trước: ít nhất 80% case đánh giá được trong **mỗi** nhóm giữ ≥95% phần cải thiện. Với hai case/nhóm, cần 2/2. Case hoàn tất không cải thiện LR được báo riêng là giữ baseline; không chạy lại để ép gain. Nếu xác nhận không đạt, không nâng trần dựa vào chính kết quả này rồi gọi là xác nhận độc lập.

## Căn cứ và giới hạn

Cách đối chiếu chi phí tại mốc chất lượng và chất lượng dưới ngân sách tham khảo [COCO Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/). Sáu nhóm, mức 95% gain, quy tắc lấy mức đủ cho tập hiệu chỉnh và tiêu chí 80% là **lựa chọn thiết kế của dự án**, không phải con số một bài báo đã chứng minh cho hệ thống này.

Đây là xác nhận nhỏ: bốn case trên ba dataset. Dù đạt 2/2 cũng không có nghĩa xác suất thành công trên người dùng mới là 100% hoặc 80%.

## Đầu ra và kiểm tra

- [Kế hoạch khóa trước khi chạy](../artifacts/week7/budget_policy_v2_confirmation/plan.json).
- [Preflight và metadata](../artifacts/week7/budget_policy_v2_confirmation/preflight.json).
- [Runner](../scripts/finalize_budget_policy_v2.py), [script đánh giá trần đã khóa](../scripts/report_budget_policy_v2.py).
- 15 test guard và runtime đạt trước khi gọi API. Tổng ngân sách trước đợt: 3,81184930/5 USD; hạn mức mới giữ tổng không quá số đã duyệt.

## Kết quả xác nhận

| Case | LR khởi tạo | Best đủ 24 lượt | Best dưới trần đã khóa | Phần cải thiện giữ được |
| --- | ---: | ---: | ---: | ---: |
| EEG, seed 731 | 0.576441 | 0.947219 | 0.934277 | 96.51% |
| EEG, seed 991 | 0.581466 | 0.938750 | 0.938750 | 100.00% |
| Gina, seed 731 | 0.826444 | 0.953491 | 0.953491 | 100.00% |
| Ozone, seed 991 | 0.671829 | 0.721339 | 0.721339 | 100.00% |

Cả bốn case đủ **24/24 kết quả ML thành công**: tổng 96 kết quả gồm 4 LR khởi tạo và 92 experiment do LLM đề xuất. Hai nhóm đều đạt điều kiện 2/2; không đổi trần sau khi xem các kết quả này. Cả bốn đều có gain dương, không cần quy đổi trường hợp baseline không cải thiện thành thành công giả.

Đây là phép đối chiếu prefix theo guard trên quỹ đạo mới chạy live đủ 24 lượt, không phải bốn phiên mới thực thi với cap nhỏ ngay từ đầu. Input của Agent dùng ngân sách lượt ML; trần USD do client kiểm soát. Kết luận là các prefix quan sát đáp ứng tiêu chí, không phải bảo đảm LLM sẽ luôn sinh lại đúng quỹ đạo đó.

### Sự cố và kiểm tra

EEG seed 991 bị `APITimeoutError → ReadTimeout` sau 21 kết quả. Nhánh recovery giữ nguyên byte của 21 kết quả, giữ reservation request lỗi trong ledger cũ và tăng timeout chờ phản hồi từ 180 lên 300 giây. Không thay model, fold, prompt, output limit, sáu cap hoặc tiêu chí đánh giá. Ba lượt còn lại và hai case B đều hoàn tất. Không khẳng định đã loại bỏ nguyên nhân gốc của lỗi dịch vụ.

Script đánh giá kiểm tra hash kế hoạch, mã nguồn, dữ liệu; checksum kết quả đã commit; cấu hình được ràng buộc với quyết định; prefix khôi phục; và reservation tính lại khớp ledger. Không có `budget_anomaly` trên các response. Không đọc hoặc đánh giá test để chọn trần.

### Chi phí

- Đợt xác nhận mới: **0,40107550 USD theo usage**, **0,41293475 USD tính vào ngân sách**.
- Trong đó giữ **0,01013125 USD** cho call chưa rõ usage; chênh lệch còn lại là phần không giảm theo cache.
- Tổng nghiên cứu: **4,22478405/5 USD**, còn **0,77521595 USD**. Không tự tăng ngân sách.

## Cách sử dụng và giới hạn

Dùng [policy v2](../configs/grounded_cost_policy_v2.json) để lấy `groups[group].cap_usd` sau khi phân nhóm bằng partition hiện hành; truyền vào `case_cap` của client v2. Model, giá, output limit và profile tokenizer phải phù hợp cấu hình đã lưu. Không đưa cap mới vào client cũ còn giữ cố định 0,022548 USD/request.

Bộ xác nhận nhỏ chỉ có ba dataset, hai seed EEG có tương quan; chưa đủ để ước lượng xác suất thành công trên toàn bộ yêu cầu thực tế. Input token là ước lượng local đã đối chiếu usage, không phải số đếm được nhà cung cấp bảo đảm tuyệt đối. Guard dừng khi thiếu ngân sách ước lượng hoặc có bất thường, không hoàn tác tiền một request đã gửi.

Phần xác định lại trần **đã hoàn tất trong phạm vi pilot**. Bước tiếp theo là áp v2 khi đánh giá/chọn model và chạy thí nghiệm tiếp theo; không gắn kết quả benchmark v1 đã có thành kết quả của v2. Không cần chạy lại phiên hoàn tất chỉ vì LR vẫn tốt nhất.

