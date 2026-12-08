# Tuần 10 — Feedback giúp ở bước nào và người dùng xem được gì?

**Trình bày ngày 06/12/2026 · Thời lượng gợi ý 4 phút.** Tuần 9 đã chọn GPT-5 mini và kiểm chứng sáu trần chi phí. Khi rà lại thử nghiệm cũ, Agent được xem kết quả các lượt trước vẫn có điểm thấp hơn phiên đối chứng. Tuần 10 kiểm tra lại hiệu quả của việc dùng các kết quả đó để chọn cấu hình và ngưỡng phân loại, rồi đưa lịch sử quyết định lên web. [Báo cáo tuần 9](weekly/WEEK_09.md)

## 1. Kết quả đối chứng có và không có feedback

Chạy hai nhánh trên cùng ba bộ dữ liệu và ba seed mỗi bộ. Mỗi nhánh thử 24 cấu hình, kể cả Logistic Regression khởi tạo. Tổng cộng **18 phiên, 432 lượt cấu hình ML**. Agent có feedback thấy điểm kiểm tra chéo (CV) ở các mốc 8 và 16 để đề xuất hướng thử. Cuối phiên, Agent dùng kết quả CV để chọn ngưỡng phân loại, tức điểm cắt quyết định khi nào mô hình gán một mẫu vào lớp dương. Hai nhánh đều khóa cấu hình và ngưỡng trước khi chấm test.

| Macro-F1 test, trung bình 3 seed | Ẩn feedback | Có feedback | Chênh lệch |
|---|---:|---:|---:|
| Polish Companies Bankruptcy | 0,732936 | 0,827903 | +0,094967 |
| AI4I Predictive Maintenance | 0,666517 | 0,780879 | +0,114363 |
| Maternal Health Risk | 0,867715 | 0,893504 | +0,025789 |
| **Trung bình** | **0,755722** | **0,834095** | **+0,078373** |

Có feedback thắng **8/9 cặp**. Hai nhánh chọn cùng cấu hình cuối ở **8/9 cặp**. Khi cả hai dùng cùng quy tắc chọn ngưỡng theo CV, mức chênh chỉ còn **+0,002588**. Vì vậy, kết quả mạnh nhất tuần này là Agent đã dùng feedback để chọn **ngưỡng phân loại** hiệu quả hơn trong phép thử này. Đợt đối chứng dùng 54 request, chi phí theo usage 0,06351550 USD và chi phí tính vào ngân sách 0,06662950 USD. [Kết quả từng cặp](../artifacts/feedback_full_session/results.json)

Thí nghiệm tách riêng bước chọn ngưỡng cũng cho kết quả cùng chiều. Khi giữ nguyên mô hình và dự đoán, có feedback thắng 5 cặp, hòa 1 cặp, tăng trung bình 0,009795 macro-F1 test. Sau ca thua AI4I, ta thử một quy tắc chặt hơn trước khi đổi ngưỡng. Trên ba bộ mới, mức tăng chỉ đạt 0,000810, dưới tiêu chí 0,002 đã chốt. Ta giữ cách chọn ngưỡng hiện tại. [Thử nghiệm tách riêng](069-feedback-threshold-confirmation.md) · [Kiểm chứng quy tắc mới](071-threshold-guard-confirmation.md)

## 2. Mở một quyết định thật để giải thích cách Agent làm việc

**Mở phiên Maternal seed 42, chọn “Quyết định của Agent”, rồi bấm vào lượt 9.** Có thể trình bày ngay từ bản lưu ngoại tuyến. [Mở phiên Maternal](../artifacts/session_replay/maternal_42.html)

- **Agent thấy gì?** Sau 8 lượt đầu, Random Forest đạt 0,8498 macro-F1 CV, cao hơn Logistic Regression ở 0,7685.
- **Agent quyết định gì?** GPT đề xuất thử tiếp các biến thể Random Forest, kỳ vọng một biến thể vượt 0,86. Python đưa hai biến thể vào nhóm chạy tiếp.
- **Đo được gì?** Lượt 9 đạt 0,8613, vượt kỳ vọng. Lượt 13 chỉ đạt 0,8319. Sau lượt 16, GPT vẫn gọi cấu hình ban đầu là tốt nhất. Mở thẻ ở mốc này để xem lời gốc cạnh số đo và chỉ ra chỗ sai.

## 3. Mở web để chứng minh người dùng có thể tự đặt mục tiêu

Web nhận CSV phân loại nhị phân với đặc trưng số. Người dùng chọn lớp dương, chọn Macro-F1, Recall, Precision hoặc Accuracy, rồi chọn tối đa hóa hoặc dừng khi đạt điểm CV yêu cầu. Có thể thêm một điều kiện phụ. Web áp lại sáu trần đã chốt cho cả bốn chỉ số. **Mở Lịch sử phiên để trình bày hai kết quả có sẵn.** [Mở lịch sử ML Studio](http://127.0.0.1:8765/#history)

| Yêu cầu đã chạy trên Breast Cancer Wisconsin | Kết quả có thể chỉ trực tiếp |
|---|---|
| Tối đa Recall cho lớp malignant, với Precision ≥ 0,90 | 24 cấu hình, 3 lần gọi GPT, chọn SVC với ngưỡng 0,40. CV đạt Recall 0,9745 và Precision 0,9103. Trên 114 mẫu test, phát hiện 40/42 ca dương tính, báo nhầm 6 ca. Recall đạt 0,9524 và Precision giảm còn 0,8696. Chi phí 0,00305350 USD trên trần 0,036 USD. |
| Dừng khi Accuracy ≥ 0,80 | LR đạt Accuracy CV 0,9751 nên dừng sau lượt đầu. Accuracy test đạt 1,0000 trên 114 mẫu của lần chia này. Có 0 lần gọi GPT và chi phí API bằng 0. |

[Bằng chứng hai phiên nếu trình bày ngoại tuyến](../artifacts/studio_acceptance/results.json)

**Việc tiếp theo.** Chấm chất lượng các quyết định bằng rubric, tập trung vào độ chính xác của dẫn chứng và mức phù hợp của bước tiếp theo. Khi so sánh lại năm phương pháp, khóa trước cách chọn ngưỡng và dùng chung giao thức trên dữ liệu mới.
