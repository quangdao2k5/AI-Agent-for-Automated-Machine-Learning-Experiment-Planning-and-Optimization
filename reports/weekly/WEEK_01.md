# Báo cáo tuần 1

**Đề tài:** AI Agent for Automated Machine Learning Experiment Planning and Optimization  
**Ngày báo cáo:** 27/09/2026  
**Chi tiết kỹ thuật:** [Báo cáo 004](../004-week1-foundation-and-data.md)

## 1. Đã làm những gì, kết quả

- Tải và khảo sát 4 dataset UCI: cấu trúc, phân bố nhãn, giá trị thiếu và dữ liệu trùng.
- Dựng môi trường thực nghiệm; kiểm tra tên tham số, cấu hình cơ sở và hỗ trợ trọng số lớp của 8 model đã chọn.
- Chạy thử Logistic Regression trên Breast Cancer đạt macro-F1 CV **0,9738**; xác nhận chạy lại được và 3 kiểm tra tự động đều đạt.

## 2. Những vấn đề

- Dữ liệu có giá trị thiếu và mã hóa không đồng nhất; đã chuẩn hóa đầu vào, để imputation trong từng train fold.
- Phát hiện feature trùng; đã chia theo nhóm để tránh các dòng giống nhau xuất hiện ở cả train và validation/test.

## 3. Kế hoạch tuần sau

- Hoàn thiện module dữ liệu, lưu split/fold theo dataset và seed, kiểm tra không giao nhóm giữa các tập.
- Xây schema/validator và pipeline builder cho 8 model, kiểm soát tham số và preprocessing hợp lệ.
- Xây runner để train, đánh giá và lưu log; nghiệm thu chạy được cả 8 model và tái lập kết quả.
