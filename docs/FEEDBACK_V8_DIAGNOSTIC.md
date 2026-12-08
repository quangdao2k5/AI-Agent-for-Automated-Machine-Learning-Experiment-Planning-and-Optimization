# Kiểm tra bản sửa feedback v8

## Câu hỏi

Khi nhìn cùng lịch sử thí nghiệm, bản sửa có chọn được bước tiếp theo hữu ích hơn bản cũ và nhánh không feedback không?

Đây là kiểm tra quyết định tại trạng thái cố định trên development, **không thay cho benchmark cả phiên tối ưu**. Sáu trạng thái này đã xuất hiện trong phân tích lỗi, nên không phải bộ xác nhận độc lập.

## Thiết kế khóa trước khi gọi API

- Ba dataset Haberman, PC1, Climate; seed 42; lấy prefix 9 và 19 kết quả của nhánh feedback v7/lần lặp 1. Không chọn lại vị trí dựa trên kết quả v8.
- Mỗi prefix chạy ba nhánh: v7 có feedback, v8 có feedback, v8 không feedback. Cùng snapshot GPT-5 mini, cùng cấu hình đã thử, metadata, miền hành động, các quy tắc khám phá và phép đo chín fold.
- Nhánh không feedback không thấy metric, trạng thái thành công/thất bại hoặc incumbent. Cả ba nhánh không nhận các đoạn kế hoạch cũ, để tránh chuyển lời giải thích chứa kết quả sang nhánh mù.
- Mỗi nhánh đề xuất một cấu hình mới; tối đa hai response để sửa lỗi. Đổi thứ tự gọi giữa các trạng thái. Không chọn response tốt nhất hoặc gọi thêm để lấy kết quả đẹp.
- Có 18 quyết định, tối đa 36 API attempts. Các nhánh và hai prefix cùng dataset chia sẻ một trần: Haberman 0,089 USD, PC1 0,104 USD, Climate 0,104 USD; tổng tối đa 0,297 USD. Đây là hạn mức cho probe, không phải trần mới thay chính sách hiện hành.
- Tận dụng cache CPU chỉ khi cùng cấu hình hiệu dụng và cùng folds; lưu nguồn và checksum. Cấu hình chưa có được chạy thật. Không truy cập test để chọn hành động.

## Bản sửa

Python tạo rõ kết quả mới nhất, incumbent hiện tại, incumbent trước lượt vừa chạy, chênh theo từng lần chia CV và precision/recall. Không coi tổng confusion matrix qua nhiều lần lặp là số mẫu độc lập.

LLM trả trường `observation` gồm ID mới nhất, ID incumbent trước đó và kết quả so sánh. Validator kiểm tra ba trường này; phần văn bản tự do và giả thuyết nhân quả vẫn cần đánh giá riêng. Các trường được ràng buộc đúng không phải bằng chứng LLM hiểu hoặc reasoning tốt.

Thông báo cấu hình trùng nêu ID đã thử và cấu hình hiệu dụng, giúp sửa đúng thay vì đổi một alias hoặc tham số không tác động.

Prompt cung cấp ý nghĩa chiều regularization và nhắc phân biệt giả thuyết với sự kiện. Đây là một nhóm sửa chung; probe v7/v8 không tách được đóng góp riêng của từng thay đổi.

## Chỉ số và điều kiện mở rộng

- Số response đầu hợp lệ; số quyết định được chấp nhận trong hai attempts; số cấu hình ML thành công.
- Điểm CV của cấu hình đề xuất, báo riêng mẫu số nếu có lỗi.
- Mức tăng incumbent: `max(0, CV_đề_xuất − CV_incumbent_trong_prefix)`. Nếu không có cấu hình hợp lệ hoặc ML thất bại, incumbent được giữ nguyên và mức tăng bằng 0; lỗi vẫn được báo riêng.
- Chỉ mở rộng thành ma trận đầy đủ khi v8 có feedback tăng incumbent trung bình dương, cao hơn cả hai nhánh đối chứng và số quyết định được chấp nhận không thấp hơn chúng. Đây là điều kiện sàng lọc chi phí của dự án, **không phải kiểm định thống kê**.

Nếu không đạt, giữ toàn bộ kết quả và phân tích quyết định cụ thể; không tự tăng trần hoặc chạy lại để thay kết quả. Một bước thử kém chưa chứng minh cả chiến lược khám phá kém, vì bước khám phá có thể có ích về sau.

## Nguồn và truy vết

- [Contract và checksum](../artifacts/feedback_v8_probe/contract.json), [bộ chạy](../scripts/run_feedback_v8_probe.py), [bản sửa](../scripts/planning_v8/decision.py).
- [Kiểm tra baseline](../artifacts/quality_diagnosis_v1/baseline_integration_audit.json): 27 replay; 512 mẫu từ Optuna RandomSampler. Chưa chạy so sánh hiệu năng startup 5/10 hoặc chính sách cache.
- [OpenAI — Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): tham khảo nguyên tắc đánh giá theo nhiệm vụ, dùng log và đo các bước riêng. Thiết kế sáu trạng thái và điều kiện mở rộng là của dự án.
- Ý nghĩa tham số tham khảo [LogisticRegression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) và [HistGradientBoostingClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html). Những định nghĩa này không bảo đảm tăng/giảm tham số sẽ tăng F1 trên một dataset cụ thể.
