# 072 — Xem lại quá trình Agent tối ưu một phiên ML

**Ngày 04/12/2026.** Hoàn tất trang xem lại phiên Maternal Health Risk, seed 42. Mở tệp HTML trong trình duyệt để trình bày. [Mở trang](../artifacts/session_replay/maternal_42.html)

## Kết quả chính

Từ quyết định sau lượt 8, người xem có thể mở bằng chứng, kỳ vọng của GPT rồi bấm vào lượt 9 để xem cấu hình thực tế. Random Forest ban đầu đạt 0,8498 trên hai lần CV. GPT kỳ vọng một biến thể vượt 0,86. Hai biến thể tiếp theo đạt 0,8613 và 0,8319. Ở mốc 16, GPT tiếp tục gọi cấu hình ban đầu là tốt nhất dù một biến thể đã vượt nó. Trang đánh dấu sự khác biệt này bên cạnh phát biểu gốc. [Lịch sử thực thi](../artifacts/feedback_full_session/sessions/maternal_42/feedback/search_lock.json)

## Công việc và quyết định

- Dùng log có sẵn để trình bày đủ 24 cấu hình, tách phần GPT đề xuất hướng thử khỏi phần Python phân bổ cấu hình. Từng lượt mở được điểm CV và tham số ML. Phần lời giải thích tiếng Việt được biên soạn cho phiên này, người xem có thể đối chiếu lời gốc của GPT.
- Hiển thị cách chọn cấu hình sau lần CV thứ ba, cách chọn ngưỡng phân loại 0,55 và kết quả 0,899812 macro-F1 trên 203 mẫu test. Chi phí 0,00322925 USD trên trang là chi phí phiên gốc. Việc dựng và xem lại trang tốn 0 USD API.

## Đầu ra và kiểm tra

- [Bộ dựng trang](../scripts/build_session_replay.py) đọc dữ liệu phiên và xuất HTML với CSS đi kèm bên trong. Chạy lại bằng `python3 -m scripts.build_session_replay` ở thư mục gốc.
- Đối chiếu 24 lượt và kiểm tra đích của 42 liên kết. Mở HTML trong Chrome, kiểm tra liên kết từ mốc 8 đến lượt 9, mở kỳ vọng gốc ở mốc 16, kiểm tra trang ở chiều rộng 390 px.

## Phạm vi và bước tiếp theo

Bản này trình bày lại một phiên đã hoàn tất. Bước tiếp theo là dùng cùng cách ghi nhận quyết định cho phiên mới, nối luồng tải CSV, chọn cột nhãn và chọn mục tiêu, rồi hiển thị tiến độ cùng lý do dừng.
