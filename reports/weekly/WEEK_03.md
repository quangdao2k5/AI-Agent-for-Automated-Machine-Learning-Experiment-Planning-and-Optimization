# Báo cáo tuần 3

**Đề tài:** AI Agent for Automated Machine Learning Experiment Planning and Optimization  
**Ngày báo cáo:** 02/10/2026

## 1. Đã làm những gì, kết quả

- Hoàn thiện Random Search và Optuna TPE dùng chung runner, không gian 8 model, ngân sách và cơ chế retry/timeout.
- Chạy pilot Adult 10 lượt mỗi phương pháp trước sửa lỗi; sau sửa, chạy lại Breast Cancer 20/20 lượt mỗi phương pháp, best macro-F1 CV 0,9738.
- Rà soát, sửa lỗi dữ liệu, Optuna và quản lý phiên; bộ kiểm thử sau sửa có **108 test đạt**.

## 2. Những vấn đề

- Optuna ghép trial/kết quả chưa đúng và có thể bỏ lại trial khi retry; đã sửa vòng đời đề xuất và phản hồi kết quả.
- Log các lần chạy bị nối vào phiên cũ; đã tách định danh phiên và chặn ghi vào phiên đã tồn tại.
- Timeout cũ không bao phủ toàn bộ thực nghiệm; đã chuyển sang worker process và kiểm tra cơ chế dừng khi quá hạn.

## 3. Kế hoạch tuần sau

- Tích hợp API LLM, cung cấp thống kê tập phát triển, lịch sử kết quả và danh mục hành động hợp lệ.
- Thiết kế đầu ra gồm quan sát, giả thuyết, cấu hình tiếp theo và kế hoạch cập nhật theo feedback.
- Chạy phiên Agent 10 thực nghiệm trên Breast Cancer, kiểm tra cấu hình và lưu quyết định cùng kết quả.
