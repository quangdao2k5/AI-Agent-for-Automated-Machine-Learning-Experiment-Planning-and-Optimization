# 041 — Chốt lại mục tiêu: kết quả tốt, feedback hữu ích, quyết định kiểm chứng được

**Ngày:** 2026-11-17  
**Liên quan roadmap:** tuần 8, điều chỉnh tiêu chí đánh giá trước thực nghiệm tiếp theo  
**Trạng thái:** đã cập nhật định hướng theo yêu cầu người dùng; chưa xác nhận hệ thống đạt các tiêu chí này.

## Kết quả chính

Chất lượng tối ưu là yêu cầu chính. Điểm diễn giải cao không bù cho kết quả tối ưu kém. Không bắt buộc thắng phương pháp HPO mạnh, nhưng cần chứng minh giá trị so với cách làm cơ bản và giá trị bổ sung của feedback.

## Công việc và quyết định

### 1. Kết quả ML phải hữu ích

Đối chứng cơ bản hiện có: LR khởi tạo cố định, Random Search và baseline theo luật. So với từng đối chứng, báo chênh lệch macro-F1 test theo cặp dataset/seed, thống kê theo từng dataset, thắng/hòa/thua và độ biến thiên. Không lấy một seed hoặc một trung bình che khuất nhóm kém. Cấu hình cuối chỉ được chọn bằng development/CV.

Mục tiêu là ưu thế có tính lặp lại trên phạm vi đánh giá đã khóa, không yêu cầu thắng mọi dataset/seed hay mọi quyết định đều tăng điểm. Chưa đặt tùy ý một ngưỡng tăng F1 hoặc mức suy giảm chấp nhận được; cần đăng ký mức cải thiện thực tiễn và quy tắc kết luận trước đợt xác nhận, không chọn sau khi thấy test.

Optuna TPE là đối chứng HPO chính hiện có để đặt chất lượng vào bối cảnh. Không bắt buộc thắng TPE, nhưng vẫn phải báo khoảng cách. Repo chưa chạy các công cụ HPO/AutoML khác nên không nhận đã so sánh thực nghiệm với chúng.

### 2. Feedback phải có tác dụng đo được

LLM không feedback là đối chứng cho cơ chế, không đồng nhất với baseline ML cơ bản. Thiết kế ablation tiếp theo cần cùng LLM, cùng prompt nền về chiến lược, hành động thực thi, policy khám phá, cùng seed/folds và các giới hạn. Chỉ thay quyền truy cập kết quả ML/chẩn đoán và lịch sử kết quả. Các trường evidence/reflection không thể điền khi không có feedback phải được đánh dấu không áp dụng; không ép cùng schema theo cách làm rò rỉ kết quả hoặc bắt bịa bằng chứng. Ghi rõ khác biệt cấu trúc còn lại.

Đo hai phần riêng:

- **Tác dụng lên tối ưu:** chênh lệch chất lượng cuối và quỹ đạo best-CV dưới cùng trần; số lượt đạt target nếu target đã có witness; giữ các phiên thất bại. Với cơ chế chọn cấu hình và dừng, bản không feedback vẫn có bộ đánh giá ngoài để chọn best-CV nhưng không được nhìn kết quả đó khi đề xuất.
- **Tác dụng lên quyết định:** đối chiếu kỳ vọng trước train, kết quả thực đo và kế hoạch tiếp theo; đánh giá việc cập nhật có căn cứ khi giả thuyết thất bại, tránh lặp vô ích và điều chỉnh giả định. Chỉ nhắc lại metric hoặc nói “đã học được” không chứng minh có ích.

Không dùng điểm rubric tốt để kết luận feedback tăng test nếu thực nghiệm không cho thấy điều đó. Nếu feedback chỉ giúp khả năng truy vết mà chưa giúp tối ưu, phải kết luận đúng phạm vi đó; yêu cầu về chất lượng chính vẫn chưa được đáp ứng.

### 3. Giải thích quyết định phải kiểm tra được

Mỗi quyết định cần có: bằng chứng từ những experiment nào → giả thuyết → hành động/cấu hình cụ thể → kỳ vọng có thể đối chiếu → phản hồi kết quả và cách cập nhật kế hoạch. Lưu giải thích trước khi chạy, không viết lại sau khi thấy outcome.

Dùng các chiều đã có trong [rubric](../docs/REASONING_RUBRIC.md): căn cứ, giả thuyết ML, ý định khớp cấu hình, cập nhật qua feedback, phân bổ lượt. Tách điểm tự động về schema/claim khỏi điểm chất lượng. ID hoặc kết luận do Python cung cấp không được tính là thành tích suy luận của LLM. Khi có thể, chấm phần giải thích trước khi xem outcome để giảm thiên lệch; ghi rõ người/AI chấm và giới hạn.

Đây là đánh giá lý do và hành vi quan sát được, không chứng minh suy nghĩ nội bộ của LLM. Không khẳng định mọi phương pháp tối ưu có sẵn đều là hộp đen; giá trị cần chứng minh là chuỗi quyết định có căn cứ và khả năng kiểm tra trong chính hệ thống này.

## Đầu ra và kiểm tra

- [Benchmark hệ thống hiện tại](../docs/MAIN_BENCHMARK_RESULTS.md): chưa chứng minh ưu thế chất lượng tổng thể.
- [Thử nghiệm v5](../docs/AGENT_V5_EXPERIMENT.md): Blood cải thiện nhưng ca khác còn hỗn hợp; chưa xác nhận độc lập, chưa thay bản chính.
- Cập nhật mục tiêu và nhật ký trong [ROADMAP](../ROADMAP.md); giữ nguyên rubric/protocol đã đóng băng của các benchmark cũ.

Đây là cập nhật tiêu chí, không có thí nghiệm mới, không cộng điểm hoặc đổi nhãn các kết quả cũ. Không phát sinh API; tổng ngân sách đã hạch toán vẫn 4,71180360/5 USD.

## Hạn chế và bước tiếp theo

Tiêu chí này là yêu cầu sản phẩm/nghiên cứu theo trao đổi với người dùng, không phải ngưỡng chuẩn trích từ một bài báo. Chưa có protocol xác nhận mới hoàn chỉnh: còn cần khóa dữ liệu tách riêng, số lần lặp và quy tắc kết luận phù hợp ngân sách.

Bước tiếp theo: thiết kế ablation kiểm soát và cách chọn cấu hình ổn định trên development; kiểm tra offline trước; sau đó khóa phiên bản/protocol để đo chất lượng và feedback. Không tiếp tục đổi thuật toán dựa trên test cũ rồi gọi đó là bằng chứng xác nhận. Không mở rộng chi phí ngoài tổng đã duyệt.
