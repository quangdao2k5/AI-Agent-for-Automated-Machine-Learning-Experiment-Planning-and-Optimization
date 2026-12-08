# 064 — Thử nghiệm cách Agent dùng feedback để phân bổ lượt đo

**Ngày** 2026-12-03  
**Liên quan roadmap** Kiểm chứng lợi ích của feedback và khả năng truy vết quyết định  
**Trạng thái** Hoàn tất hai thử nghiệm ghép cặp. Cả hai chưa đạt tiêu chí xác nhận.

## Kết quả chính

Sàng lọc cấu hình bằng feedback giúp tăng trung bình **0,007406 macro-F1 trên tập test** so với nhánh không feedback. Mức tăng đến từ hai seed của Electrical Grid Stability. Rice và HTRU2 giảm nhẹ hoặc hòa. Tiêu chí đã khóa yêu cầu tăng trung bình ít nhất 0,002 và có mức tăng trung bình trên ít nhất hai bộ dữ liệu.

| Cách sử dụng feedback | Rice | HTRU2 | Grid | Chênh trung bình | Thắng / hòa / thua theo cặp |
|---|---:|---:|---:|---:|---:|
| Phân bổ lượt theo điểm của họ model | 0,000000 | +0,004815 | −0,002047 | +0,000922 | 1 / 4 / 1 |
| Sàng lọc 24 cấu hình rồi đo kỹ 4 cấu hình | −0,001003 | −0,007897 | +0,031120 | +0,007406 | 2 / 2 / 2 |

## Công việc và quyết định

1. **Phân bổ lượt trong cùng không gian hành động.** Tám lượt đầu giống nhau và phủ đủ tám họ model. Các lượt tự động sau đó dùng kết quả CV để ưu tiên họ có triển vọng và dành cơ hội cho họ ít được thử. GPT‑5 mini chọn ở hai mốc, ghi căn cứ, dự đoán có thể kiểm tra và kế hoạch tiếp theo. Mỗi nhánh chạy 16 cấu hình với ba lần lặp CV 3 fold. Nhánh không feedback có cùng dữ liệu mô tả, catalogue và số lượt, với lịch thử tự động cân bằng và không nhận điểm CV.
2. **Dùng feedback để chọn cấu hình cần đo kỹ.** Cả hai nhánh đo cùng 24 cấu hình trên một khối CV 3 fold. Mỗi nhánh đo thêm hai khối trên bốn cấu hình gồm LR khởi tạo, hai lựa chọn tự động và một lựa chọn của GPT‑5 mini. Nhánh feedback chọn hai cấu hình tự động theo điểm sàng lọc. Nhánh không feedback chọn theo thứ tự đã cố định. Cuối phiên, cả hai chọn cấu hình theo kết quả CV của bốn cấu hình đã đo đủ chín fold. Mỗi nhánh dùng 96 lượt fit CV.
3. **Khóa cấu hình trước khi mở test.** Hai thử nghiệm dùng cùng ba bộ dữ liệu UCI mới đối với các bước sửa trước đó, mỗi bộ hai seed. Chia train/test riêng theo seed và giữ các hàng trùng feature trong cùng một phía. Bỏ `stab` khỏi feature Grid vì là biến nguồn của nhãn `stabf`, bỏ `p1` theo mô tả nguồn. [Rice](https://archive.ics.uci.edu/dataset/545/rice) · [HTRU2](https://archive.ics.uci.edu/ml/datasets/HTRU2) · [Electrical Grid Stability](https://archive.ics.uci.edu/dataset/471/electrical+grid+stability+simulated+data)

## Đầu ra

- [Bộ phân bổ lượt](../scripts/feedback_allocation.py) và [kết quả kiểm tra 16 cấu hình](../artifacts/feedback_allocation/study_results.json).
- [Bộ chạy sàng lọc](../scripts/feedback_racing.py), [giao thức đã khóa](../artifacts/feedback_allocation/racing/contract.json) và [kết quả test](../artifacts/feedback_allocation/racing/results.json).
- [Replay phân bổ lượt](../artifacts/feedback_allocation/replay.json) và [replay sàng lọc](../artifacts/feedback_allocation/racing_replay.json).

## Kiểm tra và bằng chứng

- Replay trên 24 lịch sử với bốn thứ tự thử cho thấy phân bổ theo feedback tăng 0,000551 CV trung bình, với 44 thắng, 46 hòa và 6 thua. Replay sàng lọc giữ một khối CV riêng để kiểm tra cho thấy đo kỹ bốn cấu hình tăng 0,009967 so với thứ tự không feedback. Catalogue trong replay là cấu hình từng xuất hiện trong các phiên cũ. Các số này được dùng để chọn hướng thử.
- Thử nghiệm 16 cấu hình có 12 phiên hoàn tất và 24/24 đề xuất hợp lệ. Cả sáu phiên feedback có ít nhất một lựa chọn tự động thay đổi khi chạy lại bộ phân bổ trên cùng lịch sử với điểm được ẩn. Chi phí theo usage và tính vào ngân sách đều là 0,03809850 USD.
- Thử nghiệm sàng lọc có 12 phiên hoàn tất và 12/12 đề xuất hợp lệ về cấu trúc. Hai seed Grid đưa SVC vào vòng đo kỹ, với test 0,934408 và 0,925646. Nhánh không feedback tương ứng đạt 0,901485 và 0,896330. Chi phí theo usage và tính vào ngân sách đều là 0,01774600 USD. Một cặp HTRU2 được nối tiếp từ cache sau lỗi tiến trình CPU.

## Hạn chế và việc chưa làm

- Một số lý do dạng văn bản gọi nhầm macro-F1 thành AUC dù bộ điều phối và evaluator dùng macro-F1. Đây là lỗi trong lời giải thích. Hai thử nghiệm chưa cô lập đóng góp của lựa chọn từ LLM và từ bộ điều phối Python.
- Hai thử nghiệm dùng chung các tập test với giao thức sàng lọc đã khóa trước khi mở test. Mọi hướng sửa sau khi xem các kết quả này cần được xác nhận trên dữ liệu khác. Các bảng so sánh năm phương pháp đã báo cáo trước đó giữ giá trị lịch sử.

## Bước tiếp theo

Kiểm tra sàng lọc qua hai khối CV, dành hai vị trí chung cho LR và Random Forest mặc định, rồi mới phân bổ các vị trí còn lại. Dùng ba bộ dữ liệu mới và kiểm tra đối chiếu định lượng mà LLM nêu trước khi nhận đề xuất.
