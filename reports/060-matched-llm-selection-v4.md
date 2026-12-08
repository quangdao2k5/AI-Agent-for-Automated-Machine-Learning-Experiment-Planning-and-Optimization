# 060 — Bổ sung benchmark chọn LLM cùng Agent v7 và trần v4

**Ngày:** 2026-11-29  
**Liên quan roadmap:** lựa chọn LLM sau xác định sáu trần  
**Trạng thái:** hoàn tất ma trận và audit.

## Kết quả chính

**GPT-5.4 nano low đạt 74.33/100, đứng đầu trên ma trận development đã khóa.** Hoàn tất 48 phiên đối chứng và dùng lại 24 phiên GPT-5 mini. [Bảng điểm và số liệu theo sáu nhóm](../docs/LLM_SELECTION_BENCHMARK.md).

GPT-5.4 nano low hơn GPT-5 mini low 0.60 điểm. Chênh lệch theo tiêu chí là T -1.39, G +0.25 và V +1.74. Điểm dẫn đầu thuộc bộ development đã dùng để hiệu chỉnh trần. Cần kiểm chứng trên dataset khác để đánh giá mức độ ổn định.

## Công việc và quyết định

- Dùng toàn bộ 8 dataset × 3 seed trong danh mục 059, không chọn case theo thắng/thua. Khóa T50/G30/V20 và cách cân bằng bốn nhóm Target/hai profile Maximize trước API.
- Cùng Agent v7/repair và 9-fold cho ba model. Dùng lại các tiền tố GPT-5 mini; chạy mới hai đối chứng theo ba giai đoạn, giữ lỗi và request bị từ chối.
- Mỗi mục tiêu áp trần riêng, dừng trước request không đủ tiền; dùng chung quỹ đạo giúp tránh gọi lại cùng phần đầu. Không cộng tiền dự phòng cố định hoặc nâng cap sau khi thấy kết quả.

## Kiểm tra và kết quả thực tế

- 7 kiểm thử dừng và cân bằng điểm đạt. Audit kiểm tra 72 phiên, 1662 response, 3 request chưa rõ usage, 1491 action và 4473 khối CV.
- Nano trên MAGIC seed 2026 có một timeout sau 17 lượt ML gồm LR. Giữ 0.00643460 USD cho request chưa rõ usage và đóng phiên theo trần vì chỉ còn 0.00210135 USD. Tính request này là một attempt chưa thực thi trong V. [Biên nhận đóng phiên](../artifacts/model_selection_v4/timeout_close/nano/1120_2026/complete.json).
- GPT-5.4 nano low trên Spambase seed 137 tiếp tục từ kết quả đã lưu sau timeout. Giữ 0.00666960 USD trong trần và tính cả request này khi chấm V. Phiên kết thúc với 24 lượt ML gồm LR.
- GPT-5.4 nano low trên Spambase seed 2026 tiếp tục từ kết quả đã lưu sau timeout. Giữ 0.00555420 USD trong trần và tính cả request này khi chấm V. Phiên kết thúc với 24 lượt ML gồm LR.
- Bộ audit ban đầu so cả timestamp tự sinh khi dựng lại ExperimentResult nên báo khác dù số đo khớp. Bản audit_checked chỉ bỏ timestamp khỏi phép so, vẫn đối chiếu tất cả metric/cấu hình/lỗi/thời gian đo; không đổi runtime, contract hoặc kết quả thực nghiệm.
- Chi phí mới 2.08343857 USD usage; 2.21043105/2.778 USD ngân sách. Chi phí GPT-5 mini lịch sử không cộng lần hai.

## Đầu ra

- [Benchmark đầy đủ](../docs/LLM_SELECTION_BENCHMARK.md), [protocol](../docs/LLM_SELECTION_V4_PROTOCOL.md), [cấu hình chọn model v4](../configs/selected_llm_v4.json).
- [Số liệu](../artifacts/model_selection_v4/analysis.json), [audit](../artifacts/model_selection_v4/all_audit.json), [kiểm tra bốn phiên đầu](../artifacts/model_selection_v4/pilot_audit.json), [sửa bộ audit](../artifacts/model_selection_v4/auditor_correction.json).

## Hạn chế và bước tiếp theo

- Đây là screening development; cap đã fit bằng GPT-5 mini trên dữ liệu này. Chưa chứng minh ưu thế tổng quát/ý nghĩa thống kê hoặc reasoning tốt nhất. Không gọi nhiều target chung quỹ đạo là nhiều phiên độc lập.
- Giữ runner và kết quả năm phương pháp lịch sử; chỉ lưu cấu hình lựa chọn mới. Sau đó khóa hệ thống, chấm feedback bằng rubric và xác nhận trên dữ liệu chưa dùng phát triển.
