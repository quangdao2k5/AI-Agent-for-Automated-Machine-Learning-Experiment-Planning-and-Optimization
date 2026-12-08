# 077 — GPT đã dùng kết quả lượt trước như thế nào?

Ngày 08/12/2026 · Đọc lại log của nghiên cứu 070, chi phí API 0 USD

## Kết quả chính

**17/18 lần cần chọn hướng thử có đề xuất GPT hợp lệ. Trong 8 quyết định thực sự nhìn thấy cả kế hoạch trước và kết quả mới, 5 tiếp tục kế hoạch có căn cứ, 2 bỏ qua hoặc mâu thuẫn với bằng chứng mới, 1 chưa giải thích rõ.** Điểm cao nhất nằm ở việc đưa ra kỳ vọng kiểm tra được. Phần yếu là chọn cách phân bổ các lượt còn lại và nhận ra khi kết quả mới đã thay đổi thứ hạng.

Đây là đánh giá hồi cứu của Codex về lời giải thích và hành động quan sát được. Người chấm đã thấy kết quả đợt trước. Chưa có người chấm độc lập. Có chín phiên trên ba dataset, mỗi phiên tối đa hai quyết định tìm kiếm. Các quyết định trong cùng phiên có liên quan với nhau. [Phiếu từng ca](../artifacts/feedback_full_session_review/ratings.json) · [Số liệu tính lại](../artifacts/feedback_full_session_review/results.json)

## Cách chấm

- Lấy toàn bộ hai mốc sau lượt 8 và 16 của nhánh có feedback. Mỗi lần chọn có 8 hoặc 16 cấu hình làm mốc. Maternal seed 137 gặp lỗi API ở mốc 8, được tính vào mẫu 18 nhưng không có lời giải thích để chấm. Ở mốc 16 của phiên này cũng không có kế hoạch trước để chấm mức độ tiếp nối.
- Chấm E/H/A/F/S theo rubric v2, mỗi mục từ 0 đến 2. E xét căn cứ số liệu, H xét giả thuyết, A xét hành động thực hiện được, F xét phản ứng với feedback, S xét phân bổ lượt. Để kiểm tra một phiếu, mở log qua trường `source` trong tệp kết quả, đối chiếu lời gốc ở `accepted` với `measured_anchor_options` và `previous_plan` trong nội dung message. Bước Python thực sự thực hiện nằm ở danh sách `variants` và nhật ký `search_lock.json` của phiên. [Rubric v2](../docs/REASONING_RUBRIC_V2.md)
- Chấm lập luận bằng dữ kiện đã có ở thời điểm quyết định. Kết quả các biến thể tiếp theo được trích riêng để kiểm tra kỳ vọng. Việc một cấu hình thắng test hoặc chọn đúng ID hợp lệ không tự làm tăng điểm lập luận.

| Tiêu chí | Số phiếu 0 / 1 / 2 | Trung bình trên 2 | Nhận xét |
| --- | ---: | ---: | --- |
| E · Dẫn chứng | 5 / 2 / 10 | 1,29 | Bốn ca gọi nhầm cấu hình dẫn đầu, một ca nói biến thể ổn định nhất dù có họ khác ít dao động hơn giữa hai lần chia. |
| H · Giả thuyết | 0 / 1 / 16 | 1,94 | Phần lớn nêu được mốc tăng điểm và phép đo để kiểm tra. |
| A · Hành động khớp lời giải thích | 0 / 17 / 0 | 1,00 | GPT chọn được họ mô hình. Python chọn các biến thể cụ thể. Nhiều giải thích đề cập chỉnh tham số ngoài các biến thể thật sự được thử. |
| F · Phản ứng với feedback | 2 / 3 / 12 | 1,59 | Hai ca điểm 0 ở mốc 16 vẫn dùng nhận định cũ đã bị số liệu mới bác bỏ. |
| S · Phân bổ lượt tìm kiếm | 1 / 16 / 0 | 0,94 | Thường có lý do thử tiếp họ đang xét, ít giải thích tại sao đáng dành thêm lượt cho họ đó so với phương án khác. |

