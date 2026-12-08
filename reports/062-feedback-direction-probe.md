# 062 — Thử cải thiện cách Agent chọn hướng sau feedback

**Ngày:** 29/11/2026  
**Liên quan roadmap:** Kế hoạch sau báo cáo tuần 9  
**Trạng thái:** Hoàn tất đối chiếu log và thử nghiệm ghép cặp ở sáu trạng thái.

## Kết quả chính

Nhánh có feedback cao hơn nhánh không feedback trung bình **0,007291 macro-F1** trên CV kiểm tra sau khi khóa cấu hình. Hai lần thắng đều ở Haberman. Bốn trạng thái còn lại hòa. Cả sáu quyết định có feedback vẫn tinh chỉnh cấu hình đang dẫn đầu, nên phần bổ sung chưa làm Agent thử một họ model khác.

| Dataset | Lượt đã chạy | Cấu hình đang dẫn đầu | Có feedback | Không feedback | Chênh lệch |
| --- | ---: | ---: | ---: | ---: | ---: |
| Haberman | 9 | 0,622900 | 0,655744 | 0,622900 | +0,032844 |
| Haberman | 19 | 0,634345 | 0,647021 | 0,636118 | +0,010904 |
| PC1 | 9 | 0,655819 | 0,655819 | 0,655819 | 0 |
| PC1 | 19 | 0,647718 | 0,647718 | 0,647718 | 0 |
| Climate | 9 | 0,679102 | 0,679102 | 0,679102 | 0 |
| Climate | 19 | 0,649134 | 0,649134 | 0,649134 | 0 |

Các cột điểm là macro-F1 trên hai lần chia CV kiểm tra, mỗi lần ba fold. Cấu hình được giữ lại bằng CV tìm kiếm đã khóa trước khi tính những điểm này. Nếu lượt đề xuất bị từ chối hoặc không nâng điểm tìm kiếm, evaluator giữ cấu hình đang dẫn đầu.

## Công việc và quyết định

- Kiểm tra lại 133 cấu hình đã đo trên sáu trạng thái mà không gọi API hoặc huấn luyện lại. Có 10 cấu hình nâng CV trung bình. Trong số đó, 3 cấu hình tăng ở cả ba lần chia, 3 tăng ở hai lần và 4 chỉ tăng ở một lần. Cả ba cấu hình tăng ở mọi lần chia đều thuộc Haberman sau 9 lượt. Các lần chia dùng lại cùng dữ liệu phát triển nên mức nhất quán này chỉ có ý nghĩa mô tả.
- Bổ sung số lượt đã thử theo họ model, số lần thử cùng họ từ khi đạt điểm tốt nhất, và chênh lệch từng lần chia của họ cạnh tranh gần nhất. Gợi ý cân nhắc đổi hướng khi đã có ít nhất hai lượt cùng họ chưa nâng điểm và họ cạnh tranh tốt hơn ở ít nhất một lần chia. Gợi ý bật ở Haberman sau 19 lượt và Agent vẫn chọn thử L2 trên HistGradientBoosting.
- Chạy GPT-5 mini low trên sáu cặp dùng chung lịch sử cấu hình, cùng danh sách hành động, schema, giới hạn 2.600 output token và một lời gọi mỗi nhánh. Nhánh có feedback nhận thêm kết quả đo và phần tóm tắt hướng thử. Khóa trần 0,036 USD cho Haberman và 0,066 USD mỗi bộ PC1/Climate. Hai nhánh và hai trạng thái cùng chia sẻ trần của từng bộ.

## Kiểm tra và bằng chứng

- Đối soát 12 response, 11 cấu hình thực thi thành công và 1 response nhánh không feedback bị validator từ chối vì trường observation. Replay cả sáu trạng thái xác nhận thay điểm lịch sử không làm đổi yêu cầu của nhánh không feedback.
- CV tìm kiếm chọn được cấu hình cải thiện ở 2/6 trạng thái có feedback và 1/6 trạng thái không feedback. CV kiểm tra cho thấy cả hai mức tăng của nhánh có feedback đều giữ được ở Haberman. Mức tăng trung bình của nhánh này so với cấu hình đang dẫn đầu là 0,007587.
- Đã chấm tiêu chí F về cách dùng feedback cho cả sáu quyết định trước khi đọc kết quả ML của đợt này. Điểm trung bình **1,5/2**, gồm ba mẫu đạt 2 và ba mẫu đạt 1. Đây là chấm có hỗ trợ AI của một người đánh giá, với kết quả lịch sử đã biết. Chẳng hạn ở Haberman sau 19 lượt, Agent nêu được lý do thử riêng L2, nhưng bỏ qua kết quả mới nhất trong phần reflection và chưa đối chiếu phương án Extra Trees.
- Chi phí **0,04638610 USD theo usage** và **0,04719250 USD tính vào ngân sách**, dưới tổng trần 0,168 USD. Chênh lệch do phần chi phí tính vào ngân sách chưa trừ giảm giá cache.

## Đầu ra

- [Phân tích 133 cấu hình từ log](../artifacts/feedback_direction_probe/offline.json)
- [Contract khóa trước API](../artifacts/feedback_direction_probe/contract.json), [kết quả từng lượt chọn](../artifacts/feedback_direction_probe/results.json) và [replay](../artifacts/feedback_direction_probe/verification.json)
- [Cấu hình khóa trước CV kiểm tra](../artifacts/feedback_direction_probe/audit_lock.json), [điểm kiểm tra từng cặp](../artifacts/feedback_direction_probe/comparison.json) và [phiếu chấm F](../artifacts/feedback_direction_probe/feedback_review.json)
- [Tóm tắt hướng thử](../scripts/feedback_direction.py) và [bộ chạy](../scripts/run_feedback_direction_probe.py)

## Hạn chế và bước tiếp theo

Sáu trạng thái đến từ ba bộ dữ liệu phát triển và mỗi trạng thái có một quyết định mỗi nhánh. Hai thắng lợi đến từ cùng một bộ dữ liệu. Cặp Climate sau 9 lượt có điểm cuối cho cả hai nhánh vì evaluator giữ cấu hình cũ khi một đề xuất bị từ chối. Theo tiêu chí đã khóa, cần đủ sáu cặp có đề xuất được đo ở cả hai nhánh cùng với điểm cải thiện trên CV kiểm tra. Kết quả đợt này chưa đạt điều kiện đó. Cờ `expand_gate_passed` trong kết quả của bộ chạy cũ chỉ xét CV tìm kiếm. Quyết định của đợt này lấy từ `gate_passed` trong kết quả CV kiểm tra.

Bước tiếp theo là dùng lại các cấu hình đã đo để thử cách buộc quyết định cân nhắc hai phương án cụ thể, gồm tinh chỉnh cấu hình hiện tại và thử một họ cạnh tranh. Kiểm tra trước xem hai phương án có thực sự khác nhau và có chênh lệch trên các lần chia. Chỉ mở rộng sau khi lợi ích lặp lại ngoài Haberman và phép so có đủ lượt thực thi ở cả hai nhánh.
