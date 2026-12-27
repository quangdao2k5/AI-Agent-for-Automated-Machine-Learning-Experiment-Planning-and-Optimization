# Kết quả so sánh năm phương pháp

**17/12/2026 · [Năm phương pháp trên ba bộ của ML Studio](../reports/102-targets-and-five-methods.md).** Macro-F1 trung bình trên tập kiểm tra với seed 42 của ML Studio từng lượt đạt 0,82732, theo luật 0,81842, Agent theo nhóm 0,81760, Random Search 0,80900 và Optuna TPE 0,80626. ML Studio dẫn đầu trên PC4 và Taiwanese Bankruptcy. Random Search dẫn đầu trên Pumpkin Seeds. [Bảng kết quả](../reports/evidence/102-results.csv)

[Tổng kết ngày 12/12](../reports/088-project-handoff.md) · [Đối chiếu 108 quyết định](../reports/086-review-studio-079.md) · [Phiên web thật và mô hình tải về](../reports/087-studio-release.md)

**15/12/2026 · Thay đổi trên web.** [Studio mặc định kiểm chứng từng lượt](../reports/094-studio-default.md). [Đối chứng ba bộ dữ liệu](../reports/093-studio-three-datasets.md) dùng 079 và một luật chọn thay đổi làm mốc. Các bảng năm và sáu phương pháp dưới đây giữ kết quả của đúng phiên bản đã chạy.

**12/12/2026 · 36 ca, thêm 079 làm mốc so trực tiếp.** Stacking có feedback 0,95074, 079 và theo luật 0,95016, Optuna TPE 0,94984, stacking ẩn feedback 0,94808, Random Search 0,94770. Điểm là macro-F1 test trung bình trên 12 bài toán mới, cả ba nhánh GPT dùng GPT‑5.4 nano low. Tách riêng tám bộ PMLB, 079 đạt 0,96381 và stacking có feedback đạt 0,96062. Ở mốc này, dự án giữ 079. [Báo cáo 085](../reports/085-feedback-and-stacking.md) · [Kết quả từng bộ](../artifacts/feedback_stack_validation/study_summary.json)

**09/12/2026.** Trên ba bộ dữ liệu mới, 45 phiên dùng cùng quy tắc chọn ngưỡng CV. GPT có feedback đạt macro-F1 test 0,7912, bằng phương pháp theo luật và thấp hơn nhánh ẩn feedback 0,00535. [Bảng mới và phân tích từng ca](../reports/079-five-methods-studio-holdout.md) · [Giao thức đã khóa](STUDIO_FIVE_METHODS.md)

**Thử sửa sau benchmark.** Trên ba bộ phát triển khác, cho hai nhánh cùng quyền chọn trực tiếp tám cấu hình mỗi nhóm. GPT có feedback tăng 0,00043 macro-F1 so với GPT ẩn feedback và vượt ở 1/3 bộ. Bản thử dừng trước bước xác nhận độc lập theo tiêu chí đã khóa. [Đối chứng và chẩn đoán 080](../reports/080-direct-feedback-development.md)

**10/12/2026.** Khi chia sẻ 16 lượt đầu và cho mỗi nhánh sửa tối đa hai lượt cuối, GPT có feedback đưa vào cấu hình tốt hơn cấu hình bị thay ở 10/15 lần. Chênh lệch điểm cuối trên validation là −0,00106 so với nhánh ẩn. [Kết quả và nguyên nhân 081](../reports/081-matched-feedback-plan-revision.md)

**Đối chứng hai nhánh mới, 10/12/2026.** Phiên bản 082 đạt 0,79565 có feedback và 0,79043 ẩn feedback trên ba bộ UCI khác. Cả hai nhánh được đề cử một cấu hình vào vòng cuối. Đây là phép so sánh hai nhánh, bảng năm phương pháp thuộc phiên bản 079. [Bảng điểm và lý do](../reports/082-feedback-nominated-finalist.md)

**Quyết định giữ 079 trong Studio.** Khi cả hai bản đều có feedback và dùng cùng chín tập test, 079 đạt 0,81854 macro-F1, 082 đạt 0,79565. [Đối chứng trực tiếp](../reports/083-studio-079-vs-082.md)

