# 085 — Feedback có giúp Agent chọn mô hình tốt hơn?

Ngày 12/12/2026 · Tối đa hóa macro-F1 trên dữ liệu bảng hai lớp

**Bản stacking có feedback đứng đầu về điểm trung bình trên 12 bài toán đã khóa.** Macro-F1 test đạt **0,95074**, hơn nhánh ẩn feedback **0,00266** và hơn 079 **0,00057**. Khi so với nhánh ẩn, Agent thắng 15 ca, hòa 9, thua 12. Lợi thế chưa đủ ổn định để thay 079 trên web.

## Kết quả xác nhận trên dữ liệu mới

| Phương pháp | 8 bộ PMLB | 4 bộ tạo bằng scikit-learn | Cả 12 bộ |
|---|---:|---:|---:|
| **Stacking có feedback** | 0,96062 | **0,93096** | **0,95074** |
| Studio 079 có feedback | 0,96381 | 0,92286 | 0,95016 |
| Theo luật | 0,96381 | 0,92286 | 0,95016 |
| Optuna TPE | **0,96390** | 0,92173 | 0,94984 |
| Stacking ẩn feedback | 0,95990 | 0,92443 | 0,94808 |
| Random Search | 0,96090 | 0,92131 | 0,94770 |

Mỗi phương pháp có 36 ca, gồm 12 bài toán × 3 phần chia. Mỗi hàng trong **17.341 hàng** được chấm test đúng một lần cho mỗi phương pháp. Bảng có năm phương pháp chính và thêm 079 để quyết định có thay bản hiện hành hay không. Cả ba nhánh GPT dùng GPT‑5.4 nano low. Cột PMLB bao gồm cả dữ liệu mô phỏng có sẵn như Twonorm. [Bảng từng bộ và chi phí](../artifacts/feedback_stack_validation/study_summary.json) · [Kết quả từng ca](../artifacts/feedback_stack_validation/results.json)

**Điểm cần lưu ý khi trình bày.** Trên tám bộ PMLB, chênh lệch với nhánh ẩn chỉ là +0,00072 và bản mới kém 079 khoảng 0,00319. Riêng bộ Radial đóng góp khoảng 77% tổng chênh lệch với nhánh ẩn. Bỏ Radial, mức tăng trung bình còn +0,00066. Lần lượt bỏ từng bộ, chênh lệch với nhánh ẩn luôn dương, còn chênh lệch với 079 có thể đổi dấu. Phép kiểm định hoán đổi dấu hai phía trên 12 chênh lệch theo bộ cho p = 0,332 với nhánh ẩn và p = 0,850 với 079. Mẫu này chưa đủ để khẳng định ưu thế tổng quát. [Kiểm tra độc lập](../artifacts/feedback_stack_validation/audit.json)

## Feedback đã làm thay đổi điều gì?

**Ví dụ để trình bày với giảng viên — Page Blocks, phần chia 42**

| Thời điểm | Bằng chứng và quyết định |
|---|---|
| Sau lượt 8 | Extra Trees đang dẫn với macro-F1 CV 0,89062. GPT chọn Random Forest, Extra Trees, HistGradientBoosting và KNN. |
| Sau lượt 16 | Tốt nhất trong tám biến thể mới là 0,88387, thấp hơn mốc cũ. Hai biến thể KNN đạt 0,84154 và 0,83333. GPT giữ ba họ cây và thay KNN bằng SVC để thử giảm lỗi ở lớp âm. Đây là giả thuyết của GPT. |
| Sau lượt 24 | Tốt nhất trong nhóm cuối đạt CV 0,89596. Trên cùng 500 hàng test, phương án đã đổi đạt **0,92965**, sai 13 hàng. Nếu lặp lại bốn họ cũ, điểm là **0,90955**, sai 17 hàng. Phiên ẩn feedback tự lập kế hoạch từ đầu đạt **0,88827**, sai 21 hàng. |

[Đầu vào và quyết định ở lượt 16](../artifacts/feedback_stack_validation/page_blocks_42/feedback/search_after_16.json) · [Tám lượt tiếp theo và mô hình kết hợp](../artifacts/feedback_stack_validation/page_blocks_42/feedback/selection.json) · [Phát lại khi giữ kế hoạch](../artifacts/feedback_stack_validation/revision_replay/page_blocks_42.json)

