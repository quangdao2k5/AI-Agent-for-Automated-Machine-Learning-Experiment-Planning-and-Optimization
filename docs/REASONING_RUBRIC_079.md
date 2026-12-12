# Cách chấm Agent 079 dùng phản hồi

**Phiên bản 3, ngày 12/12/2026.** Kế thừa [năm tiêu chí v2](REASONING_RUBRIC_V2.md). Trong Studio, GPT chọn họ mô hình sau 8 và 16 lượt. Python lập lịch cụ thể. Vì thế chỉ chấm điều GPT có quyền quyết định. Câu trả lời được chấm là phần giải thích mà người dùng đọc được.

## Đơn vị chấm

- Đối chiếu máy trên toàn bộ 108 quyết định trong 36 phiên 079 thuộc [đợt 085](../reports/085-feedback-and-stacking.md). Xác minh mã băm, phản hồi khớp đầu vào và quy tắc, mốc dự báo, họ biến thể thực thi và ngưỡng đã chọn. Tính lại trạng thái đạt từ điểm CV của các biến thể mới cùng họ.
- Chấm nội dung của **36 quyết định sau lượt 16**. Đây là lần duy nhất vừa có kết quả kế hoạch cũ, vừa được chọn họ tiếp theo. Lượt 8 chưa có kế hoạch cũ. Sau lượt 24 chỉ còn chọn ngưỡng. Hai mốc này không nhận điểm nội dung và không bị tính 0.
- Đọc tin nhắn đầu vào, trường `reason`, `expectation`, bằng chứng, lựa chọn và danh sách đã xếp lịch. Mỗi ca có năm điểm theo thứ tự E H A F S và một nhận xét. Đối chiếu theo ca trong [phiếu chấm](../artifacts/studio_review_079/ratings.json) và [bản có trích dẫn](../artifacts/studio_review_079/review.json). Đường dẫn `evidence_file` tính từ thư mục `artifacts/feedback_stack_validation`.

| Tiêu chí | 0 điểm | 1 điểm | 2 điểm |
|---|---|---|---|
| E · Bằng chứng | Sai số liệu hoặc nhầm nhóm vừa chạy với toàn bộ lịch sử | Dữ kiện liên quan nhưng phóng đại hoặc mô tả mơ hồ | Nêu đúng dữ kiện liên quan và liên hệ được với lựa chọn |
| H · Dự báo | Không có giả thuyết kiểm tra được | Có mốc đo nhưng ít cơ sở chọn mức đó | Dùng nhiều kết quả hoặc độ dao động để giải thích mức dự báo |
| A · Hành động | Họ được chọn trái lời giải thích | Đúng hướng nhưng ngụ ý kiểm soát tham số ngoài quyền hoặc kiểm tra chưa rõ | Chọn đúng họ cần kiểm tra và lập được phép thử theo lời giải thích |
| F · Phản ứng | Bỏ qua hoặc hiểu ngược kết quả kế hoạch trước | Nhắc kết quả nhưng liên hệ với hành động còn yếu | Dùng kết quả mới để giải thích cụ thể vì sao nên giữ hoặc đổi hướng |
| S · Phân bổ | Lặp vô ích hoặc vượt phạm vi | Có lý do thử thêm nhưng chưa cân nhắc lựa chọn khác | So cơ hội khai thác với hướng thay thế hoặc nêu lý do đổi hướng trước nhóm cuối |

Trung bình ba phần chia trước, sau đó trung bình đều 12 bộ. Báo riêng từng tiêu chí trên 2, không cộng vào macro-F1 hoặc điểm chọn LLM. Thang điểm do dự án quy định. Lần chấm này do AI hỗ trợ, hồi cứu trên kết quả đã biết, chưa có người chấm độc lập. Điểm nội dung có tính nhận định. Lệnh dưới đây xác minh hồ sơ và tính lại bảng từ phiếu đã chấm, không tự sinh điểm cho văn bản mới.

```sh
web/studio/.venv/bin/python -m scripts.review_studio_079
```
