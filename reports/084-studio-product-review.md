# 084 — Nghiệm thu ML Studio trước khi dùng thử

Ngày 11/12/2026. **Có thể dùng Studio để trình diễn trọn một phiên**, từ tải CSV, chọn mục tiêu đến xem quyết định của Agent, điểm test và tải bản ghi. Đã kiểm tra hai phiên mới trên Chromium và mở lại hai phiên lịch sử ở máy chủ thực tế. Bản phục vụ dùng Agent 079. [Mở ML Studio trên máy](http://127.0.0.1:8765/) · [Kết quả kiểm tra trình duyệt](../artifacts/studio_product_review/browser.json)

## Những vấn đề đã sửa

| Khi người dùng thao tác | Vấn đề tái hiện được | Bản hiện tại |
|---|---|---|
| Tải CSV | Với tiêu đề hai cột và mỗi hàng ba ô, bộ đọc cũ vẫn nhận tệp rồi dùng ô đầu làm chỉ mục. | Báo số dòng, số ô và số cột mong đợi. Ô trống hợp lệ, trường có dấu phẩy hoặc xuống dòng trong ngoặc kép vẫn đọc được. |
| Chọn dữ liệu và mục tiêu | Nếu có nhiều cột hai lớp, biểu mẫu tự chọn cột cuối. Người dùng chỉ biết có đặc trưng chữ khi gửi yêu cầu chạy. Ngưỡng 0,801 hiển thị lại thành 0,80. | Người dùng chọn nhãn khi có nhiều ứng viên, thấy tên và lý do cần bỏ từng cột, thấy đúng ngưỡng đã nhập. Nút chạy cho biết điều kiện còn thiếu. |
| Xem quá trình | Ba quyết định GPT và toàn bộ lượt đo nằm ở hai danh sách tách biệt, khó theo dõi một đề xuất dẫn đến lượt nào. | Hiện lượt đo, quyết định rồi lượt đo kế tiếp theo thời gian. Mỗi mốc tìm kiếm có bằng chứng CV, kỳ vọng, lịch cấu hình và kết quả đối chiếu theo dữ liệu đã ghi. |
| Tìm lại kết quả | Hai phiên cùng tên dữ liệu khó phân biệt. Liên kết đến phiên không tồn tại bị thử lại nhiều lần. | Lịch sử có thời gian cập nhật, số cấu hình, mục tiêu và điểm test nếu đã có. Có thể tải JSON của phiên hoặc quay lại lịch sử khi liên kết sai. |

[Mã nhận dữ liệu và quản lý phiên](../scripts/studio_web.py) · [Giao diện](../web/studio/app.js)

## Đã kiểm tra đến đâu?

- **Trên trình duyệt**, tải CSV Iris hai lớp có thêm một cột nhị phân và một cột chữ. Chọn đúng nhãn, lớp dương, loại cột chữ rồi chạy. Phiên có mục tiêu và điều kiện phụ dừng ở lượt 1. Phiên tối đa hóa hoàn tất 24 lượt, có 3 quyết định và tải được JSON khớp với phiên đang xem. Đã kiểm tra lịch sử, tải lại trang, liên kết sai và màn hình rộng 1.280 px và 375 px. [Kết quả](../artifacts/studio_product_review/browser.json) · [Kịch bản có thể chạy lại với Playwright và Chromium](../scripts/check_studio_browser.py)
- **Qua HTTP**, cả bốn trường hợp đều trả đúng trạng thái và giữ kết quả đã đo. Phiên đạt mục tiêu chạy 1 lượt, phiên hoàn tất chạy 24 lượt, hai phiên mô phỏng lỗi GPT và hết ngân sách dừng ở lượt 8. Huấn luyện ML, tính CV và chấm 20 hàng test dùng mã thực. Phản hồi GPT được mô phỏng để tái tạo từng tình huống. Chi phí API đợt nghiệm thu là **0 USD**. [Bốn kết quả HTTP](../artifacts/studio_product_review/http.json)
- **Trên máy chủ ở cổng 8765**, đã mở lại hai bản ghi cũ (1 và 24 lượt), đối chiếu điểm trong lịch sử với chi tiết phiên và mở đủ sáu liên kết JSON minh chứng của demo Maternal. Bộ kiểm thử repo đạt **454/454**. [Đối chiếu lịch sử và liên kết](../artifacts/studio_product_review/legacy.json) · [Kiểm thử hồi quy dữ liệu đầu vào](../tests/test_studio_engine.py)

## Phạm vi và bước tiếp theo

Studio hiện phục vụ **phân loại hai lớp trên CSV UTF-8 tối đa 12 MiB, với các đặc trưng số**. Phiên mới dùng OpenAI thật cần API key có số dư. Đợt này kiểm tra phần mềm và khả năng truy vết. Số liệu so sánh chất lượng Agent nằm trong [báo cáo 083](083-studio-079-vs-082.md).

Bước tiếp theo là cho một người chưa dùng Studio tự chạy một CSV và chỉ ra ba điều từ màn hình kết quả: Agent đã chọn gì sau lượt 8, dựa vào số đo nào và nhóm thí nghiệm kế tiếp có đạt kỳ vọng hay không. Đây là phần cần người dùng xác nhận để chốt độ dễ hiểu khi báo cáo trực tiếp.
