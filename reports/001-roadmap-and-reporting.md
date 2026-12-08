# 001 — Roadmap 10 tuần và quy ước báo cáo

**Ngày:** 26/09/2026  
**Liên quan roadmap:** lập kế hoạch tổng thể  
**Trạng thái:** hoàn thành tài liệu kế hoạch và quy ước báo cáo; chưa hoàn thành tuần 1.

**Cập nhật sau báo cáo:** phạm vi ba model ban đầu đã được thay bằng thiết kế registry tám model và trọng tâm lập kế hoạch trong [báo cáo 003](003-agent-planning-and-model-registry.md). Nội dung bên dưới giữ lịch sử tại thời điểm lập kế hoạch.

## Kết quả chính

Đã lưu roadmap 10 tuần vào repo, có checklist, đầu ra và tiêu chí hoàn thành từng tuần. Đã bổ sung quy ước tạo báo cáo sau mỗi đầu việc lớn theo yêu cầu người dùng.

## Công việc và quyết định

- Điều chỉnh phạm vi cho một sinh viên, MacBook M2 Pro và API LLM: tabular binary classification, mô hình CPU, một Agent.
- Sắp xếp thứ tự runner → baseline → Agent → benchmark → demo/báo cáo.
- Đặt mốc đóng băng cuối tuần 6 và dành tuần 7–8 cho thực nghiệm/phân tích.
- Thiết kế so sánh Random Search, Optuna, baseline theo luật, Agent đầy đủ và ablation không feedback.
- Ghi yêu cầu báo cáo vào `AGENTS.md` để các lần làm việc sau tiếp tục áp dụng, đồng thời liên kết quy ước trong roadmap.

## Đầu ra

- [ROADMAP.md](../ROADMAP.md): toàn bộ kế hoạch.
- [README.md](../README.md): điểm truy cập tài liệu.
- [AGENTS.md](../AGENTS.md): yêu cầu làm việc và báo cáo.
- [Danh mục báo cáo](README.md) và [mẫu báo cáo](TEMPLATE.md).

## Kiểm tra và bằng chứng

- Roadmap có đủ 10 tuần và 10 liên kết điều hướng tương ứng đã được kiểm tra ở bước tạo tài liệu.
- Các checklist chưa có bằng chứng thực hiện vẫn để trống; lập kế hoạch không đồng nghĩa triển khai xong hệ thống.
- Đây là đầu việc tài liệu, không có kết quả chạy ML hoặc API để báo cáo.

## Hạn chế và việc chưa làm

- Mức 15–20 giờ/tuần là giả định, người dùng chưa xác nhận số giờ thực tế.
- Ngân sách 20 experiment, ba lần lặp và quy mô benchmark cần kiểm tra tài nguyên trước khi chốt.
- Chưa dựng môi trường, runner, baseline hoặc Agent.

## Bước tiếp theo

1. Lưu quyết định chọn dữ liệu và nguồn vào repo.
2. Tải, kiểm tra dữ liệu và lập báo cáo chuẩn bị dữ liệu riêng.
3. Tiếp tục chốt các model và giao thức đánh giá trong tuần 1.
