# 097 — Báo cáo và slide theo phiên kiểm chứng từng lượt

> Tài liệu lịch sử. [Bộ bảo vệ hiện hành gồm 18 slide và báo cáo cuối kỳ](102-targets-and-five-methods.md).

Ngày 16/12/2026 · Chuẩn bị bảo vệ Project III · Hoàn tất bản để duyệt

## Kết quả chính

Bản này từng gồm slide PDF, báo cáo cuối kỳ, PowerPoint có ghi chú và nguồn LaTeX.

Cả hai tài liệu dùng phiên Taiwanese Bankruptcy của v1. Trong 6.819 doanh nghiệp, 220 trường hợp phá sản. Dự đoán mọi doanh nghiệp đều an toàn cũng cho độ chính xác 96,8%. Ví dụ này dẫn đến lựa chọn Macro-F1 và câu hỏi quan trọng khi xem kết quả. Nếu điểm tăng thì số ca bỏ sót có giảm không?

## Công việc và quyết định

| Nội dung | Slide | Báo cáo |
|---|---|---|
| Bài toán, mục tiêu và giới hạn 24 lượt | 1–4 | Mục 1–3 |
| Chọn tối đa bốn họ theo CV, chọn một thay đổi và dự báo | 4–5 | Mục 3.2–3.3 |
| Lý do đổi hướng và kiểm tra dự báo ở lượt 18 | 6–7 | Mục 6.2, Phụ lục A |
| Chọn lượt 19, phân biệt điểm CV với điểm kiểm tra | 8 | Mục 6.3 |
| So sánh 079, v1, quy tắc chọn đầu tiên và thử nghiệm v2 | 9–11 | Mục 5.9–5.10 và 7 |
| Sáu trần API, chọn LLM, kết quả năm phương pháp và chấm phản hồi bản cũ | 12–16 | Mục 4 và 5.1–5.8 |

Sau tám lượt khảo sát, Python lập lại danh sách trước mỗi lượt. HGB được chọn ở lượt 9–23 và Extra Trees ở lượt 24. Lượt 18 tăng số lá từ 31 lên 63 so với lượt 9. Ở ngưỡng 0,03, Macro-F1 tăng 0,00202 nhưng số ca bỏ sót trung bình tăng từ 75,33 lên 75,67. Đến lượt 19, tăng số vòng lặp tối đa lên 200 đưa điểm CV lên 0,73882. Điểm kiểm tra cuối là 0,77465.

## Đầu ra

- Kịch bản 7 phút và hỏi đáp theo 11 slide chính và 5 slide phụ lục. [Lượt 18 trên máy cục bộ](http://127.0.0.1:8765/#demo-steps/18) dùng bản ghi đã lưu.
- Báo cáo XeLaTeX có 32 trang, 19 bảng, 8 hình và 14 tài liệu tham khảo. Phụ lục và đồ thị dùng đủ 24 lượt.
- Có thể tra cứu slide cũ trong Git tại `d6326663:docs/defense/ML-Studio.pptx`. Giữ [video 079](../docs/defense/ML-Studio-demo.mp4) và báo cáo 14/12 để tra cứu lịch sử.

## Kiểm tra và bằng chứng

- Giải nén gói nguồn vào thư mục trống rồi biên dịch XeLaTeX ba lần. Nhật ký cuối không có cảnh báo, tràn dòng hay ký tự thiếu. Kiểm tra 89 liên kết nội bộ trong PDF và rà bố cục cả 32 trang.
- Kiểm tra cấu trúc PowerPoint, mở lại tệp bằng công cụ tạo slide và xuất PDF bằng LibreOffice. Kiểm tra 16 trang, 16 phần ghi chú và 10 bảng có thể chỉnh sửa.
- Đối chiếu ngưỡng và bốn chỉ số của 24 lượt với [bản ghi web](../web/studio/demo-steps.json). So các điểm kiểm tra trên slide và báo cáo với [chín phiên 093](evidence/093-three-datasets.json), [thử nghiệm 095](095-studio-adaptive-feedback.md) và [đối chiếu lỗi 096](096-studio-cutoff-and-error-checks.md).

## Hạn chế và việc chưa làm

Đợt này dùng số liệu đã lưu, không gọi lại GPT hay huấn luyện thêm. Điểm trung bình 0,82732 của v1 và 0,81760 của 079 chỉ phản ánh ba bộ với một lần chia mỗi bộ. Hai phiên bản khác cả lịch ra quyết định và quy tắc chọn ngưỡng. Tài liệu giữ riêng phần so sánh năm phương pháp trước đây. Video cũ vẫn minh họa Breast Cancer theo bản 079. Chưa chạy trình chiếu trên máy chiếu của phòng bảo vệ.

## Bước tiếp theo

Duyệt slide 3–8 cùng Mục 6, sau đó tập chuyển từ slide 7 sang phiên mẫu và trở lại slide 8. Khi đánh giá nghiên cứu tiếp, dùng nhiều lần chia trên dữ liệu mới và chỉ thay quyền xem phản hồi giữa hai nhánh.
