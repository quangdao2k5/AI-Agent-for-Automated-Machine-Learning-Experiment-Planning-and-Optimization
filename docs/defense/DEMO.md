# Kịch bản bảo vệ ML Studio

## Chuẩn bị trước giờ trình bày

- [Slide 11 trang](ML-Studio.pptx) có ghi chú cho người trình bày. [Báo cáo tổng kết](../../reports/088-project-handoff.md) liên kết tới bằng chứng gốc.
- Khởi động theo [README](../../README.md), mở [phiên mẫu 079](http://127.0.0.1:8765/#demo) trước khi chia sẻ màn hình. Không cần key để xem lại. Chi phí hiển thị là số đo lần chạy cũ.
- Nếu máy chủ chưa chạy được, mở [video dự phòng](ML-Studio-demo.mp4) hoặc dùng slide 9 và 10. Khi chia sẻ màn hình, chỉ chia sẻ cửa sổ trình duyệt hoặc PowerPoint.

## Trình bày trong khoảng 7 phút

**Phút 0–1 · Slide 1–3.** “Em xây dựng công cụ tìm mô hình cho dữ liệu bảng hai lớp. Với mỗi quyết định, người dùng có thể xem Agent được cung cấp bằng chứng gì, dự báo điều gì và Python đã kiểm tra dự báo ra sao.” Phân biệt lượt thử cấu hình ML với lần hỏi GPT.

**Phút 1–2 · Slide 4–5.** Nêu cách chia A/B, hai loại khoảng cải thiện và mục tiêu tối đa hóa. Giải thích cách tính 50 điểm đạt ngưỡng, 30 điểm cải thiện và 20 điểm thực thi. API có trần cho cả phiên.

**Phút 2–4 · Slide 6–8.** Nêu rõ ba ca thua ở Mammographic và phương án Random Forest mà Agent bỏ qua. Bản stacking cao hơn 079 trung bình 0,00057 nhưng chưa đạt tiêu chí thay thế. Nêu kết quả đọc 36 lời giải thích và đối chiếu với luật. Các bảng khác bộ dữ liệu cần đọc riêng.

**Phút 4–6 · Chuyển sang web.** Chọn “Xem phiên mẫu · 0 USD”. Đây là bản phát lại của một phiên thật. Đi từ đồ thị CV xuống “Diễn biến thực nghiệm”.

1. Mở lượt 1–8, chỉ ra LR khởi tạo. Sau lượt 8, Agent dự báo một biến thể LR đạt 0,970. Python đo được 0,97237.
2. Mở lượt 9–16, tìm lượt 10. SVC đã đạt 0,973305. Sau lượt 16, Agent đổi họ và dự báo biến thể SVC mới đạt 0,972.
3. Mở lượt 17–24. Biến thể SVC mới tốt nhất chỉ đạt 0,97099. Chỉ vào dòng Python đối chiếu kế hoạch trước. Hệ thống giữ cấu hình ở lượt 10. Trong nhóm ngưỡng hợp lệ lần này chỉ có 0,5.
4. Trở về đầu trang. Nêu 110/114 dự đoán đúng và macro-F1 test 0,96191. Hai đại lượng có cách tính riêng. Phiên mẫu cho tải JSON. Mở slide 10 để chỉ nút tải ZIP của phiên thật, hoặc mở một phiên hoàn tất trong lịch sử máy.

**Phút 6–7 · Slide 11.** “Đóng góp chính của em là hệ thống lưu và đối chiếu được mỗi quyết định với thực nghiệm tiếp theo. Trên những bộ đã kiểm tra, tác dụng của phản hồi đối với điểm test phụ thuộc cách chọn mô hình. Em chưa có bằng chứng 079 vượt quy tắc theo CV.”

## Câu hỏi thường gặp

**Nếu luôn giống luật thì cần GPT làm gì?** Ở 36 phiên hiện tại, luật cũng chọn cùng kết quả. GPT bổ sung dự báo và giải thích bằng ngôn ngữ tự nhiên. Chưa kiểm chứng người dùng hiểu nhanh hơn nhờ phần này. Nếu chỉ cần điểm và chi phí thấp, luật là đối chứng mạnh.

**Tại sao Agent thua nhánh ẩn phản hồi?** Trên Mammographic, Agent liên tục ưu tiên LR. Nhánh ẩn thử được biến thể Random Forest số 4 có điểm test tốt hơn. Chỉ quan sát này chưa đủ để kết luận ẩn phản hồi luôn tốt hơn.

**Vì sao Optuna có thể thua?** Dự án dùng thuật toán TPE của Optuna và ParameterSampler của scikit-learn trong cùng danh mục cấu hình. Tám lượt đầu đã cố định, chỉ còn 16 lượt tìm kiếm. Đây là phép so cách chọn cấu hình trong giới hạn đó. Các bộ AutoML đầy đủ có thể dùng phạm vi tính năng rộng hơn.

**Làm sao tránh rò rỉ dữ liệu?** Giữ riêng test, gom hàng trùng theo đặc trưng, huấn luyện tiền xử lý trong từng fold. Trên web, cần loại ID, cột lộ nhãn hoặc kết quả chỉ xuất hiện sau biến cố. Dữ liệu có thời gian hoặc nhiều dòng của một người cần cách chia phù hợp riêng.

**Có chắc giải thích đúng?** Schema và mã kiểm tra đối chiếu lựa chọn, bằng chứng và trạng thái dự báo. Văn bản vẫn có thể nhầm. Ví dụ Satimage 137 trong [báo cáo 086](../../reports/086-review-studio-079.md) cho thấy GPT nhầm điểm tốt nhất cả phiên với điểm tốt nhất nhóm mới.

**Tại sao chỉ chấm lời giải thích ở lượt 16?** Đây là mốc duy nhất vừa có kết quả của kế hoạch trước vừa còn quyền chọn hướng thí nghiệm. Kiểm tra cấu trúc và trạng thái bao gồm cả ba mốc.

**Còn chỉ số khác thì sao?** Web cho chọn macro-F1, accuracy, recall và precision. Trần và bằng chứng so sánh phương pháp được hiệu chỉnh trên macro-F1. Dùng chung trần cho các chỉ số khác là quyết định triển khai.

**API nhận gì?** Hệ thống gửi mục tiêu, các mã cấu hình, điểm CV tổng hợp và kế hoạch trước. CSV ở máy cục bộ. Các tệp mô hình có thể lưu mẫu huấn luyện, vì vậy không dùng dữ liệu cá nhân để trình diễn.
