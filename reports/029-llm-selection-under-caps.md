# 029 — Chọn LLM trong sáu trần chi phí

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày hoàn tất:** 14/11/2026  
**Liên quan roadmap:** tuần 7, chọn LLM trước benchmark chính  
**Trạng thái:** hoàn tất sàng lọc ba cấu hình; chọn GPT-5 mini cho benchmark tiếp theo.

## Kết quả chính

**Chọn `gpt-5-mini-2025-08-07`, reasoning effort `low`, giữ nguyên sáu trần.** Đây là lựa chọn tốt nhất quan sát được trong ba cấu hình và sáu case đã thử, không phải khẳng định tốt nhất trên mọi bài toán.

| LLM | Target đạt | Maximize Diabetes: best CV macro-F1 | Maximize Breast-w: best CV macro-F1 | Chi phí tính vào ngân sách cho 6 case |
| --- | ---: | ---: | ---: | ---: |
| **GPT-5 mini — chọn** | **4/4** | **0,740763** | **0,978457** | 0,266552 USD, tái sử dụng lịch sử |
| GPT-4.1 mini | 4/4 | 0,737168 | 0,976533 | 0,169409 USD, chạy mới |
| GPT-5.4 nano | 3/4 | 0,742292 | 0,972544 | 0,182630 USD, chạy mới |

Theo thứ tự tiêu chí đã khóa, GPT-5 mini và GPT-4.1 mini cùng đạt 4/4 target; GPT-5 mini có điểm cao hơn ở cả hai maximize nên được chọn. Nano tốt hơn trên Diabetes nhưng không đạt target Madelon. GPT-4.1 mini rẻ hơn, song chất lượng tổng thể trong giao thức này thấp hơn; không chọn chỉ vì giá rẻ.

Lượt chạy mới tốn **0,34500392 USD theo usage có cache / 0,35203880 USD tính vào ngân sách**, không phải 0,62 USD cộng cả phí lịch sử một lần nữa. Tổng tính vào ngân sách đợt grounded-study hiện là **2,34309155/5 USD**, còn **2,65690845 USD**. Đây là quy đổi theo bảng giá khóa, chưa đối soát hóa đơn API.

## Công việc và quyết định

- Khóa trước tiêu chí: số target đạt → trung bình `(best − baseline)/(1 − baseline)` trên hai maximize → tỷ lệ đề xuất được thực thi → chi phí. Chỉ số thứ hai lần lượt là 21,6843%, 18,3301%, 13,7170%; đây không phải số điểm phần trăm macro-F1 tăng thêm.
- Hai ứng viên mới là model reasoning nhỏ GPT-5.4 nano (`low`) và model theo chỉ dẫn GPT-4.1 mini (không gửi `reasoning_effort`). Snapshot, giá Standard và nguồn chính thức nằm trong [giao thức](../docs/MODEL_SELECTION.md).
- Cùng sáu case trên năm dataset hiệu chỉnh, seed 42, prompt/schema/validator v4, tám model ML, fold và tối đa 24 kết quả ML/phiên. Không đưa witness vào context. Không dùng bộ xác nhận ngân sách để chọn LLM, không mở test split.
- GPT-5 mini dùng lại tiền tố lịch sử hợp lệ với trần mới, không gọi lại API. Breast-w maximize bị cắt sau 19 API response; chỉ lấy kết quả trước mốc đó. Hai model mới chạy thật 12 phiên, bao gồm probe nối tiếp chính phiên đó.
- Giữ nguyên mã nguồn runtime/lịch sử đã khóa. Thêm transport riêng hỗ trợ model không có reasoning_effort, runner so sánh, kiểm tra ngân sách và biểu đồ; không thay prompt sau khi xem kết quả.

## Đầu ra

- [Cấu hình model được chọn](../configs/selected_llm_v1.json), dùng làm đầu vào cho bước chuẩn bị benchmark tiếp theo; chưa tự thay mọi entrypoint cũ của repo.
- [Tài liệu kết quả và giao thức](../docs/MODEL_SELECTION.md), [bảng chi tiết 18 trường hợp](../artifacts/week7/model_selection_v1/RESULTS.md).
- [Biểu đồ chi phí–chất lượng](../artifacts/week7/model_selection_v1/cost_quality.png), [minh họa reasoning và lỗi](../artifacts/week7/model_selection_v1/reasoning_examples.md).
- [Số liệu máy đọc được](../artifacts/week7/model_selection_v1/analysis.json), [ledger API mới](../artifacts/week7/model_selection_v1/ledger.jsonl), [kiểm chứng](../artifacts/week7/model_selection_v1/verification.json).
- [Runner](../scripts/select_llm.py), [transport](../scripts/model_selection_client.py), [tests](../tests/test_model_selection.py).

## Kiểm tra và bằng chứng

- 12 phiên mới: **127 API response, 120/120 lượt ML mới thành công**, không có request mới chưa rõ usage. “ML thành công” nghĩa là train/CV thực thi xong, không đồng nghĩa đạt target. Hai phiên maximize dừng do hai output bị từ chối liên tiếp; vẫn giữ trong mẫu số.
- 18/18 trường hợp, tính cả sáu replay, nằm trong trần. Đối soát 19 checksum artifact đối chứng; kiểm tra source archive, memory, schema, liên kết response→cấu hình thực thi và **611 claim số có cấu trúc**. Không xác nhận toàn bộ văn bản reasoning bằng phép kiểm này.
- 16 test qua cho transport, không gửi reasoning_effort khi không hỗ trợ, chặn trước API, accounting, replay và runtime liên quan. Lệnh: `.venv/bin/python -m unittest tests.test_model_selection tests.test_grounded_runtime_v4 tests.test_grounded_budget_completion`.
- Tỷ lệ proposal được thực thi/API response: GPT-5 mini 64/65; GPT-4.1 mini 46/49; Nano 74/78. Không tính lần chặn vì hết ngân sách là một API call hay lỗi LLM.

## Hạn chế và việc chưa làm

Mỗi nhóm mới có một case; chưa lặp nhiều lần sampling LLM và chưa phải benchmark độc lập. Trần được hiệu chỉnh bằng GPT-5 mini; đối chứng dùng lịch sử khác thời điểm. Vì vậy lựa chọn phục vụ hệ thống và chính sách hiện hành, không suy rộng thứ hạng LLM.

Hai lỗi liên tiếp làm dừng phiên GPT-4.1 mini trên Diabetes và Nano trên Breast-w là nhãn hành động so với incumbent không khớp: LLM muốn tune model vừa thử nhưng model đó chưa là incumbent. Cấu hình ML có thể hợp lệ; không gọi đây là bằng chứng model bịa kiến thức ML. Prompt hiện có chưa diễn đạt riêng thật tường minh quy tắc gắn nhãn này; chi tiết nằm trong minh họa. Không đổi protocol giữa phép so sánh. Nếu sửa protocol thì cần đánh giá lại các phiên bị ảnh hưởng.

Chưa chấm rubric thủ công đầy đủ; ví dụ reasoning là phân tích định tính sau kết quả. Chưa kết luận thắng Random Search/Optuna hay đạt tối ưu toàn cục.

## Bước tiếp theo

Đưa snapshot được chọn và sáu trần vào cấu hình benchmark chung; kiểm tra năm phương pháp dùng cùng case/fold/không gian ML, khóa phiên bản và phân biệt tập chọn LLM với tập đánh giá. Sau đó chạy một giai đoạn nhỏ trước khi mở rộng trong ngân sách còn lại; thu cả kết quả ML, chi phí và mẫu chấm reasoning theo rubric.
