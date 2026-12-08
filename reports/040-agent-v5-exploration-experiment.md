# 040 — Sửa cơ chế lập kế hoạch và đối chứng Agent v5

**Ngày:** 2026-11-17  
**Liên quan roadmap:** tuần 8, phân tích và cải thiện Agent  
**Trạng thái:** hoàn tất sửa phiên bản thử nghiệm, chạy đủ 5 ca và refit/test; chưa đưa v5 thay bản chính.

## Kết quả chính

Blood Transfusion tăng macro-F1 test trung bình ba seed từ **0,557601 lên 0,607048**, tăng **0,049447**. Hai seed tăng, một seed giảm. Mức này vẫn thấp hơn TPE 0,619320 và bản không feedback 0,629642 trong bảng cũ trên cùng ba seed.

| Dataset / seed | Test bản cũ | Test v5 | Chênh lệch |
| --- | ---: | ---: | ---: |
| Blood Transfusion / 42 | 0.573799 | 0.669958 | +0.096159 |
| Blood Transfusion / 137 | 0.522459 | 0.593247 | +0.070788 |
| Blood Transfusion / 2026 | 0.576544 | 0.557938 | -0.018606 |
| KC2 / 42 | 0.710832 | 0.691176 | -0.019656 |
| QSAR / 42 | 0.830181 | 0.830181 | +0.000000 |

Trên cả 5 ca, v5 thắng/hòa/thua bản cũ **2/1/2**, chênh lệch test trung bình **+0,025737**; CV trung bình **+0,005416**. Trung bình này tính theo ca, trong đó Blood chiếm 3/5, không phải trung bình cân bằng theo dataset. Chưa có cải thiện đồng đều hoặc bằng chứng thống kê về tổng quát hóa.

## Công việc và quyết định

- Tạo runtime riêng `scripts/planning_v5/`; giữ mã và log đóng băng trước đây. Khi còn model chưa thử, schema chỉ cho chọn các model đó. LLM vẫn chọn thứ tự, hyperparameter, preprocessing, class weight, giả thuyết và kế hoạch. Đây là ràng buộc khám phá do Python áp, không được mô tả là LLM tự phát hiện toàn bộ chiến lược.
- Thêm context tính từ lịch sử development: số lượt/model, model chưa thử, số lượt không cải thiện, các class weight đã thử theo model. Prompt yêu cầu kiểm tra lại giả định khi chuyển model và tránh tiếp tục một hướng đình trệ.
- Chuẩn hóa imputation về median nếu development không missing; loại alias sqrt/log2 khi cùng số feature trong schema. Kiểm tra chữ ký cấu hình theo số feature thực tế trước train để chặn thử tương đương. Không gộp cấu hình chỉ vì điểm CV giống nhau, không gộp class_weight khác nhau hoặc scaling khác nhau.
- Giữ nguyên GPT-5 mini low, giá, seed, folds, metric, cap v2, tối đa 24 ML, retry/timeout và cách chọn incumbent. Chưa thêm CV xác nhận: thay đổi đó cần protocol riêng áp dụng công bằng cho các phương pháp.
- Khóa trước 5 ca: ba seed Blood 42/137/2026; KC2 seed 42; QSAR seed 42. So với log Agent v2 dưới cùng cap; không gọi lại baseline hoặc đổi mẫu sau khi thấy test mới. Tổng giới hạn đợt là 0,46 USD. Tất cả ca kết thúc trước bước refit/test; khóa cấu hình theo CV bằng `test_selections.json`.

## Kiểm tra và bằng chứng

- `python -m unittest tests.test_planning_v5 -v`: **2 test đạt**, kiểm tra alias phụ thuộc metadata, không gộp weight khác, schema loại model đã thử mà không làm thay đổi schema gốc. Kiểm tra riêng RF sqrt/log2 trên 4 feature cho xác suất dự đoán giống hệt với cùng seed.
- `finalize_planning_v5.py` kiểm tra hash nguồn, ledger/response ID, tái dựng chính xác context planning/memory/schema, binding output với cấu hình thực thi, không trùng tương đương và cap của từng ca; sau đó refit/test đủ 5 cấu hình thành công.
- **5/5 ca thử đủ 8 model trong 8 lượt đầu**. Tổng **96 response**, **94 kết quả ML gồm 5 baseline**; 7 output bị validator từ chối. Số lượt theo thứ tự bảng là 20/19/18/17/20. Các phiên dừng vì cap, không phải thiếu kết quả chưa xử lý.
- 6 output sai nhãn action so với thay đổi cấu hình, 1 output thiếu metric claim cho evidence ID. Giữ nguyên lỗi và chi phí; không bỏ lượt để làm đẹp hiệu quả. Các dòng `api_failed` cuối mỗi phiên là guard chặn trước transport khi hết ngân sách, không phải request đã gửi chưa rõ usage; ledger không có request unknown.

## Chi phí

**0,40751075 USD theo usage**, **0,42219875 USD tính vào ngân sách** (giá không giảm cache). Tổng nghiên cứu **4,71180360/5 USD**, còn **0,28819640 USD**. Không chi thêm để chọn lại kết quả thuận lợi.

## Đầu ra

- [Bảng trình bày ngắn](../docs/AGENT_V5_EXPERIMENT.md), [comparison đầy đủ](../artifacts/planning_v5/comparison.json), [hợp đồng trước chạy](../artifacts/planning_v5/contract.json), [khóa cấu hình trước test](../artifacts/planning_v5/test_selections.json), [chi phí](../artifacts/planning_v5/cost.json).
- [Runtime v5](../scripts/planning_v5/runtime.py), [script chạy](../scripts/run_planning_v5.py), [kiểm chứng và refit](../scripts/finalize_planning_v5.py), [tests](../tests/test_planning_v5.py).

## Hạn chế và quyết định sau chạy

**Có cải thiện Blood nhưng chưa đủ để thay toàn bộ Agent chính.** Khám phá bắt buộc giúp phủ model, nhưng sau giai đoạn đó vẫn có tập trung kéo dài: Blood seed 42 tiếp tục nhiều lượt Extra Trees; KC2 nhiều lượt GaussianNB cùng điểm CV. Chưa giải quyết triệt để chọn cấu hình không ổn định, lãng phí vào các biến thể ít thông tin và lỗi nhãn action. Không thể quy riêng mức tăng cho một thay đổi vì v5 sửa đồng thời nhiều thành phần.

Dữ liệu/test cũ đã được xem và dùng chẩn đoán thiết kế v5. Đây là thực nghiệm phát triển, không phải test độc lập mới. Đối chứng cũ là log lịch sử, LLM không được lặp nhiều lần để tách biến thiên ngẫu nhiên. Không ghép riêng các seed tăng vào bảng chính, không nhận v5 đã thắng 5 phương pháp hoặc tốt trên mọi dataset.

## Bước tiếp theo

Giữ v5 và kết quả để trình bày cải tiến có đo lường. Hướng tiếp theo là kiểm soát đình trệ sau khám phá và xem lại độ ổn định của bước chọn incumbent; chốt thiết kế bằng development, rồi đánh giá trên tập/outer split tách riêng. Không tự mở rộng API vượt tổng 5 USD. Bảng 45 kết quả v2 giữ nguyên; v5 là đối chứng riêng.
