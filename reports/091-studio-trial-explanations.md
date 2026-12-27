# 091 · Giải thích từng lượt và trần API trong ML Studio

Ngày 15/12/2026 · Tiếp nối phần nghiệm thu giao diện của tuần 11

## Kết quả chính

Chọn một điểm trên biểu đồ để xem kết quả nào đã dẫn đến lượt thử, cấu hình thay đổi ra sao, kết quả có thay thế mô hình dẫn đầu hay không và bước tiếp theo. Có thể mở lý do gốc của GPT và số liệu dùng để kiểm tra dự báo. Giao diện đọc lại phiên đã lưu, không gọi thêm GPT.

## Công việc và quyết định

- Lượt 1–8 so sánh các họ mô hình theo lịch cố định. Sau lượt 8 và 16, GPT chọn một cấu hình làm mốc. Python ưu tiên họ này rồi xếp xen kẽ tối đa ba họ khác theo thứ hạng CV. Các lượt trong nhóm tuân theo lịch đã xếp.
- Khi chốt kết quả, Studio giải thích cách xử lý đồng hạng và tách việc chọn mô hình khỏi bước chọn ngưỡng. Tập test chỉ dùng sau khi đã chốt.
- Trần API hiển thị theo cả phiên. Nhóm A có tối đa 30 đặc trưng, không có giá trị thiếu và mỗi lớp chiếm ít nhất 20% tập phát triển. Các trường hợp còn lại thuộc nhóm B. Hai nhóm kết hợp với ba loại mục tiêu để xác định trần.

## Đầu ra

[Giao diện](../web/studio/app.js) · [Bố cục](../web/studio/app.css) · [Kiểm thử trình duyệt](../scripts/check_studio_browser.py) · [Quy tắc xếp lịch](../scripts/studio_engine.py) · [Điều kiện phân nhóm](../scripts/grounded_groups.py)

## Kiểm tra và bằng chứng

- Phiên Banknote trên máy có 4 đặc trưng, lớp ít gặp chiếm 44,48% tập phát triển. Mục tiêu tìm điểm cao nhất thuộc nhóm A với trần 0,036 USD. Lượt 6 đạt Macro-F1 bằng 1,0000. Sau lượt 8, GPT chọn SVC ở lượt 6 làm mốc. Lượt 9 đổi C từ 1 lên 10. Các lượt 6, 9 và 17 đồng hạng nên giữ lượt 6. Đã bấm thử cả 24 điểm và mở hai phiên lịch sử cũ.
- Với [phiên mẫu Breast Cancer](../artifacts/studio_release/demo.json), chọn lượt 17 để xem GPT chuyển từ Logistic Regression sang SVC sau lượt 16. Biến thể SVC mới tốt nhất đạt 0,97099, thấp hơn dự báo 0,972. Studio giữ SVC ở lượt 10.
- 19 kiểm thử Studio đạt. Chạy `python -m scripts.check_studio_browser` với Chromium ở chiều rộng 1280 và 375 px. Đã kiểm tra sáu nhóm ngân sách bằng dữ liệu kiểm thử, thao tác bàn phím, lịch sử, phiên 1 và 24 lượt, tải JSON và ZIP. Ba phản hồi GPT trong bài kiểm thử được mô phỏng. Chi phí API phát sinh cho đợt sửa này là 0 USD.

## Hạn chế và việc chưa làm

Đây là thay đổi cách trình bày của phiên bản 079. Mô tả từng lượt dựa trên quy tắc và dữ liệu đã ghi. GPT quyết định theo nhóm. Phiên cũ thiếu lịch đã xếp sẽ hiển thị giới hạn này. Kết quả kiểm thử tự động trên Chromium chưa xác nhận trải nghiệm trên Safari.

## Bước tiếp theo

Khi trình bày, dùng Banknote để giải thích trường hợp giữ cấu hình đồng hạng và Breast Cancer để minh họa việc đổi hướng rồi kiểm tra dự báo.