Ba cách kiểm tra giúp phân biệt ảnh hưởng của feedback với tác dụng của stacking.

- **Cho GPT xem hoặc ẩn kết quả từ đầu.** Danh sách cấu hình đã chạy khác nhau ở 36/36 ca, bốn họ cuối khác nhau ở 33/36 ca. Điểm trung bình tăng 0,00266. Lịch sử mỗi nhánh phát triển riêng, mỗi quyết định chỉ lấy một phản hồi hợp lệ.
- **Giữ nguyên 24 cấu hình đã đo của nhánh có feedback.** Nếu thay bốn họ cuối bằng lựa chọn của nhánh ẩn, điểm giảm từ 0,95074 xuống 0,94855. Nếu Python tự lấy bốn họ dẫn đầu CV, điểm là 0,94962. Với lịch sử của nhánh ẩn, thay bằng bốn họ của nhánh có feedback tăng trung bình 0,00048. Các phép đổi chéo chỉ dùng biến thể đã thử trong từng lịch sử. [Đối chứng trên cùng lịch sử](../artifacts/feedback_stack_validation/audit.json)
- **Giữ nguyên 16 lượt đầu, chạy lại tám lượt cuối theo kế hoạch cũ.** Đây là phân tích bổ sung sau khi mở test. Agent đổi hướng ở 10/36 ca, trong đó 6 tăng, 1 hòa, 3 giảm. Mức tăng trung bình là 0,00505 trên 10 ca đổi và 0,00140 trên cả 36 ca. Ở [Radial, phần chia 2026](../artifacts/feedback_stack_validation/revision_replay/radial_2026.json), đổi kế hoạch làm điểm giảm từ 0,97398 xuống 0,96597. Khi so với việc ẩn feedback từ đầu, ca này vẫn thắng. Hai phép so trả lời hai câu hỏi khác nhau. [Toàn bộ 36 ca](../artifacts/feedback_stack_validation/revision_replay/summary.json) · [Mã phát lại](../scripts/check_stack_revision.py)

## Agent dùng feedback ở đâu?

1. **Lượt 1–8.** Chạy Logistic Regression khởi tạo và một cấu hình của mỗi họ còn lại. Mỗi cấu hình có ba lần kiểm định chéo, mỗi lần chia ba phần.
2. **Sau lượt 8.** GPT chọn bốn họ. Python chạy thêm hai biến thể của mỗi họ. Cả hai nhánh thấy đặc điểm tập phát triển, tham số và mã các lượt đã thử. Chỉ nhánh có feedback thấy điểm macro-F1, kết quả từng lần lặp, thứ hạng, ngưỡng và recall từng lớp.
3. **Sau lượt 16.** GPT xem lại kế hoạch và chọn bốn họ cho tám lượt cuối. Có thể thay họ đã chọn trước đó. Quyết định này đồng thời giới hạn các mô hình được đưa vào bước kết hợp.
4. **Sau lượt 24.** Với mỗi cấu hình đã thử thuộc bốn họ cuối, lấy dự đoán trên các hàng mà mô hình chưa dùng để huấn luyện trong từng fold. Lấy trung bình ba dự đoán ngoài fold cho mỗi hàng. Một Logistic Regression học cách kết hợp các cột dự đoán này. Khi chấm test, từng mô hình thành viên được huấn luyện lại trên toàn bộ phần phát triển.