## Các đợt đánh giá trước

> **04/12 — đối chứng hai nhánh sau 24 lượt:** Runner mới gắn bước chọn ngưỡng và chạy 18 phiên trên ba nguồn UCI mới. Macro-F1 test có feedback 0,834095, ẩn feedback 0,755722. Báo cáo trình bày thêm các phép đối chiếu dùng chung quy tắc ngưỡng. [Báo cáo 070](../reports/070-feedback-full-session-validation.md)

> **21/11 — probe lựa chọn action v9:** 24 quyết định đều hợp lệ; feedback cải thiện incumbent 3/12 lần nhưng mức tăng trung bình thấp hơn nhánh mù. Chưa mở rộng hoặc thay bảng benchmark. Xem [báo cáo 052](../reports/052-structured-action-selection-results.md). Đây là kiểm tra một bước trên development, không so trực tiếp với các điểm cả phiên bên dưới.

> **Kết quả mới 19/11 — đã hoàn tất kiểm chứng development sau sửa:** 63 phiên và 72 CV kiểm tra. Có feedback **0,669681**, không feedback **0,672038**, Random **0,670002**, TPE **0,665779**, theo luật **0,669047**, LR **0,585836**. Chưa chứng minh lợi ích feedback; đây không phải điểm test mới. Xem [báo cáo 047 và nguyên nhân cần sửa tiếp](../reports/047-expanded-feedback-quality-results.md). Các bảng test lịch sử bên dưới giữ nguyên.


> **Kết quả mới 18/11 — đối chứng feedback trên dữ liệu mới:** đã hoàn tất 63 phiên và 72 kết quả test, gồm LR khởi tạo. Macro-F1 trung bình: có feedback **0,642065**, không feedback **0,652790**, Random **0,655086**, TPE **0,666168**. Chưa đạt mục tiêu chất lượng; 13/18 phiên có feedback dừng sớm vì đầu ra bị từ chối. Xem [báo cáo 044 và bảng đầy đủ](../reports/044-independent-feedback-benchmark-results.md). Dữ liệu mới là Haberman/PC1/Climate; bảng KC2/Blood/QSAR bên dưới là benchmark cũ, giữ nguyên để truy vết.

> **Thử nghiệm cải tiến 17/11:** Agent v5 cải thiện Blood, kết quả các ca khác còn hỗn hợp. Xem [bảng riêng](AGENT_V5_EXPERIMENT.md); bảng benchmark v2 dưới đây giữ nguyên, không trộn phiên bản.

> **Chẩn đoán chất lượng 17/11:** bước xác nhận ứng viên trên development giúp v5 cải thiện thêm trên dữ liệu đã xem. [Kết quả riêng](QUALITY_CONFIRMATION_EXPERIMENT.md); có thêm ngân sách ML, chưa thay bảng chính.

**Cập nhật 16/11/2026:** đã hoàn tất đối chiếu và bổ sung ma trận 45 phiên: 3 dataset × 3 seed × 5 phương pháp. LLM là **GPT-5 mini low**; đây là phần đánh giá hệ thống sau [benchmark chọn model](LLM_SELECTION_BENCHMARK.md).

Các phiên đều là **maximize**, tối đa 24 kết quả ML tính cả LR khởi tạo, cùng split/fold/registry. Trần API: KC2 và Blood Transfusion **0,089 USD/phiên**, QSAR **0,104 USD/phiên**. Baseline không gọi API vẫn có cùng giới hạn ML. Trần là giới hạn, không phải cam kết luôn đủ 24 lượt.

## 1. Kết quả test

Macro-F1 trung bình ba seed:

| Phương pháp | KC2 | Blood Transfusion | QSAR |
| --- | ---: | ---: | ---: |
| Random Search | 0,644529 | 0,610456 | 0,846874 |
| Optuna TPE | 0,698302 | 0,619320 | 0,835801 |
| Theo luật | 0,663978 | 0,590957 | 0,859808 |
| LLM có feedback | 0,691827 | 0,557601 | 0,849917 |
| LLM không feedback | 0,678844 | 0,629642 | 0,839252 |

