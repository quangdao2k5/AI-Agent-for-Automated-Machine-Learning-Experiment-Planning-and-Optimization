Đề tài: AI Agent for Automated Machine Learning Experiment Planning and Optimization

1. Đã làm những gì, kết quả

- Kiểm tra xem việc cho GPT-5 mini xem kết quả các lượt trước có giúp chọn cách chạy tiếp tốt hơn không. Trên 3 bộ dữ liệu, với 24 lượt mỗi phiên, Agent được xem kết quả thắng 8/9 cặp và đạt macro-F1 trung bình 0,8341 trên tập kiểm tra, so với 0,7557 khi giấu kết quả.
- Xây dựng web để người dùng tải dữ liệu CSV, chọn chỉ số cần tối ưu và theo dõi Agent dựa vào số đo nào, đề xuất bước gì, chạy ra kết quả gì. Web dùng sáu trần chi phí.
- Chạy thử hai yêu cầu trên dữ liệu Breast Cancer. Phiên tìm cách phát hiện nhiều ca ác tính nhất với điều kiện Precision ≥ 90% chạy 24 cấu hình, tốn 0,00305 USD. Phiên yêu cầu Accuracy ≥ 80% đạt 97,51% trên dữ liệu dùng để chọn mô hình ngay lượt đầu, không tốn phí API.

2. Những vấn đề

- Ở 8/9 cặp, cả hai phiên chọn cùng một cấu hình mô hình. Khi dùng chung cách chọn điểm cắt để gán nhãn, mức chênh chỉ còn 0,0026 macro-F1. Lợi ích quan sát được chủ yếu đến từ bước chọn điểm cắt.
- Trong một phiên, GPT nói cấu hình cũ vẫn tốt nhất dù lượt 9 đã có điểm cao hơn. Trang xem lại đặt lời giải thích cạnh số đo để người xem đối chiếu.
- Trong phiên Breast Cancer, Precision đạt 91,03% khi chọn mô hình. Trên tập kiểm tra giữ riêng, chỉ 86,96% số ca được dự đoán ác tính là đúng, dưới mục tiêu 90%. Web hiển thị riêng hai kết quả.

3. Kế hoạch tuần sau

- Chấm các quyết định của Agent để kiểm tra độ chính xác của số liệu, lý do chọn bước tiếp theo và mức độ đạt kỳ vọng.
- Thử web với dữ liệu người dùng tải lên. Khi so sánh lại năm phương pháp, dùng dữ liệu mới và áp cùng cách chọn điểm cắt để gán nhãn.
