# Báo cáo tuần 4

**Đề tài:** AI Agent for Automated Machine Learning Experiment Planning and Optimization  
**Ngày báo cáo:** 11/10/2026

## 1. Đã làm những gì, kết quả

- Tích hợp API OpenAI; Agent phân tích lịch sử, lập giả thuyết và đề xuất thực nghiệm tiếp theo trong không gian 8 mô hình.
- Hoàn thiện vòng lặp đề xuất → kiểm tra cấu hình → chạy mô hình → nhận phản hồi; lưu quyết định, kết quả và lượng token sử dụng.
- Chạy thành công 10/10 thực nghiệm trên Breast Cancer; CV macro-F1 tốt nhất đạt 0,9738. Toàn bộ 143 kiểm thử đạt ([chi tiết](../009-week4-llm-agent.md)).

## 2. Những vấn đề

- Các đề xuất của Agent chưa cải thiện điểm CV so với cấu hình Logistic Regression ban đầu; cần cải thiện cách sử dụng feedback và cập nhật kế hoạch.
- Lần chạy đầu bị lỗi kết nối API do môi trường hạn chế mạng; đã xử lý quyền truy cập và chạy lại phiên hoàn chỉnh.

## 3. Kế hoạch tuần sau

- Hoàn thiện memory: tổng hợp cấu hình tốt nhất, giả thuyết và kết quả; hỗ trợ tiếp tục phiên bị ngắt.
- Đối chiếu số liệu Agent viện dẫn với log thực tế; chạy phiên 20 lượt và phân tích cách Agent điều chỉnh kế hoạch sau feedback.
