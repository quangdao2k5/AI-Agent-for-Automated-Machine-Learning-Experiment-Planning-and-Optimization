# Chất lượng tối ưu: thử nghiệm xác nhận lại ứng viên trên development

**17/11/2026 — Kết quả:** Agent v5 sau bước xác nhận CV tăng test trên 3/5 ca, giữ nguyên 2/5. Blood trung bình tăng **0,607048 → 0,646823**. Không phát sinh API.

## Đã thay đổi gì?

Với mỗi phiên, chọn tối đa ba cấu hình chỉ bằng lịch sử development: incumbent, LR khởi tạo, ứng viên tốt nhất thuộc model chưa có trong shortlist (nếu cần thì lấy cấu hình khác theo CV). Chạy mỗi cấu hình trên hai bộ 3-fold CV mới trong development, giữ group X trùng không giao nhau. Chọn theo trung bình của hai lần xác nhận; khóa toàn bộ lựa chọn trước khi đọc kết quả test.

Áp dụng cùng quy tắc cho Random Search, TPE, theo luật, Agent v4, không feedback và Agent v5. Đây là bước chọn cuối thêm tối đa 6 experiment CV mỗi phiên, **không còn cùng ngân sách ML 24 lượt của bảng chính**. API cap giữ nguyên vì không gọi LLM.

## Agent v5 thay đổi thế nào?

| Dataset / seed | v5 trước xác nhận CV | v5 sau xác nhận CV | Thay đổi |
| --- | ---: | ---: | ---: |
| Blood / 42 | 0.669958 | 0.669958 | +0.000000 |
| Blood / 137 | 0.593247 | 0.613040 | +0.019793 |
| Blood / 2026 | 0.557938 | 0.657471 | +0.099533 |
| KC2 / 42 | 0.691176 | 0.691176 | +0.000000 |
| QSAR / 42 | 0.830181 | 0.839666 | +0.009485 |

Blood seed 2026: v5 đã thử được Random Forest nhưng CV ban đầu chọn Decision Tree. Xác nhận development chọn RF; test tăng 0,557938 → 0,657471. Việc cải thiện đến từ cách chọn ứng viên, không phải một lời giải thích mới do LLM sinh.

## So sánh đầy đủ trên Blood, trung bình ba seed

| Phương pháp | Chọn bằng CV ban đầu | Chọn sau xác nhận CV |
| --- | ---: | ---: |
| Agent v4 | 0.557601 | 0.557601 |
| Agent v5 | 0.607048 | 0.646823 |
| LLM không feedback | 0.629642 | 0.619701 |
| Random Search | 0.610456 | 0.588291 |
| Theo luật | 0.590957 | 0.584754 |
| Optuna TPE | 0.619320 | 0.588632 |

Quy tắc xác nhận không cải thiện mọi phương pháp: TPE, Random Search và bản không feedback có trường hợp giảm. Không giấu những giảm sút này để khẳng định quy tắc luôn tốt.

Trên cùng 5 ca, sau khi cả hai bên cùng xác nhận CV, v5 thắng/hòa/thua Random Search **3/1/1**, theo luật **3/2/0**, TPE **3/1/1**, không feedback **2/3/0**. **Chưa chứng minh tác dụng riêng của feedback**, vì v5 còn khác policy khám phá và cách chuẩn hóa cấu hình.

## Phạm vi kết luận

Đã chạy 116 experiment CV duy nhất (348 lượt fit theo fold), phục vụ 176 lượt kiểm tra logic nhờ tái sử dụng cấu hình trùng; chọn lại 12/30 incumbent. Đánh giá đủ 30 kết quả test, dùng 23 refit duy nhất. Các cấu hình không đổi tái lập đúng score cũ.

Dữ liệu/test đã dùng để chẩn đoán trước đó. Đây là kết quả phát triển có triển vọng, **không phải xác nhận độc lập**, chưa thay bảng benchmark chính. Không được chọn quy tắc mới theo các score test này rồi tiếp tục nhận là dữ liệu chưa thấy.

[30 kết quả và liên kết model/test](../artifacts/quality_confirmation_v1/RESULTS.md) · [Kiểm chứng](../artifacts/quality_confirmation_v1/verification.json) · [Báo cáo 042](../reports/042-development-confirmation-and-feedback-controls.md).