Agent có feedback kém TPE trung bình **0,018026** trên test (thắng/hòa/thua: **3/1/5**), kém bản không feedback **0,016131** (**4/1/4**). Chưa có bằng chứng Agent hoặc feedback cải thiện test tổng thể.

So với bảng v1, điểm Agent trên Blood Transfusion từ 0,571557 xuống **0,557601** do giới hạn mới làm đổi incumbent ở seed 137; QSAR từ 0,843593 lên **0,849917** sau phần chạy thêm. KC2 và bốn phương pháp còn lại giữ nguyên test score. Đây là kết quả quan sát, không suy ra ngân sách lớn luôn tốt hơn.

[Bảng mean/std, từng seed và liên kết kết quả thật](../artifacts/main_benchmark_v2/RESULTS.md).

## 2. Tận dụng và chạy bổ sung thế nào?

- Giữ nguyên 27 phiên baseline; giữ các phiên LLM còn phù hợp. Năm phiên Agent rút ngắn theo guard v2; ba phiên QSAR được bổ sung 8 kết quả ML. Không chọn bỏ lượt điểm thấp ở giữa chuỗi.
- Giữ ba phiên lỗi hạ tầng cũ trong mẫu, không xóa ca thất bại. Blood seed 2026 chỉ giữ 18 kết quả đã xác nhận; request không rõ usage nằm ngoài prefix v2 nhưng khoản giữ lại vẫn tính vào tổng nghiên cứu.
- Dùng lại **42 kết quả test** có cùng cấu hình; **3 cấu hình thay đổi** được khóa bằng CV trước khi refit/test. QSAR seed 42/137/2026 kết thúc ở **22/23/24** kết quả; hai phiên đầu dừng do ngân sách, phiên cuối hoàn tất.

## 3. Minh chứng reasoning

Blood seed 42, lượt 4: giảm C xuống 0,01 nhưng CV chỉ 0,615492, thấp hơn incumbent 0,639016. Lượt 5 nhận feedback, đổi C=0,2 và đạt 0,639567. Các lượt này vẫn thuộc prefix v2.

Blood seed 2026, lượt 4: tăng C lên 10 nhưng giải thích là tăng regularization — sai chiều ý nghĩa C, dù CV tăng. Ví dụ này cũng còn trong prefix. **Điểm tăng và schema hợp lệ không chứng minh lập luận đúng.**

[Mở quyết định và kết quả nguyên văn](../artifacts/main_benchmark_v1/presentation_evidence.json). Bản chấm 64 mẫu ở v1 là lịch sử; chưa chấm lại toàn bộ rubric cho các prefix v2, không chuyển điểm trung bình rubric cũ sang v2.

## 4. Chi phí và giới hạn

- Phần mới: **0,03795650 USD theo usage**; **0,04816200 USD tính vào ngân sách**, gồm 0,01020550 USD giữ lại cho một request lỗi kết nối không nhận usage. Đã phục hồi qua segment riêng, không xóa log lỗi hoặc coi request đó miễn phí.
- Tổng nghiên cứu: **4,28960485/5 USD**. Đây là hạch toán từ log, chưa đối soát hóa đơn và không tính giá CPU.
- Đây là **replay lịch sử + chạy bổ sung**, không phải 45 lần chạy lại độc lập. Test đã được xem ở v1; lần cập nhật này chọn incumbent bằng CV theo quy tắc cố định, nhưng không được gọi là một đánh giá trên test hoàn toàn mới. Dữ liệu cũng đã tham gia xác nhận/hiệu chỉnh ngân sách.
- Chỉ ba dataset, ba seed và mục tiêu maximize. Ablation thay cả gói feedback/prompt/schema, chưa tách riêng tác động nhân quả của từng thành phần.

[Kiểm chứng v2](../artifacts/main_benchmark_v2/verification.json) · [Báo cáo 038](../reports/038-main-benchmark-under-budget-v2.md) · [Bảng v1 lưu lịch sử](MAIN_BENCHMARK_RESULTS_V1.md).
