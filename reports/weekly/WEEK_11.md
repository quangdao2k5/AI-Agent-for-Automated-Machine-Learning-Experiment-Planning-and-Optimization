Báo cáo tuần 11

Đề tài: AI Agent for Automated Machine Learning Experiment Planning and Optimization
Ngày báo cáo: 2026-12-13

1. Đã làm những gì, kết quả

- Hoàn thiện web để xem dự báo của Agent cạnh kết quả từng nhóm thí nghiệm và tải mô hình về dùng. Phiên demo trên Breast Cancer dự đoán đúng 110/114 mẫu kiểm tra.
- So sánh 5 phương pháp trên 3 bộ dữ liệu với cùng cách chọn ngưỡng phân loại. Agent được xem kết quả trước đạt macro-F1 trung bình 0,7912, thấp hơn mức 0,7965 khi ẩn kết quả.
- Thử cho Agent sửa kế hoạch, đề cử ứng viên và kết hợp nhiều mô hình. Trên 12 bài toán mới, bản kết hợp đạt 0,95074 khi có feedback và 0,94808 khi ẩn feedback.

2. Những vấn đề

- Agent thường bám theo mô hình đang dẫn đầu nên bỏ lỡ phương án khác. Trong 36 phiên kiểm tra, bản trên web chọn cùng mô hình và ngưỡng như phương pháp theo luật.
- Bản kết hợp chỉ hơn bản trên web 0,00057 macro-F1 và cải thiện trên 7/12 bộ dữ liệu, dưới mức yêu cầu 0,002 và 8/12 bộ. Vì vậy vẫn giữ bản hiện tại.

3. Kế hoạch tuần sau

- Dùng thử web với CSV mới, kiểm tra cách đọc quyết định của Agent và dùng mô hình tải về để dự đoán.
- Rà soát slide, chỉnh demo theo phản hồi và diễn tập trước buổi báo cáo cuối.