Đây là **stacking**. Nguyên lý học từ dự đoán ngoài fold có trong [Stacked Generalization của Wolpert](https://doi.org/10.1016/S0893-6080(05)80023-1), [tài liệu scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.StackingClassifier.html) và [AutoGluon-Tabular](https://arxiv.org/abs/2003.06505). Dự án tự chọn thời điểm hỏi GPT, số họ, mức điều chuẩn C = 10 và ngưỡng phân loại √p / (√p + √(1 − p)), với p là tỉ lệ lớp dương trên phần phát triển. Mức này nằm giữa tỉ lệ lớp dương và 0,5. Các lựa chọn được so trên dữ liệu phát triển rồi khóa trước khi xác nhận. [Mã quyết định và kết hợp](../scripts/feedback_stack.py) · [Giao thức](../artifacts/feedback_stack_validation/protocol.json)

## Vì sao thay cách chọn cuối?

| Thử nghiệm | Có feedback | Ẩn feedback | 079 cùng dữ liệu | Điều rút ra |
|---|---:|---:|---:|---|
| [Ghép năm họ, 18 ca](../artifacts/feedback_portfolio_confirmation/results.json) | 0,82992 | 0,83654 | 0,84106 | Cùng lịch sử có feedback, chọn một mô hình theo CV đạt 0,83832. Ghép nhiều có thể làm giảm điểm. |
| [Chọn một hoặc hai họ, 24 ca](../artifacts/feedback_pair_selection/results.json) | 0,82880 | 0,82364 | 0,83172 | Thắng nhánh ẩn trên 5/8 bộ nhưng vẫn thấp hơn 079. Nếu bỏ năm ca có timeout, chênh lệch với nhánh ẩn đổi dấu. |
| [Ưu tiên một họ bằng trọng số, 36 ca](../artifacts/feedback_weighted/results.json) | 0,86312 | 0,86440 | 0,86806 | 36/36 lần GPT chọn họ dẫn đầu CV. Python dùng thứ hạng cũng chọn như vậy. |

Các hàng dùng **bộ dữ liệu khác nhau**. Chỉ so các cột trong cùng một hàng. Lần đầu có một phản hồi bị cắt, đã lưu riêng [lần chạy đầu](../artifacts/feedback_portfolio_confirmation/first_pass/status.json) và [kết quả kiểm tra khi loại ca đó](../artifacts/feedback_portfolio_confirmation/audit.json). Đợt hai giữ nguyên cả năm khoản chờ xác nhận usage. [Phân tích độ nhạy](../artifacts/feedback_pair_selection/audit.json) · [Kiểm tra đợt ba](../artifacts/feedback_weighted/audit.json)

**Chọn cách kết hợp trên 78 ca đã biết điểm.** Phát lại các quyết định bằng dự đoán đã lưu, so 54 phương án gồm sáu cách chọn thành viên, ba mức điều chuẩn và ba cách đặt ngưỡng. Dùng các biến thể thuộc bốn họ ở lượt 16 đạt **0,85285**, so với **0,84896** ẩn feedback và **0,85065** ở 079. Lần lượt bỏ từng bộ rồi chọn lại từ 25 bộ còn lại, 26/26 lần vẫn chọn phương án này. Các điểm này chỉ dùng phát triển. [Bảng 54 phương án](../artifacts/feedback_stack_development/screen.json) · [Kết quả từng ca và kiểm tra bỏ từng bộ](../artifacts/feedback_stack_development/comparison.json)

## Điều kiện so sánh

- Cả sáu nhánh cùng 40 cấu hình hợp lệ thuộc tám họ, cùng tám lượt đầu, cùng 24 cấu hình được đo, cùng dữ liệu và cùng các fold. So với 079, stacking cần huấn luyện lại nhiều thành viên và thêm một mô hình kết hợp. Thời gian CPU có thể khác. Mỗi nhánh stacking gọi GPT hai lần, 079 gọi ba lần.
- Nhánh ẩn feedback vẫn được Python học mô hình kết hợp từ dự đoán và nhãn trên tập phát triển. Chỉ GPT bị ẩn kết quả. Chênh lệch giữa hai nhánh đo tác động của việc **cho GPT thấy kết quả trước khi lập kế hoạch**. So với 079 đo tác động của toàn bộ thay đổi.
- Mỗi bộ có ba phần test rời nhau. Lấy trung bình macro-F1 của ba phần, sau đó cho các bộ trọng số ngang nhau. Khóa tất cả lựa chọn trước khi chấm. [Nguồn, nhãn và cách chia](../docs/DATASETS.md) · [Khóa lựa chọn](../artifacts/feedback_stack_validation/selection_lock.json)
- Điều kiện thay 079 do dự án đặt trước khi chạy. Với từng đối chứng ẩn feedback và 079, mức tăng trung bình phải đạt ít nhất 0,002, tăng trên ít nhất 8/12 bộ, số ca thắng lớn hơn số ca thua và đủ 36 ca trong trần.

## Kiểm tra, chi phí và quyết định triển khai

**Giữ thuật toán 079 trong Studio.** Bản mới hơn nhánh ẩn ở 6/12 bộ (2 hòa, 4 giảm), hơn 079 ở 7/12 bộ (1 hòa, 4 giảm). So với 079, mức tăng 0,00057 còn thấp hơn mốc 0,002. Bản stacking hiện dùng trong bộ thực nghiệm. Chưa có kết luận cho Recall, Precision, Accuracy hoặc yêu cầu đạt ngưỡng.

GPT‑5 mini trả lỗi 404 trước khi nhận được quyết định đầu tiên. [OpenAI ghi ngày ngừng phục vụ 11/12/2026](https://developers.openai.com/api/docs/deprecations). Cả ba nhánh GPT được đo lại với GPT‑5.4 nano low, ứng viên đã qua [đối chứng Raisin](061-llm-selection-holdout-raisin.md). Studio cũng chuyển sang model này cho phiên mới, giữ nguyên sáu trần ngân sách. 079 trong bảng là thuật toán cũ chạy với model thay thế. Hai lần đo trên hai đời GPT không dùng để kết luận model nào tốt hơn.

| Đợt | Chi phí theo usage (USD) | Chi phí tính vào ngân sách (USD) |
|---|---:|---:|
| Ghép năm họ | 0,14993004 | 0,15198460 |
| Chọn một hoặc hai họ | 0,17067420 | 0,18827960 |
| Trọng số | 0,24829850 | 0,26198510 |
| Xác nhận stacking | 0,18429055 | 0,18429055 |
| **Tổng** | **0,75319329** | **0,78653985** |

Cột ngân sách dùng giá input chưa giảm giá cache và giữ đủ khoản đã dành cho yêu cầu chưa có usage, kể cả lỗi 404 và timeout. Các con số được tính từ log, chưa đối chiếu hóa đơn. Đợt cuối đủ 216 phiên, 252 phản hồi GPT. Phiên stacking có feedback tốn trung bình 0,001803 USD và cao nhất 0,002181 USD. Mọi phiên đều trong trần 0,036 hoặc 0,066 USD tương ứng. [Tổng hợp cả bốn đợt](../artifacts/feedback_stack_validation/study_summary.json)

**Tái lập kiểm tra tại thư mục gốc, không gọi API.** Lệnh đầu kiểm tra khóa dữ liệu, đối chiếu CV với dữ liệu gửi GPT, huấn luyện lại mô hình kết hợp từ dự đoán ngoài fold và tính lại macro-F1 từ ma trận nhầm lẫn. Lệnh thứ hai so quyết định mới với việc giữ nguyên kế hoạch. Lệnh cuối tổng hợp bảng điểm và chi phí.

```sh
.venv/bin/python -m scripts.audit_feedback_stack
.venv/bin/python -m scripts.check_stack_revision
.venv/bin/python -m scripts.feedback_study_summary
```

Đã chạy 466 kiểm thử repo, cả 466 đạt. Bốn tình huống HTTP dùng mô phỏng phản hồi GPT đều đúng trạng thái. Các phiên nghiên cứu trong bảng dùng API thật. [Mã thực nghiệm](../scripts/study_feedback_stack.py) · [Mã kiểm tra](../scripts/audit_feedback_stack.py) · [Kiểm thử](../tests/test_feedback_portfolio.py)

**Bước tiếp theo.** Ưu tiên phân tích những ca lựa chọn theo CV không giữ được lợi thế khi huấn luyện lại, nhất là Churn và Page Blocks so với 079. Phần xác nhận sau cần nhiều bộ phân loại hai lớp gốc, kiểm tra độ ổn định qua các lần gọi GPT và giữ riêng bộ chưa xem điểm. Không dùng lại 12 bộ này làm bằng chứng độc lập cho bản đã chỉnh.