## Ba quyết định có thể mở ra xem

| Phiên, mốc | GPT đã thấy và đã chọn | Điều rút ra |
| --- | --- | --- |
| AI4I 42, sau lượt 16 | Random Forest có trọng số cân bằng đạt trung bình 0,7574 và đứng đầu. GPT viện dẫn đúng hai số đo, ưu tiên tiếp tục họ này và kỳ vọng khoảng 0,767. Một biến thể tiếp theo đạt 0,7703. | Ví dụ feedback đã dẫn đến lựa chọn có căn cứ, kỳ vọng kiểm tra được và được đáp ứng trên CV. [Quyết định](../artifacts/feedback_full_session/sessions/ai4i_42/feedback/search_after_16.json) |
| AI4I 137, sau lượt 16 | GPT gọi Decision Tree 0,7158 là mạnh nhất. Hai biến thể vừa thử đều thấp hơn mốc này, còn Random Forest đã đạt 0,7484. GPT vẫn ưu tiên cây đơn. Hai biến thể cây đơn tiếp theo đạt tối đa 0,6746. | Có đủ số liệu để sửa nhận định, nhưng lời giải thích không cập nhật. [Quyết định](../artifacts/feedback_full_session/sessions/ai4i_137/feedback/search_after_16.json) |
| Maternal 42, sau lượt 16 | Ở lượt 8, GPT kỳ vọng một biến thể RF vượt 0,86. RF1 sau đó đạt 0,8613. GPT vẫn gọi RF0 ở 0,8498 là cao nhất và lặp lại kỳ vọng cũ. | Giữ họ RF vẫn có lý. Phần sai là xác định nhầm biến thể dẫn đầu và bỏ qua việc kỳ vọng trước đã đạt. [Quyết định](../artifacts/feedback_full_session/sessions/maternal_42/feedback/search_after_16.json) |

## Bước chọn ngưỡng và giới hạn của kết luận

Ở 8/9 phiên, Python đưa đúng một ngưỡng vào schema. Chín phiên ẩn feedback đều có 18 lựa chọn. Ca có hai lựa chọn là AI4I 137, GPT giữ 0,50. Các quyết định ngưỡng này được đếm riêng với 17 phiếu tìm kiếm. Điểm F 1,59/2 cho thấy chất lượng phản ứng quan sát được ở các mốc tìm kiếm. Hiệu quả dự đoán của cả hệ thống vẫn lấy từ phép đối chứng 070, với chênh lệch +0,002588 macro-F1 sau khi hai nhánh dùng chung quy tắc ngưỡng. [Đối chứng đầu cuối](070-feedback-full-session-validation.md)

## Kiểm tra và bước tiếp theo

Bộ kiểm tra đối chiếu tệp quyết định với hash trong bản khóa trước test, đối chiếu mốc GPT chọn với lịch thực thi, rồi kiểm tra đủ điểm, lời trích và vị trí dữ kiện cho từng phiếu. Chạy `web/studio/.venv/bin/python -m scripts.review_feedback_full_session` để dựng lại bảng. [Mã kiểm tra](../scripts/review_feedback_full_session.py)

Trước đợt so sánh năm phương pháp trên dữ liệu mới, nên cho Python ghi ngay trong context ba dữ kiện: cấu hình dẫn đầu, biến thể tốt nhất của nhóm vừa thử và kỳ vọng cũ đã đạt hay hụt nếu kỳ vọng đo được. GPT vẫn có thể chọn họ đứng sau nếu nêu được lý do. Dùng hai ca sai trên để kiểm tra việc gọi nhầm cấu hình dẫn đầu, rồi khóa bộ ứng viên, cách chọn ngưỡng, dữ liệu và tiêu chí đánh giá trước khi mở test.
