# 065 — Kiểm chứng sàng lọc bằng hai lần lặp CV

**Ngày** 2026-12-03  
**Liên quan roadmap** Kiểm chứng feedback trên dữ liệu chưa dùng phát triển  
**Trạng thái** Hoàn tất 12 phiên. Chưa đạt tiêu chí đã khóa.

## Kết quả chính

Feedback thay đổi danh sách cấu hình được đo kỹ ở **6/6 cặp**. Macro-F1 test giảm trung bình **0,004668** so với cùng quy trình với điểm sàng lọc bị ẩn. Hai seed Wine Quality đều giảm dù cấu hình được chọn có điểm CV cao hơn.

| Dataset | Có feedback | Không feedback | Chênh lệch test macro-F1 |
|---|---:|---:|---:|
| Wine Quality đỏ | 0,747235 | 0,762032 | −0,014798 |
| Hill-Valley có nhiễu | 0,636429 | 0,636429 | 0,000000 |
| Phishing Websites | 0,941420 | 0,940625 | +0,000795 |
| Trung bình | 0,775028 | 0,779695 | −0,004668 |

## Công việc và quyết định

- Đo cùng 24 cấu hình trên hai lần chia CV 3 fold. Mỗi nhánh giữ LR và RF mặc định, dành hai vị trí cho lựa chọn tự động từ hai họ khác nhau, và một vị trí cho GPT‑5 mini low. Đo thêm khối 3 fold cho năm cấu hình được giữ. Mỗi nhánh có cùng 159 lượt fit CV theo giao thức, có thể dùng cache chung đối với phép đo giống hệt.
- Dùng hai seed trên ba nguồn UCI mới. Wine Quality đỏ phân loại `quality >= 6`. Hill-Valley dùng file train có nhiễu của nguồn và tự chia lại. Phishing Websites sử dụng các cột đặc trưng số có sẵn. [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) · [Hill-Valley](https://archive.ics.uci.edu/dataset/166/hill+valley) · [Phishing Websites](https://archive.ics.uci.edu/dataset/327/phishing)
- Khóa giao thức và ngưỡng trước khi chạy. Điều kiện điểm là tăng ít nhất 0,002 macro-F1 test trung bình và dương trên ít nhất hai bộ. Điều kiện truy vết là danh sách tự động thay đổi ít nhất bốn cặp và mọi đề xuất được kiểm tra hợp lệ.

## Đầu ra

- [Bộ chạy và đối chiếu quyết định](../scripts/feedback_racing_replicated.py), [giao thức khóa](../artifacts/feedback_racing_replicated/contract.json), [cấu hình khóa trước khi mở test](../artifacts/feedback_racing_replicated/test_lock.json) và [kết quả đầy đủ](../artifacts/feedback_racing_replicated/results.json).

## Kiểm tra và bằng chứng

- Có 1 cặp thắng, 2 hòa và 3 thua. Ở Wine seed 42, feedback chọn Extra Trees có CV 0,754384 và test 0,721742. Nhánh không feedback chọn RF mặc định có CV 0,748397 và test 0,740622. Hill-Valley chọn cùng LR ở cả hai nhánh và hai seed. [Phiên Wine 42 có feedback](../artifacts/feedback_racing_replicated/sessions/wine_42/feedback/complete.json) · [Phiên đối chứng](../artifacts/feedback_racing_replicated/sessions/wine_42/blind/complete.json)
- 11/12 cuộc gọi có phản hồi kiểm tra hợp lệ. Hill-Valley seed 42 có feedback nhận `BadRequestError`, dùng lựa chọn dự phòng theo hợp đồng. Chi phí đã biết là 0,01828675 USD. Chi phí tính vào ngân sách là 0,02111725 USD, gồm khoản giữ lại 0,00283050 USD cho request chưa rõ usage. [Lỗi API](../artifacts/feedback_racing_replicated/sessions/hill_42/feedback/last_api_error.json) · [Ledger](../artifacts/feedback_racing_replicated/sessions/hill_42/feedback/ledger.jsonl)

## Hạn chế và việc chưa làm

Các khối CV dùng lại cùng tập development, nên tăng CV qua nhiều lần chia vẫn có thể dẫn tới giảm test. Lỗi từ API và việc đảo thứ hạng giữa CV và test được ghi riêng. Hai đợt trước cùng đợt này chưa cho thấy lợi ích ổn định theo tiêu chí đã khóa.

## Bước tiếp theo

Dành riêng một phần development cho xác nhận. Chỉ thay cấu hình chung khi lợi thế xuất hiện trên hai lần sàng lọc lẫn phần xác nhận. Chạy lại đối chứng trên ba nguồn mới.
