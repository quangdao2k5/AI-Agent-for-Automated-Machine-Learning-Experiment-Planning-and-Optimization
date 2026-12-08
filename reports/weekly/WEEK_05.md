# Báo cáo tuần 5

**Đề tài:** AI Agent for Automated Machine Learning Experiment Planning and Optimization  
**Ngày báo cáo:** 16/10/2026

## 1. Đã làm những gì, kết quả

- Hoàn thiện memory lưu cấu hình tốt nhất, lịch sử, giả thuyết và kết quả; Agent đối chiếu feedback trước khi lập kế hoạch tiếp theo.
- Bổ sung kiểm tra số liệu viện dẫn với log và tiếp tục phiên bị ngắt; kiểm chứng dừng ở lượt 8 rồi chạy tiếp, giữ nguyên kết quả cũ.
- Pilot sau sửa chạy thành công 20/20 thực nghiệm trên Breast Cancer; best CV macro-F1 0,9738. Toàn bộ 164 kiểm thử đạt ([chi tiết](../010-week5-memory-feedback-resume.md)).

## 2. Những vấn đề

- Pilot đầu có đề xuất viện dẫn metric không hợp lệ và trùng cấu hình; đã siết schema theo memory từng lượt, chặn và phản hồi để Agent sửa.
- Agent có lần giải thích sai tác động của tham số `C`; số liệu được kiểm chứng nhưng diễn giải ML vẫn cần đánh giá riêng.

## 3. Kế hoạch tuần sau

- Xây baseline theo luật và ablation không nhận feedback để đánh giá giá trị của lịch sử thực nghiệm.
- Rà soát tính công bằng, tiêu chí đánh giá quyết định và điều chỉnh theo góp ý của giảng viên trước khi đóng băng benchmark.
