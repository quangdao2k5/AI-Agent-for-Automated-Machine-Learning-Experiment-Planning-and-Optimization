# 099 — Tổng kết Project III với giải pháp kiểm chứng từng lượt

> Tài liệu lịch sử. [Bộ bảo vệ hiện hành gồm 18 slide và báo cáo cuối kỳ](102-targets-and-five-methods.md).

Ngày 16/12/2026 · Roadmap chuẩn bị bảo vệ Project III · Đã hoàn thành tài liệu trình bày và bản nộp

## Kết quả chính

Bộ tài liệu tổng kết gồm 18 slide, báo cáo 24 trang, mã nguồn LaTeX và kịch bản. Bài trình bày giới thiệu bài toán chọn thí nghiệm tiếp theo, cách ML Studio giải quyết, kết quả trên ba bộ dữ liệu và một phiên minh họa.

Cách kiểm chứng từng lượt đạt Macro-F1 trung bình **0,82732** trên tập kiểm tra. Đây là trung bình cao nhất trong các phương án dự án đã thử trên cùng ba bộ với seed 42. Kết luận áp dụng cho phép đo này.

## Công việc và quyết định

- Slide 1–7 giới thiệu bài toán, mục tiêu, cách đánh giá trên tập phát triển, tám họ mô hình và vai trò của Python và GPT.
- Slide 8–12 trình bày sáu trần, tiêu chí đánh giá GPT-5.4 nano và cách kiểm chứng một thay đổi. Sau tám lượt đầu, Python cập nhật danh sách tối đa bốn họ trước mỗi lượt. GPT chọn một thay đổi, giải thích và dự báo tác động.
- Slide 13 trình bày kết quả và chi phí của phương án đang dùng. Slide 14–17 minh họa cách Agent dùng phản hồi trên Taiwanese Bankruptcy. Slide 18 tổng kết đóng góp và hướng phát triển.
- Báo cáo giữ cơ sở phương pháp, thiết kế, kết quả của giải pháp đã chọn và nhật ký 24 lượt. Lịch sử nghiên cứu vẫn có trong các báo cáo đầu việc và [bộ trình bày 098](098-project-iii-defense.md).

## Đầu ra

- PowerPoint có ghi chú · Slide PDF · Kịch bản 7 phút và hỏi đáp
- Báo cáo PDF · Nguồn LaTeX đóng gói · [Tệp chính](../docs/report/tong-ket/main.tex)

## Kiểm tra và bằng chứng

- Kiểm tra trần và thang điểm theo [058](058-six-group-cap-validation-results.md) và [060](060-matched-llm-selection-v4.md). Tính lại trung bình từ [bản ghi 093](evidence/093-three-datasets.json) và kiểm tra phạm vi kết luận theo [093](093-studio-three-datasets.md) và [095](095-studio-adaptive-feedback.md).
- Ba phiên tương ứng với 72 lượt ML, 48 lần gọi GPT, tổng chi phí tính vào ngân sách 0,03722640 USD. Ở ngưỡng gốc, 8 thay đổi làm Macro-F1 tăng, 3 giữ nguyên và 37 làm giảm điểm. Đã đối chiếu ví dụ lượt 17–19 với [phiên mẫu](../web/studio/demo-steps.json) và [phân tích lỗi](096-studio-cutoff-and-error-checks.md).
- Kiểm tra PowerPoint có 18 trang ghi chú, sáu bảng và một biểu đồ có dữ liệu nhúng. Xuất slide sang PDF bằng LibreOffice và xem lại từng trang. Giải nén gói nguồn, biên dịch ba lần với XeLaTeX, so sánh văn bản từng trang với PDF nộp. Cả 24 trang khớp, không có tham chiếu chưa giải quyết.

## Hạn chế và việc chưa làm

Sử dụng kết quả đã lưu. Đợt chuẩn bị tài liệu không phát sinh lần gọi API mới. Mỗi bộ được đánh giá với một cách chia. Chưa thể suy ra hiệu quả trên mọi dữ liệu hoặc tách riêng tác dụng của phản hồi. Chưa chạy thử trên máy chiếu của phòng bảo vệ.

## Bước tiếp theo

Dùng ghi chú để tập trình bày. Khi không mở được trang web, có thể dùng biểu đồ và ảnh chụp ở slide 15–17 để trình bày quyết định của Agent.
