# Rubric phân tích quyết định — week6-v1

Chốt trước benchmark chính, không sửa tiêu chí dựa vào kết quả thắng/thua. Đơn vị chấm là một quyết định kèm cấu hình thực thi, lịch sử có sẵn trước quyết định và kết quả experiment sau đó. Đây là đánh giá diễn giải/quyết định quan sát được, không đo trực tiếp suy nghĩ nội bộ của LLM.

## Hai phần độc lập

Phần tự động báo cáo riêng: tỷ lệ JSON/cấu hình hợp lệ, đề xuất trùng, claim số liệu khớp, lỗi/timeout, token và thời gian. Không cộng các tỷ lệ này vào điểm lập luận. `reflection.result_vs_incumbent` và ID lượt cuối được hệ thống/schema cung cấp sẵn; điền đúng không tính là thành tích reasoning.

Phần đọc thủ công dùng năm tiêu chí, mỗi tiêu chí 0–2:

| Tiêu chí | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Dùng căn cứ | Bịa/diễn giải ngược dữ liệu | Căn cứ đúng nhưng liên hệ yếu | Chỉ rõ căn cứ phù hợp, phân biệt quan sát với nguyên nhân giả định |
| Giả thuyết ML | Sai kiến thức hoặc không kiểm tra được | Có lý nhưng chung chung | Có cơ chế hợp lý, dự đoán kiểm tra được, nêu bất định |
| Ý định và cấu hình | Cấu hình trái giải thích, ví dụ giảm C nhưng nói giảm regularization | Đúng hướng nhưng nhiều thay đổi khó tách tác động | Hành động thực hiện đúng giả thuyết, giải thích được trade-off |
| Cập nhật qua feedback | Bỏ qua/phủ nhận kết quả trái kỳ vọng | Nhắc kết quả nhưng kế hoạch đổi ít hoặc không rõ lý do | Đối chiếu kỳ vọng trước đó và sửa/giữ kế hoạch với lý do cụ thể |
| Phân bổ lượt tìm kiếm | Lặp vô ích hoặc bỏ qua ngân sách | Có khám phá/tuning nhưng chưa giải thích | Cân đối khám phá/tuning theo lịch sử và ngân sách còn lại |

Không yêu cầu điểm CV tăng để được điểm reasoning cao; một giả thuyết hợp lý vẫn có thể thất bại. Không suy ra nhân quả chắc chắn khi thay nhiều thành phần. Với ablation, căn cứ chỉ xét thống kê dữ liệu/cấu hình được cung cấp; cập nhật qua feedback ghi `N/A`, không gán 0. Báo từng tiêu chí, không so tổng điểm khác số tiêu chí giữa hai biến thể.

## Chọn ca và lưu nhận xét

- Với mỗi dataset/seed/biến thể LLM, chọn quyết định thực thi ở lượt 2, 10 và 20 (nếu có); thêm quyết định đầu tiên sau một lượt ML không cải thiện incumbent và sau một lỗi/timeout nếu chưa nằm trong mẫu. Không thay ca khó bằng ca dễ; ghi rõ ca thiếu khi phiên dừng do giới hạn.
- Đọc cả quan sát, giả thuyết, cấu hình, kỳ vọng, conditional plan trước lượt và quyết định tiếp theo (nếu có). Mỗi điểm phải kèm experiment ID, trích ý ngắn và lý do; các nhận xét sau khi thấy outcome phải được đánh dấu.
- Project có một người chấm: ghi rõ đây là phân tích định tính có chủ quan, không tuyên bố độ đồng thuận giữa người chấm. Có thể gửi mẫu cố định cho giảng viên góp ý; nếu đổi rubric sau benchmark, giữ cả phiên bản và chấm lại toàn bộ mẫu.

Pilot tuần 6 dùng cùng cách đọc để kiểm tra tính khả dụng của rubric, không đưa vào tập kết quả chính.
