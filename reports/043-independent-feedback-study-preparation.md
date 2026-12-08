# 043 — Chuẩn bị kiểm chứng độc lập tác dụng feedback

**Ngày:** 17/11/2026  
**Liên quan roadmap:** đánh giá chất lượng và tác dụng feedback sau chẩn đoán v5  
**Trạng thái:** hoàn thành dữ liệu, ma trận, bộ chạy và kiểm thử; đang thực nghiệm, chưa công bố điểm test.

**Cập nhật 18/11:** thực nghiệm đã kết thúc; xem [báo cáo 044](044-independent-feedback-benchmark-results.md). Nội dung bên dưới giữ trạng thái chuẩn bị ngày 17/11, không phải kết luận cuối.

## Kết quả chính

Đã chuyển từ chẩn đoán trên test cũ sang bộ kiểm chứng mới: 3 dataset × 3 seed, hai lần lặp cho mỗi nhánh LLM có/không feedback. Có 36 phiên LLM, 27 phiên baseline CPU và 9 kết quả LR khởi tạo dùng chung. 9/9 LR development thành công; 17 kiểm thử đạt.

Người dùng yêu cầu chạy đủ thiết kế, không thu hẹp theo phần tiền còn lại của đợt cũ. Sau khi xem ma trận và tổng hạn mức, người dùng xác nhận chạy trong trần từng case. Tổng hạn mức của đúng 36 phiên là 3,564 USD, không cộng dự phòng; ledger đợt cũ giữ nguyên.

## Công việc và quyết định

- Haberman (OpenML 43), PC1 (1068), Climate crashes (1467): dữ liệu mới đối với các đợt sửa Agent vừa qua, chọn để có ba miền ứng dụng và khác biệt số đặc trưng/mất cân bằng lớp. Chọn trước khi đo LR; không chọn theo mức thắng của Agent.
- Dùng mô tả nguồn để bỏ ID V1/V2 của Climate và chuyển năm phẫu thuật Haberman thành số. Kiểm tra checksum nguồn; nhóm các hàng trùng đặc trưng trước khi chia để tránh rò rỉ.
- Hai nhánh dùng cùng prompt/schema/chính sách khám phá/validator/trần/cách chọn cuối. Chỉ kết quả thí nghiệm được cấp cho LLM khác nhau. Baseline Random, TPE và theo luật được áp cùng quy trình xác nhận shortlist trên development.
- Giữ GPT-5 mini snapshot đang được lựa chọn; không mở thêm đợt chọn model. Mỗi phiên tối đa 24 lượt ML, có tính LR khởi tạo; cộng riêng tối đa 6 thí nghiệm CV xác nhận ứng viên. Phần thêm này áp dụng cho tất cả phương pháp.
- Có lưu raw response trước khi chạy ML, kiểm tra cấu hình thực thi gắn với response, tiếp tục CPU không gọi lại API. TPE nhận lại kết quả cache khi đề xuất cấu hình tương đương, thay vì gán sai thành một thất bại ML.

## Đầu ra

- [Thiết kế và bảng chi phí](../docs/MATCHED_FEEDBACK_STUDY.md), [ma trận 63 phiên](../artifacts/matched_feedback_v1/matrix.json), [xác nhận phạm vi chạy](../artifacts/matched_feedback_v1/authorization.json).
- [Dữ liệu và metadata](../artifacts/matched_feedback_v1/sources/), [LR development](../artifacts/matched_feedback_v1/initial/), [kiểm chứng preflight](../artifacts/matched_feedback_v1/preflight_verification.json).
- [Bộ chạy LLM](../scripts/run_matched_feedback.py), [baseline CPU](../scripts/run_matched_baselines.py), [kiểm tra trace](../scripts/audit_matched_study.py), [khóa lựa chọn](../scripts/confirm_matched_selections.py), [đánh giá test](../scripts/evaluate_matched_study.py).

## Kiểm tra và bằng chứng

17 kiểm thử bao gồm chống lộ metric vào nhánh không feedback, prompt/schema giống nhau, chặn bằng chứng sai, khôi phục sau ngắt mà không gọi lại API, replay cả ba baseline, phân bổ ledger không chồng lấn, không lấy best repeat hoặc bỏ lỗi khỏi trung bình, và chặn test trước khi đủ lựa chọn.

9 LR đầu tiên đều chạy thành công trên development. Đây là kiểm tra tích hợp dữ liệu/runner, không phải bằng chứng Agent đã tốt lên. Đơn giá trong cấu hình đã đối chiếu [OpenAI Pricing](https://developers.openai.com/api/docs/pricing); dùng để quy đổi usage, không gọi đó là hóa đơn thực tế.

## Hạn chế và việc chưa làm

Chưa hoàn tất 63 phiên và chưa đánh giá test. Chưa kết luận có lợi ích feedback. Ba dataset là quy mô kiểm chứng của dự án, không phải cỡ mẫu có bảo đảm thống kê từ tài liệu; các seed không độc lập như những dataset khác nhau. Climate kiểm tra mẫu mới trong cùng hỗn hợp ensemble, không chứng minh khái quát sang ensemble mới.

Thiết kế ma trận, số lần lặp và shortlist là lựa chọn của dự án. Nguồn OpenML cung cấp dữ liệu/mô tả/checksum; không dùng nguồn đó để khẳng định họ đã chứng minh Agent hoặc quy tắc này tốt.

## Bước tiếp theo

Hoàn thành cặp đầu, audit kỹ thuật rồi chạy toàn bộ phần còn lại trong trần. Khóa lựa chọn của cả 63 phiên trước khi mở test. Báo cáo mọi kết quả theo dataset/seed/lần lặp, so sánh đủ LR/Random/theo luật/TPE và hai nhánh LLM; giữ cả trường hợp kém đi hoặc thất bại.
