# 061 — Kiểm chứng hai LLM đứng đầu trên Raisin

**Ngày:** 29/11/2026  
**Trạng thái:** đã hoàn tất bốn phiên và chốt model.

## Kết quả chính

Chọn **GPT‑5 mini low** với macro-F1 test trung bình **0,860781**. Chênh lệch so với GPT‑5.4 nano low là **0,005 điểm phần trăm**.

| Seed | Model | Pipeline chọn theo CV | CV macro-F1 | Test macro-F1 | Lượt ML gồm LR | Chi phí tính vào ngân sách (USD) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 42 | GPT‑5.4 nano low | logistic_regression | 0,873973 | 0,843750 | 19 | 0,03004045 |
| 42 | GPT‑5 mini low | logistic_regression | 0,874414 | 0,849438 | 13 | 0,02806300 |
| 137 | GPT‑5.4 nano low | svc | 0,873258 | 0,877717 | 19 | 0,03153780 |
| 137 | GPT‑5 mini low | svc | 0,871882 | 0,872124 | 12 | 0,02660450 |

| Model | CV trung bình | Test trung bình | Tổng lượt ML gồm LR | Chi phí tính vào ngân sách (USD) |
| --- | ---: | ---: | ---: | ---: |
| GPT‑5.4 nano low | 0,873616 | 0,860734 | 38 | 0,06157825 |
| GPT‑5 mini low | 0,873148 | 0,860781 | 25 | 0,05466750 |

Kết quả theo seed cho thấy GPT‑5 mini low dẫn ở seed 42 và GPT‑5.4 nano low dẫn ở seed 137. Chênh lệch trung bình rất nhỏ. Lựa chọn áp dụng đúng quy tắc đã khóa từ trước, với bằng chứng về độ ổn định còn hạn chế.

## Cách làm

- Chọn Raisin từ UCI vì phù hợp phân loại nhị phân dạng bảng và chưa tìm thấy trong lịch sử thực nghiệm của dự án. Dữ liệu có 900 mẫu, 7 thuộc tính số, hai lớp cân bằng và không thiếu giá trị. [Nguồn UCI](https://archive.ics.uci.edu/dataset/850/raisin+dataset).
- Khóa hai seed 42 và 137. Mỗi seed chia 720 dòng development và 180 dòng test cho cả hai LLM. Gom các dòng có cùng đặc trưng vào cùng nhóm khi chia. Agent v7 chỉ nhận thống kê development và kết quả CV trên 9 fold. Mỗi phiên dùng cùng registry, LR khởi tạo, tối đa 24 lượt ML và trần Maximize A 0,036 USD.
- Sau khi đối soát cả bốn phiên, khóa cấu hình có macro-F1 CV cao nhất của từng phiên. Refit cấu hình đó trên development và chấm một lần trên test của seed tương ứng. Chốt LLM theo test trung bình. Khi bằng nhau, dùng CV trung bình rồi thứ hạng development ở báo cáo 060. [Contract đã khóa trước API](../artifacts/model_selection_holdout/contract.json).

## Kiểm tra và chi phí

- Đã kiểm tra 4 phiên, 60 response, 59 hành động và 177 khối 3-fold. Audit dựng lại context và kiểm tra cấu hình, kết quả CV, token cùng điểm dừng ngân sách. [Log audit](../artifacts/model_selection_holdout/all_audit.json).
- Chi phí mới **0,11561215 USD theo usage** và **0,11624575 USD tính vào ngân sách**, dưới giới hạn **0,144 USD**. [Kết quả từng phiên](../artifacts/model_selection_holdout/analysis.json).

## Phạm vi kết luận

- Hai tập test có 35 dòng trùng nhau. Đây là hai phép so ghép cặp trên cùng một dataset thuộc nhóm Maximize A. Raisin đã được dùng để chốt LLM, nên kết quả này là bằng chứng cho quyết định chọn model.
- Kết thúc đợt chọn model sau bốn phiên. Cấu hình lưu snapshot, phiên bản Agent và policy đã kiểm chứng. [Cấu hình đã chốt](../configs/selected_llm_holdout_v1.json).
