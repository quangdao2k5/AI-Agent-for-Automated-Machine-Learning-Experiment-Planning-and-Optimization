# 086 · Agent có dùng kết quả trước để giải thích bước tiếp theo?

Ngày 12/12/2026. Đánh giá bổ sung cho tuần 10 trên log đã khóa của 079 với GPT‑5.4 nano.

**25/36 quyết định sau lượt 16 giải thích rõ việc giữ hoặc đổi hướng bằng kết quả vừa nhận.** Tuy vậy, cả 36 phiên chạy đủ 24 cấu hình theo đúng thứ tự của phương pháp theo luật và chọn cùng mô hình, cùng ngưỡng. Trên bộ này, lời giải thích giúp người đọc kiểm tra quyết định. Chưa đo được lợi thế về điểm nhờ để GPT chọn thay luật.

## Cách kiểm tra và kết quả

Đọc lại 36 phiên thuộc 12 bài toán, mỗi bài có ba phần chia. [Chương trình đối chiếu](../scripts/review_studio_079.py) xác minh mã băm theo [tệp khóa](../artifacts/feedback_stack_validation/selection_lock.json), đối chiếu 108 phản hồi với cấu trúc và kết quả kế hoạch trước. Toàn bộ 72 nhóm tám lượt tiếp theo khớp lịch. Kỳ vọng của GPT là ít nhất một **biến thể mới của họ đã chọn** đạt mốc CV đã nêu.

| Câu hỏi | Số đo |
|---|---|
| Các biến thể đạt kỳ vọng bao nhiêu lần? | 21/36 sau kế hoạch thứ nhất và 29/36 sau kế hoạch thứ hai |
| Khi đạt lần đầu, GPT làm gì? | Giữ họ 16 lần, đổi 5 lần |
| Khi hụt lần đầu, GPT làm gì? | Giữ họ 11 lần, đổi 4 lần |
| GPT có thường chọn khác cấu hình dẫn đầu? | 71/72 lần chọn một cấu hình dẫn đầu. Lần còn lại vẫn cùng họ SVC. |
| GPT có quyền chọn ngưỡng ở mọi phiên? | 15/36 phiên chỉ có một lựa chọn hợp lệ. 21 phiên còn lại có nhiều lựa chọn. |

[Rubric 079](../docs/REASONING_RUBRIC_079.md) chấm nội dung tại lượt 16 vì đây là mốc chọn hướng đã có kết quả kế hoạch trước. Điểm trung bình trên 2 lần lượt là **bằng chứng 1,67**, cơ sở dự báo 1,42, hành động khớp lời giải thích 1,92, **phản ứng với feedback 1,61** và phân bổ lượt 1,14. Riêng phản ứng có 25 ca đạt 2, 8 ca đạt 1 và 3 ca đạt 0. [Phiếu từng ca, trích dẫn và điểm từng bộ](../artifacts/studio_review_079/review.json)

## Hai quyết định có thể kiểm tra ngay

**Satimage, phần chia 2026.** GPT dự báo Extra Trees đạt 0,975. Biến thể tốt nhất chỉ đạt 0,974565, trong khi SVC đạt 0,979892. GPT chuyển sang SVC và dự báo 0,978. Biến thể SVC tiếp theo tốt nhất đạt 0,978235. Dự báo đạt dù chưa vượt đỉnh. [Lý do đổi hướng](../artifacts/feedback_stack_validation/satimage_2026/studio/search_after_16.json) · [Kết quả thực thi](../artifacts/feedback_stack_validation/satimage_2026/studio/selection.json)

**Satimage, phần chia 137.** Trong phần giải thích dự báo, GPT gán nhầm cấu hình dẫn đầu toàn phiên là tốt nhất nhóm vừa chạy. Trong dữ liệu đầu vào, hai vị trí đó thuộc extra_trees_0 và knn_2. Trường trạng thái vẫn đúng. Đây là lý do cần đọc nội dung bên cạnh kiểm tra schema. [Đối chiếu câu trả lời với dữ liệu đầu vào](../artifacts/feedback_stack_validation/satimage_137/studio/search_after_16.json)

## Giới hạn và bước tiếp theo

Phiếu do AI hỗ trợ chấm hồi cứu, chưa đo độ đồng thuận giữa người chấm. Lần này tái sử dụng hoàn toàn log, chi phí API mới bằng 0. Chạy `web/studio/.venv/bin/python -m scripts.review_studio_079` để kiểm tra và tính lại. Khi nghiên cứu tiếp, ưu tiên chấm độc lập trước khi biết kết quả, rồi so cặp 079 có và ẩn feedback trên cùng dữ liệu mới với cùng GPT.
