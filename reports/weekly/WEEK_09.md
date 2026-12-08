Báo cáo tuần 9

Đề tài: AI Agent for Automated Machine Learning Experiment Planning and Optimization
Ngày báo cáo: 29/11/2026

1. Đã làm những gì, kết quả

- Hoàn tất 54 phiên hiệu chỉnh và kiểm chứng trần chi phí. Cả 6 nhóm yêu cầu đạt tiêu chí thử nghiệm ban đầu.
- So sánh 3 LLM trên 8 bộ dữ liệu với 3 seed mỗi bộ theo trần mới. GPT-5.4 nano dẫn đầu với 74,33/100 điểm trên bộ phát triển.
- Kiểm chứng hai LLM đứng đầu trên bộ Raisin mới. GPT-5 mini nhỉnh hơn với macro-F1 test trung bình 0,860781 so với 0,860734, nên được chọn theo tiêu chí đã đặt. Chi phí tính vào ngân sách là 0,1162 USD.

2. Những vấn đề

- Hai LLM dẫn ở hai seed khác nhau trên Raisin và điểm trung bình gần như bằng nhau, nên lợi thế quan sát được rất nhỏ.
- Khi rà lại kết quả 5 phương pháp, Agent có feedback thấp hơn bản không feedback 0,00236 macro-F1 trên CV kiểm tra.
- Trong thử nghiệm từng bước, Agent có feedback chọn tinh chỉnh cấu hình đang dẫn đầu ở cả 12 quyết định.

3. Kế hoạch tuần sau

- Dùng log và kết quả CV đã lưu để xác định khi nào Agent nên tiếp tục tinh chỉnh và khi nào nên thử hướng khác.
- Kiểm tra bản cải tiến ở quy mô nhỏ, so sánh có và không có feedback trên cùng dữ liệu, seed và trần chi phí. Theo dõi macro-F1 cuối và cách Agent giải thích quyết định.
