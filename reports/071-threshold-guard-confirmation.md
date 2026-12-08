# 071 — Khi nào nên giữ ngưỡng 0,50 thay cho ngưỡng Agent đề xuất?

**Ngày 04/12/2026 · Đã hoàn tất chín cặp kiểm chứng trên ba bộ dữ liệu mới.**

## Kết quả chính

Quy tắc mới sửa được ca AI4I từng gây sai, nhưng chỉ tăng **0,000810 macro-F1** trên dữ liệu mới. Mức tăng thấp hơn tiêu chí **0,002** đã chốt trước. **Giữ cách chọn ngưỡng hiện hành.** Phần giải thích bằng số đếm có thể dùng riêng để giáo viên đối chiếu từng quyết định.

| Macro-F1 test trung bình ba seed | Dùng ngưỡng Agent đề xuất | Qua quy tắc mới | Chênh lệch |
|---|---:|---:|---:|
| Steel Plates Faults | 0,761616 | 0,778161 | +0,016545 |
| Seeds | 0,892969 | 0,871771 | −0,021198 |
| Digits | 0,926304 | 0,933388 | +0,007083 |
| **Trung bình** | **0,860296** | **0,861107** | **+0,000810** |

## Cách thử

- **Giả thuyết.** Ở AI4I seed 42, ngưỡng 0,55 nhỉnh hơn 0,50 trên CV nhưng kém hơn trên test. Quy tắc mới chỉ chấp nhận đổi ngưỡng nếu lợi ích còn dương khi lấy mẫu lại dữ liệu phát triển. Ở mỗi lần CV, lấy mẫu lại 4.000 lần theo nhóm, so sánh hai ngưỡng trên cùng mẫu. Phân vị 5% của chênh lệch macro-F1 phải dương ở cả hai lần CV. Đây là quy tắc thực nghiệm do dự án đặt.
- **Đối chứng.** Chọn cùng cấu hình Random Forest đã gặp ở AI4I cho cả ba bộ mới, dùng ba seed 42, 137 và 2026. Mỗi cặp dùng chung dự đoán và một đề xuất thật của GPT‑5 mini từ 18 ngưỡng. Cách cũ dùng đề xuất đó. Cách mới kiểm tra đề xuất rồi giữ nó hoặc quay về 0,50. Khóa cả chín cặp trước khi chấm test. [Giao thức](../artifacts/feedback_threshold_guard/contract.json) · [Quyết định đã khóa](../artifacts/feedback_threshold_guard/test_lock.json)
- **Tiêu chí áp dụng.** Chọn trước mức tăng trung bình ít nhất 0,002, có lợi trên ít nhất hai bộ và đủ chín đề xuất hợp lệ. Thực đo đạt hai điều kiện sau. Ba bộ được tính trọng số bằng nhau. Nếu luôn dùng ngưỡng 0,50, macro-F1 trung bình là 0,860274. [Kết quả theo seed](../artifacts/feedback_threshold_guard/results.json)

## Hai ca giải thích kết quả

| Ca | Quyết định và điều xảy ra trên test |
|---|---|
| **Steel, seed 2026** | Quy tắc bỏ ngưỡng 0,28 để về 0,50. Số báo nhầm giảm từ 22 xuống 2, số bỏ sót tăng từ 11 lên 16. Macro-F1 tăng **0,049636**. |
| **Seeds, seed 137** | Ngưỡng 0,24 có lợi ở lần CV đầu và bất lợi ở lần hai. Quy tắc quay về 0,50. Trong 42 mẫu test, cả hai ngưỡng đều báo nhầm một mẫu, nhưng 0,50 bỏ sót 5 hạt thuộc lớp cần nhận diện, trong khi 0,24 bỏ sót 3. Macro-F1 giảm **0,063594**. |

Quy tắc thay đổi ngưỡng ở 5/9 cặp. Xét điểm test trên cả chín cặp, **3 tăng, 1 giảm, 5 hòa**. Một ca đổi ngưỡng trên Digits vẫn hòa điểm. [Quyết định Steel](../artifacts/feedback_threshold_guard/sessions/steel_2026/decision.json) · [Dự đoán Seeds](../artifacts/feedback_threshold_guard/test/seeds_137.json)

## Sửa lời giải thích sai ở AI4I

Khi phát lại ca AI4I seed 42, quy tắc chọn 0,50 và macro-F1 test tăng **0,735394 → 0,771144**. Ca này đã được dùng để nghĩ ra quy tắc nên được báo cáo riêng.

Lời giải thích cũ nói ngưỡng 0,55 làm tăng số dương tính thật. Trong bản thử, chương trình lấy trực tiếp ma trận nhầm lẫn ở **ngưỡng đề xuất và ngưỡng mặc định** để viết phần bằng chứng. Hai lần CV đều cho thấy số dương tính thật **giảm từ 37 xuống 36**. Số báo nhầm giảm lần lượt **5 và 4 mẫu**. Tệp quyết định ghi cả ngưỡng đề xuất và ngưỡng áp dụng để đọc đúng các con số. [Phát lại AI4I](../artifacts/feedback_threshold_guard/ai4i_replay.json)

## Kiểm tra, giới hạn và bước tiếp theo

- Đối chiếu 36 ma trận nhầm lẫn với scikit-learn trên chín cặp. Ba kiểm thử cho phần tính điểm, lấy mẫu theo nhóm và sinh lời giải thích đều đạt. Có 9/9 đề xuất GPT hợp lệ, 9 request. Chi phí theo usage và chi phí tính vào ngân sách đều là **0,00555425 USD**. [Bộ chạy](../scripts/feedback_threshold_guard.py) · [Kiểm thử](../tests/test_feedback_threshold_guard.py)
- Thí nghiệm cô lập bước chọn ngưỡng trên một cấu hình ML. Ba seed trong từng bộ có thể chung mẫu. Phân vị đo biến động của các dự đoán CV đã có, còn phụ thuộc vào dữ liệu và cấu hình đã chọn. Bảng trên không dùng để cập nhật điểm cả phiên 24 lượt hoặc bảng năm phương pháp.
- Khi tích hợp phần trình bày quyết định, dùng số đếm do chương trình tính để minh họa lời giải thích của Agent. Bước đánh giá hệ thống tiếp theo là so năm phương pháp với cùng quyền chọn ngưỡng và cùng tập test mới. [Kết quả đầu cuối trước đó](070-feedback-full-session-validation.md)
