# Minh họa quyết định quan sát được khi chọn LLM

Đọc sau khi có kết quả, nhằm giải thích lỗi/điểm mạnh; không phải mẫu chấm rubric đầy đủ hay bằng chứng về suy nghĩ nội bộ. Các model đều dùng prompt và validator v4; không sửa luật giữa chừng.

## GPT-5 mini — phản hồi làm thay đổi hướng thử nghiệm

Trong Breast-w maximize, quyết định `ec1f1afad9bf` (kết quả thứ 10) nhận xét HistGradientBoosting trước đó không vượt incumbent và có dấu hiệu overfit. Agent chuyển sang Random Forest với cấu hình cụ thể, kỳ vọng kiểm tra khả năng mô hình hóa phi tuyến. Kết quả 0,974546 vượt incumbent LR 0,970391. Đây là ví dụ quan sát → giả thuyết → hành động → kết quả có thể đối chiếu; chưa chứng minh nguyên nhân cải thiện.

Đến quyết định `614be330bea5` (kết quả thứ 20), Agent tăng số cây Extra Trees từ 200 lên 400 sau khi Extra Trees cải thiện. Điểm vẫn là 0,978457, không tăng thêm. Lập luận giảm phương sai là giả thuyết hợp lý nhưng không được xác nhận bằng mức tăng CV trong lần này. Cả hai quyết định nằm trong tiền tố được phép theo trần mới.

[Bản ghi quyết định gốc](../grounded_stage3_v4/live/case_15_42_maximize/decisions.jsonl) · [Kết quả ML](../grounded_stage3_v4/live/case_15_42_maximize/results.jsonl).

## GPT-5.4 nano — đúng số liệu chưa đủ để phân bổ lượt tốt

Trên Madelon, bảy lượt ML mới đầu tiên đều là Logistic Regression; best vẫn chỉ quanh 0,54 trong khi target là 0,682070. Sau đó thử SVC, đạt 0,576253 và dừng vì không còn đủ dự phòng request trong trần 0,04 USD. Agent có chỉnh kế hoạch nhưng dành quá nhiều lượt vào một họ mô hình không đạt mức cải thiện cần thiết ở case này. Có thêm một cấu hình trùng bị chặn và một output thiếu claim cho ID đã trích dẫn. Không suy ra Nano luôn kém: trên Diabetes maximize, nó đạt điểm tốt nhất trong ba ứng viên.

[Quyết định Madelon](live/nano/case_1485_42_target_1/decisions.jsonl) · [Kết quả Madelon](live/nano/case_1485_42_target_1/results.jsonl).

## GPT-4.1 mini — phân biệt lỗi tuân thủ protocol với ý tưởng ML

Diabetes maximize dừng sau hai đề xuất sai nhãn hành động: `d8155837d331` và `57723e8675d9`. Incumbent vẫn là Logistic Regression, nhưng Agent đề xuất Random Forest và ghi `tune_hyperparameters` vì đang so với Random Forest vừa thử. Validator hiện hành so hành động với `proposal_reference` (incumbent), nên yêu cầu `switch_model` trong trường hợp này.

Cấu hình Random Forest ấy không tự nó nằm ngoài không gian ML; vấn đề là mốc tham chiếu/nhãn không khớp quy ước. Cả hai đề xuất bị chặn trước train; chi phí API vẫn tính. GPT-5.4 nano cũng gặp cùng loại lỗi khi muốn tune Extra Trees sau một thử nghiệm không vượt Random Forest incumbent. Vì vậy kết quả phản ánh mức tương thích của **model + prompt + validator hiện tại**, không đủ để khẳng định hai model không biết tối ưu ML. Nếu thay quy ước hành động hoặc prompt thì cần kiểm tra lại lựa chọn LLM.

[Quyết định Diabetes](live/mini41/case_37_42_maximize/decisions.jsonl) · [Quyết định Nano Breast-w](live/nano/case_15_42_maximize/decisions.jsonl).
