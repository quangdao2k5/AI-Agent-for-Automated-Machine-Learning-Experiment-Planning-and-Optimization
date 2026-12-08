# Quy ước làm việc trong repo

## Phạm vi và điều kiện

- Đọc `ROADMAP.md` trước khi triển khai một đầu việc lớn.
- Project sinh viên năm cuối, làm cá nhân, MacBook M2 Pro, có API OpenAI.
- Chọn dataset theo độ phù hợp với dự án; không bị giới hạn ở Kaggle. Ưu tiên nguồn gốc rõ ràng và khả năng tái lập.
- Danh sách dữ liệu và quyết định liên quan nằm trong `docs/DATASETS.md`.
- Trọng tâm là reasoning dựa trên bằng chứng, lập kế hoạch experiment tiếp theo và cập nhật kế hoạch qua feedback. Thiết kế hiện hành nằm trong `docs/AGENT_DESIGN.md`.
- Bản đánh giá chính dự kiến có 8 model từ nhiều nhóm; 2–3 model chỉ dùng để dựng bản tích hợp ban đầu. Dùng registry/schema/validator để giới hạn hành động, không chỉ whitelist trong prompt.
- Mô hình ML chạy CPU, LLM gọi API; không yêu cầu GPU. Thời gian chạy là chỉ số chi phí, không phải trọng tâm đề tài hoặc lý do mặc định để thu hẹp model/dataset.

## Báo cáo hàng tuần

- Không dùng cụm “phí bảo thủ” hoặc “chi phí bảo thủ” trong báo cáo. Dùng “chi phí theo usage” và “chi phí tính vào ngân sách”; giải thích phần không giảm giá cache và khoản giữ lại cho request chưa rõ usage khi có.

- Người dùng yêu cầu tuần nào cũng báo cáo theo đúng ba mục: **Đã làm những gì, kết quả**; **Những vấn đề**; **Kế hoạch tuần sau**.
- Mẫu cố định: `reports/weekly/TEMPLATE.md`. Báo cáo từng tuần: `reports/weekly/WEEK_01.md`, `WEEK_02.md`, ...
- Báo cáo ngắn gọn: mỗi mục chỉ 2–3 ý, mỗi ý khoảng 1–2 dòng. Không thêm bảng hoặc mục con; số liệu/bằng chứng dài giữ ở báo cáo đầu việc.
- Báo cáo tuần dùng văn bản đơn giản để copy trực tiếp gửi giảng viên: không chèn liên kết, đường dẫn, chú thích kỹ thuật hoặc ký hiệu định dạng Markdown như heading/in đậm. Giữ tiêu đề, ba mục đánh số và các ý gạch đầu dòng.
- Giữ đúng ba mục chính; đưa số liệu ngắn vào mục tương ứng, không thay bằng mẫu báo cáo đầu việc. Liên kết minh chứng giữ ở báo cáo đầu việc và danh mục báo cáo.
- Chỉ ghi công việc thực hiện trong tuần ở mục kết quả; không tính lại việc chốt/đề xuất kế hoạch đã làm từ trước.
- Mục “Những vấn đề” chỉ nêu khúc mắc thực tế (lỗi, trở ngại, điểm cần làm rõ), có thể kèm cách xử lý. Không đưa việc chưa làm theo lộ trình vào mục này. Nếu không có khúc mắc, ghi rõ không phát sinh, không tạo vấn đề để đủ số ý.
- Hoàn thành và kiểm tra công việc trước khi viết kết quả; diễn đạt đúng phạm vi đã kiểm chứng. Không tự đánh dấu hoàn thành chỉ vì đã có tài liệu kế hoạch. Các giới hạn kỹ thuật chi tiết lưu trong báo cáo đầu việc.
- Báo cáo tuần phục vụ trình bày tiến độ; báo cáo đầu việc bên dưới lưu chi tiết kỹ thuật. Cập nhật cả danh mục báo cáo và roadmap.

## Báo cáo sau mỗi đầu việc lớn

Đây là yêu cầu của người dùng: mỗi khi hoàn thành một đầu việc lớn, tạo một bản báo cáo trong repo để người dùng đọc lại.

- Đầu việc lớn là một kết quả độc lập có thể kiểm tra: lập roadmap, lựa chọn dữ liệu, chuẩn bị dữ liệu, hoàn thành runner, baseline, Agent, benchmark hoặc phân tích kết quả. Không cần tạo báo cáo cho từng chỉnh sửa nhỏ.
- Trước khi kết thúc công việc, tạo `reports/NNN-ten-dau-viec.md` theo `reports/TEMPLATE.md`; chọn số tiếp theo từ danh mục hiện có.
- Viết bằng tiếng Việt, nêu kết quả chính trước, liên kết tới file và bằng chứng liên quan.
- Ghi rõ đã làm gì, lý do quyết định, cách kiểm tra và kết quả thực tế, hạn chế/chưa làm, bước tiếp theo.
- Phân biệt thông tin từ tài liệu nguồn, giả định, kế hoạch và số liệu đo thực tế. Không mô tả việc chưa chạy như đã kiểm chứng.
- Cập nhật danh mục `reports/README.md` và tiến độ liên quan trong `ROADMAP.md`. Chỉ đánh dấu hoàn thành checklist đã có đủ bằng chứng.
- Trong phản hồi cuối, cung cấp đường dẫn báo cáo vừa tạo.
- Khi thay đổi một quyết định đã báo cáo, cập nhật tài liệu hiện hành và ghi lại quyết định mới; giữ lịch sử để truy vết.

## Giới hạn công việc

- Target đánh giá phải có cấu hình chứng minh đạt được trong registry, trên đúng dữ liệu/fold/metric. Tìm thực nghiệm công khai có nguồn, kiểm tra toàn bộ pipeline rồi đo lại; không dùng accuracy công bố làm macro-F1, không tự đặt target bằng phần trăm khoảng cách tới 1. Giữ cấu hình lời giải ở evaluator, không gửi cho Agent. Target chưa có bằng chứng chỉ là giả thuyết, không dùng để kết luận Agent thất bại.
- Không tự mở rộng sang toàn bộ roadmap chỉ vì một đầu việc vừa hoàn tất.
- Không ghi API key vào mã nguồn, báo cáo hoặc log.
- Không khẳng định hiệu năng hoặc khả năng chạy trên phần cứng trước khi đo.
- Hiệu chỉnh ngân sách trước benchmark: tự tạo bộ yêu cầu đa dạng, phân nhóm bằng mục tiêu/metadata biết trước khi tối ưu, tách bộ hiệu chỉnh và xác nhận, rồi mới áp trần cho yêu cầu mới. Không lấy số lượt ML hoặc các bước của workflow làm loại yêu cầu.
- Ưu tiên chất lượng đáp ứng và reasoning có căn cứ, không chọn model chỉ vì rẻ. Có thể đổi model rẻ hoặc đắt hơn khi có bằng chứng chất lượng chưa đạt; phải giữ phiên bản và hiệu chỉnh lại. Đợt `request-policy-v1` được duyệt tối đa 5 USD, chạy theo giai đoạn; không tự tăng tổng ngân sách.
- Ngày 05/11/2026, người dùng duyệt riêng tối đa 5 USD cho đợt case mới có witness (`grounded-study-20261105-5usd`), chạy theo giai đoạn. Tính probe 0,00312575 USD vào đợt mới đúng một lần; giữ nguyên ledger/báo cáo cũ, không trừ chi phí `request_policy_v1/v2` vào hạn mức mới. Không tự tăng hạn mức mới.
