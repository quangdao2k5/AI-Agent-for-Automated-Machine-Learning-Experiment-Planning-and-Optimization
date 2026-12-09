# 078 — Agent có dùng kết quả vừa đo để quyết định bước tiếp theo?

Ngày 09/12/2026. Trong hai ca mà báo cáo 077 phát hiện GPT gọi nhầm cấu hình dẫn đầu, GPT-5 mini đã đọc đúng thứ hạng và kết quả của dự báo cũ ở cả hai lần kiểm tra lại. **Một ca giữ hướng, một ca đổi hướng.** Hai lần gọi API tốn tổng cộng **0,00255925 USD**. [Các quyết định cũ](077-feedback-decision-review.md)

## Kết quả tại lượt 16

Ở lượt 8, GPT chọn một cấu hình làm mốc và dự báo điểm của biến thể cùng họ. Khi phát lại quyết định ở lượt 16, ta cung cấp số đo CV của đúng 16 cấu hình đã thử và kế hoạch ở lượt 8. Mỗi điểm dưới đây là macro-F1 trung bình của hai lần CV trong log.

| Ca | Trước khi sửa | Kết quả thật của lượt 9–16 | Quyết định mới của GPT |
|---|---|---|---|
| Maternal, seed 42 | GPT tiếp tục gọi Random Forest 0 (0,8498) là tốt nhất. | Dự báo một Random Forest mới vượt 0,86. Random Forest 1 đạt **0,8613**, đứng đầu cả phiên. | **Giữ họ Random Forest**, chọn đúng biến thể 1 làm mốc và ghi nhận dự báo đã đạt. [Phiếu và số đo](../artifacts/studio_feedback_repair/maternal_42/result.json) |
| AI4I, seed 137 | GPT tiếp tục chọn Decision Tree 0 (0,7158) và gọi đây là cấu hình mạnh nhất. | Dự báo một Decision Tree mới đạt ít nhất 0,725. Biến thể cây đơn tốt nhất chỉ đạt **0,6964**. Random Forest 2 đạt **0,7484**, đứng đầu cả phiên. | **Chuyển từ Decision Tree sang Random Forest 2**. GPT viện dẫn cả dự báo hụt lẫn điểm của phương án thay thế. [Phiếu và số đo](../artifacts/studio_feedback_repair/ai4i_137/result.json) |

Ca Maternal sửa nhận định về cấu hình dẫn đầu. Vì bộ chạy phân bổ biến thể theo **họ mô hình**, việc đổi từ Random Forest 0 sang Random Forest 1 trong cùng họ tự nó chưa chứng minh các lượt sau sẽ khác. AI4I là ca quan sát được thay đổi về **họ được ưu tiên**.

## Studio đã sửa gì?

1. **Trước khi hỏi GPT**, Python tính ba dữ kiện từ tập phát triển gồm cấu hình dẫn đầu toàn phiên, cấu hình tốt nhất trong nhóm vừa đo và mức điểm mà biến thể mới của họ đã chọn thực sự đạt. Khi người dùng đặt điều kiện phụ, Python tính cả điều kiện đó.
2. **Trước khi chạy nhóm mới**, GPT ghi nhận kết quả dự báo trước, chọn họ muốn thử tiếp, dẫn bằng chứng và đặt kỳ vọng điểm cho biến thể mới. GPT có thể chọn một phương án đứng sau để thăm dò. Nếu GPT ghi sai trạng thái dự báo hoặc gọi phương án đứng sau là dẫn đầu trong trường dữ liệu tương ứng, Studio chặn đề xuất và giữ kết quả CV đã đo.
3. **Sau khi chạy**, lịch sử phiên hiển thị dự báo cạnh kết quả thực tế của đúng họ. Nếu phiên dừng giữa nhóm và chưa quan sát được biến thể đạt kỳ vọng, Studio ghi nhóm chạy dở. Người xem có thể phân biệt một dự báo đã hụt với một dự báo chưa đủ dữ liệu để kết luận. [Bộ tính và kiểm tra feedback](../scripts/studio_feedback.py) · [Luồng thực thi](../scripts/studio_engine.py)

## Kiểm tra và phạm vi kết luận

- **Hai lần gọi thật.** Phát lại một quyết định mỗi ca với `gpt-5-mini-2025-08-07`. Dự báo cũ chỉ có trong văn bản nên hai ngưỡng 0,86 và 0,725 được trích từ chính đề xuất đã lưu ở lượt 8. Mã kiểm tra mã băm của log, lấy trung bình hai điểm CV gốc và chỉ gửi dữ kiện có trước quyết định ở lượt 16. Chi phí theo usage và chi phí tính vào ngân sách trùng nhau, lần lượt là **0,00116025 USD** và **0,00139900 USD**. [Mã phát lại](../scripts/replay_studio_feedback.py) · [Ledger Maternal](../artifacts/studio_feedback_repair/maternal_42/ledger.jsonl) · [Ledger AI4I](../artifacts/studio_feedback_repair/ai4i_137/ledger.jsonl)
- **Luồng sử dụng.** Cả 442 kiểm thử Python đều đạt. Kiểm tra qua HTTP trên CSV Iris chạy đủ bốn trường hợp gồm đạt mục tiêu sớm, lỗi đề xuất, dừng theo trần và hoàn tất 24 cấu hình. Ở phiên đầy đủ, Chrome hiển thị ba quyết định cùng hai cặp kỳ vọng–kết quả và một kết quả test cuối. Các lần kiểm tra Iris dùng số đo ML thật và phản hồi GPT mô phỏng. [Kiểm tra HTTP](../scripts/check_studio_http.py) · [Kiểm tra các trường hợp biên](../tests/test_studio_feedback.py)

Phép thử xác nhận bản sửa xử lý đúng **hai lỗi đã biết**. Hai ca được chọn vì từng sai. Ta mới quan sát quyết định ở lượt 16, chưa đo điểm test của một phiên mới chạy tiếp theo quyết định đó. Validator đối chiếu các trường dữ liệu có thể kiểm tra được. Những diễn giải tự do, chẳng hạn “họ này còn có thể cải thiện”, vẫn là giả thuyết của GPT.

## Bước tiếp theo

Khóa trước tập dữ liệu mới, seed, danh sách cấu hình, cách chọn ngưỡng và tiêu chí so sánh. Sau đó chạy năm phương pháp trên cùng điều kiện. So sánh có feedback với không feedback theo từng cặp bằng cả điểm test cuối và quyết định nào thực sự thay đổi sau khi có bằng chứng.
