# Báo cáo tuần 2

**Đề tài:** AI Agent for Automated Machine Learning Experiment Planning and Optimization  
**Ngày báo cáo:** 02/10/2026

## 1. Đã làm những gì, kết quả

- Xây dựng module dữ liệu, lưu split/fold và bộ kiểm tra cấu hình để kiểm soát model, tham số và preprocessing hợp lệ.
- Hoàn thiện pipeline và runner cho 8 model; lưu cấu hình, điểm train/CV, lỗi và thời gian của từng thực nghiệm.
- Kiểm tra 8/8 model trên Breast Cancer, tái lập kết quả Logistic Regression với macro-F1 CV **0,9738**; **65 test đạt** tại mốc tuần 2.

## 2. Những vấn đề

- Đầu vào gồm cột số, cột phân loại và giá trị thiếu; đã tách nhánh preprocessing, chỉ fit các phép biến đổi trong train fold.
- Tham số `probability` của SVC bị deprecated ở phiên bản thư viện đang dùng; đã bỏ khai báo tường minh và giữ mặc định không ước lượng xác suất.

## 3. Kế hoạch tuần sau

- Xây dựng Random Search và Optuna TPE trên cùng không gian 8 model, dùng chung runner và ngân sách thực nghiệm.
- Chạy pilot 20 lượt mỗi phương pháp, kiểm tra retry/timeout và lưu log từng phiên.
- Vẽ đường cong điểm validation tốt nhất theo số lượt, kiểm tra quy trình so sánh hai baseline.
