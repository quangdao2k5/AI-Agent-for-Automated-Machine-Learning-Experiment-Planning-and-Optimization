# 100 — Tách slide báo cáo và kịch bản demo trực tiếp

> Tài liệu lịch sử. [Bộ bảo vệ hiện hành gồm 18 slide và báo cáo cuối kỳ](102-targets-and-five-methods.md).

Ngày 16/12/2026 · Roadmap chuẩn bị bảo vệ Project III · Đã tách và kiểm tra hai phần

## Kết quả chính

Bộ tài liệu bảo vệ có ba thư mục. Thư mục 01 dùng để trình chiếu, thư mục 02 dùng khi mở web, thư mục 03 giữ báo cáo cuối kỳ và nguồn LaTeX. Phần trình bày gồm 14 slide, kết thúc bằng kết luận và hướng phát triển. Phần demo có kịch bản riêng với các đường dẫn tới phiên đã lưu.

## Công việc và quyết định

- Giữ nội dung bài toán, phạm vi, thiết kế, sáu trần API, cách chấm GPT-5.4 nano, cơ chế kiểm chứng và kết quả trên ba bộ dữ liệu. Thay ảnh biểu mẫu bằng mô tả đầu vào, đầu ra và ví dụ đặt mục tiêu.
- Chuyển toàn bộ thao tác giao diện và diễn giải phiên mẫu sang kịch bản demo. Hướng dẫn gồm cách mở hai tab, lời nói khi chuyển lượt và cách giải thích cảnh báo.
- Giữ nguyên báo cáo cuối kỳ 24 trang và [bộ 099](099-project-iii-final.md). Dùng tên mới cho slide để tránh ghi đè tệp PowerPoint đang mở.

## Đầu ra

| Phần | Tài liệu | Thời lượng gợi ý |
|---|---|---|
| Trình bày | PowerPoint · Slide PDF · Lời trình bày · Bản chỉnh sửa | 5–6 phút |
| Demo trực tiếp | Kịch bản PDF · Bản chỉnh sửa · [Mở lượt 17 trên máy](http://127.0.0.1:8765/#demo-steps/17) | 3 phút, có phương án 1 phút |

## Kiểm tra và bằng chứng

Kiểm tra PowerPoint có 14 slide và 14 trang ghi chú, không còn ảnh giao diện hay đường dẫn điều khiển demo. Kiểm tra số trang, thứ tự, bố cục bản PDF và các liên kết cục bộ trong kịch bản. Đối chiếu kết quả với [thực nghiệm ba bộ](093-studio-three-datasets.md) và [phiên mẫu](../web/studio/demo-steps.json).

Dùng Chromium mở trang tạo thực nghiệm và các lượt 5, 9, 17, 18, 19 của phiên mẫu trên máy. Nút Sau chuyển đúng từ 17 qua 18 đến 19. Lượt 18 hiển thị số báo nhầm giảm và số bỏ sót tăng nhẹ. Lượt 19 có cảnh báo nhầm chiều vì GPT mô tả giảm số vòng trong khi cấu hình thực thi tăng từ 100 lên 200. Phiên mẫu chỉ cho tải nhật ký JSON. Không tạo phiên hay gọi GPT mới.

## Hạn chế và việc chưa làm

Liên kết cục bộ cần ML Studio chạy trên máy trình bày. Thời lượng là gợi ý để tập nói. Chưa kiểm tra trên máy chiếu phòng bảo vệ.

## Bước tiếp theo

Trước khi trình bày, mở hai tab theo kịch bản. Nếu không truy cập được máy chủ, dùng các trang 18–20 và 23 theo bộ đếm của trình đọc PDF báo cáo cuối kỳ.
