# 025 — Runner cho bộ case mới và probe kiểm soát chi phí

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày:** 2026-11-05  
**Liên quan roadmap:** tuần 7 — tích hợp runner, kiểm soát chi phí trước hiệu chỉnh  
**Trạng thái:** hoàn thành tích hợp và một probe thật; chưa xác định trần sáu nhóm

## Kết quả chính

**Một yêu cầu thật hoàn thành với chi phí theo usage 0,00312575 USD**, dưới mức 0,01 USD mà người dùng lấy ví dụ. Chỉ gọi LLM một lần, train một cấu hình ML mới rồi dừng ngay khi đạt mục tiêu. Đây là một case hiệu chỉnh, chưa phải kết luận chi phí chung.

| Case | LR khởi tạo | Target có witness | Kết quả Agent | API / ML mới | Chi phí theo usage |
| --- | ---: | ---: | ---: | ---: | ---: |
| MAGIC, seed 42, target thấp hơn — A | 0,756448 | 0,795991 | **0,861304** | 1 / 1 | **0,00312575 USD** |

Agent chọn HistGradientBoosting, learning_rate=0,1, max_iter=100, max_leaf_nodes=31, l2_regularization=0. Target được lấy từ reference DT công khai đã chạy lại trước đó; Agent không được cung cấp cấu hình lời giải. Điểm đều là macro-F1 development CV; không chấm test. LR được tái sử dụng từ kết quả đã kiểm chứng trên cùng dữ liệu/folds/config, không tính là một lượt train mới.

Đã kiểm tra offline đầu vào của **64/64 case, 33 cặp dataset–seed**, **30 test đạt**. Resume phiên thật giữ nguyên ledger, không gọi API hoặc chạy lại ML.

## Công việc và quyết định

- Viết runtime riêng trong `scripts/grounded_runtime/`, giữ nguyên `src` và các phép đo đã đóng băng. Nạp đúng development/folds, kiểm tra metadata, baseline và hash của bộ case đã khóa.
- Chỉ đưa mục tiêu, metadata và lịch sử thực nghiệm vào Agent. Giữ schema output, validator cấu hình, kiểm tra evidence/reflection và canonical hóa numeric enum ở biên JSON.
- **Dừng ngay khi incumbent đạt target**. Maximize tiếp tục trong ngân sách, không lấy witness bí mật làm điều kiện dừng hoặc gọi nó là tối ưu toàn cục.
- Giới hạn hai đề xuất sai liên tiếp trong một lượt; giữ checkpoint của đề xuất đã chấp nhận để resume không trả tiền xin lại. Phiên hoàn tất được trả lại kết quả cũ. Khi đứt giữa gọi API và lưu phản hồi, dừng để đối soát, không tự thử lại.
- Giữ GPT-5 mini snapshot `gpt-5-mini-2025-08-07`, reasoning low để tránh thay nhiều yếu tố cùng lúc. Probe chỉ cho phép một case calibration và tối đa hai API attempt trong cả đợt; thực tế dùng một. Không mở vòng lặp chạy 64 case.
- Trần bảo vệ probe **0,12 USD** nằm trong phần còn lại của hạn mức 5 USD đã duyệt, không phải ngân sách mới và không phải trần đã hiệu chỉnh của một nhóm. Trước mỗi call giữ reservation theo giới hạn request 0,108 USD theo context/output tối đa, sau response thay bằng usage. SDK retries=0; lỗi chưa rõ usage giữ nguyên reservation.

## Đối chiếu chi phí cũ: vì sao gần 5 USD?

Hai study thuộc hạn mức 5 USD có tổng **62 phiên, 1.190 API attempt**, trong đó 1.186 response có usage và bốn attempt chưa rõ usage. Tổng tính từ usage đã biết **4,34342830 USD**; tổng tính vào ngân sách **4,80131950 USD** tính cả reservation chưa đối soát và không chiết khấu cache khi xét ngân sách. Đây không phải hóa đơn của một phiên.

Riêng study v2:

- 59 phiên, 1.165 attempt; trung bình **0,072260 USD/phiên**, trung vị 0,084478 USD, lớn nhất 0,094349 USD theo usage đã biết.
- Trung bình **0,003672 USD/API response**. Chưa có token/model/số call của dự án Dagster để so trực tiếp; nếu một run Dagster dùng một call thì đơn vị phù hợp là call hoặc toàn phiên tương đương, không so với cả chiến dịch nghiên cứu.
- Phần input khoảng **1,714435 USD**, output **2,548928 USD**. Trong output có khoảng **1,092224 USD** tương ứng reasoning tokens; đây là tập con, không cộng thêm lần nữa.
- **25 phiên tiếp tục sau checkpoint đầu tiên đạt target**, với **1,5536394 USD** usage đã biết phát sinh sau đó. Nếu nhiệm vụ chỉ là đạt target thì có thể tránh phần này bằng dừng sớm. Đợt nghiên cứu cũ còn giữ toàn quỹ đạo để replay nhiều trần, nên không coi toàn bộ phần này là phí vô ích hoặc số tiền đã chứng minh tiết kiệm được trong runner mới.
- 18 output không hợp lệ tiêu tốn khoảng **0,066928 USD**. Bước kiểm chứng target trước API và kiểm thử offline là cần thiết: target cũ chưa được chứng minh khả thi, nên chi nhiều hơn không tự đảm bảo ra kết luận đúng.

Nguồn đo: [sổ phân tích chi phí và từng phiên sau target](../artifacts/week7/grounded_runner_v1/historical_cost_review.json), tái tạo bằng [review_grounded_costs.py](../scripts/review_grounded_costs.py). Giá GPT-5 mini Standard đã đối chiếu [OpenAI Docs — Pricing](https://developers.openai.com/api/docs/pricing): input 0,25, cached input 0,025, output 2 USD/triệu token. [Hướng dẫn tính usage](https://developers.openai.com/cookbook/examples/agent_optimization/optimizing_agents_for_cost_and_quality#metrics-helpers) nêu output đã bao gồm reasoning tokens. Số tiền ở đây là ước tính từ usage và bảng giá, không thay cho hóa đơn/biểu phí riêng của nhà cung cấp trung gian.

## Đầu ra

- [Kết quả probe thật](../artifacts/week7/grounded_runner_v1/probe_result.json), [ledger](../artifacts/week7/grounded_runner_v1/ledger.jsonl), [log](../artifacts/week7/grounded_runner_v1/live.log).
- [Quyết định, input, output và kiểm tra evidence](../artifacts/week7/grounded_runner_v1/live/case_1120_42_target_2/decisions.jsonl), [kết quả ML](../artifacts/week7/grounded_runner_v1/live/case_1120_42_target_2/results.jsonl).
- [Cấu hình probe](../configs/grounded_probe_v1.json), [preflight chi phí](../artifacts/week7/grounded_runner_v1/preflight.json), [kiểm tra toàn bộ case](../artifacts/week7/grounded_runner_v1/all_cases_preflight.json).
- [30 test đạt](../artifacts/week7/grounded_runner_v1/tests.log), [resume phiên thật](../artifacts/week7/grounded_runner_v1/resume_verification.json), [verification](../artifacts/week7/grounded_runner_v1/verification.json).
- [Runner](../scripts/grounded_runtime/runner.py), [guard tiền](../scripts/grounded_runtime/budget.py), [client](../scripts/grounded_runtime/client.py), [CLI](../scripts/run_grounded_probe.py), [tests](../tests/test_grounded_runtime.py). Source snapshot đã lưu theo live contract.

## Kiểm tra và bằng chứng

- `.venv/bin/python scripts/verify_grounded_runtime.py`: 64 case đúng development/folds/baseline, không có trường witness trong context; 0 LLM call.
- `.venv/bin/python -m unittest tests.test_grounded_runtime tests.test_grounded_groups tests.test_grounded_suite tests.test_attainable_targets -v`: 30 test đạt. Bao gồm goal stop, pending proposal resume, duplicate, maximize, sai hash/contract, token reservation trước transport, không retry timeout và đối chiếu `1`/`1.0` mà vẫn giữ nguyên phản hồi gốc.
- `.venv/bin/python scripts/run_grounded_probe.py --live`: một call thực, 3.511 input token + 1.124 output token, không cached input; 0,00312575 USD. HGB được runner train thật, score đối chiếu từ confusion matrix.
- Resume bằng client thật nhưng chặn transport và executor bằng mock gây lỗi nếu được gọi: không xảy ra call hoặc train; ledger giữ nguyên hash.
- [Đối soát cuối](../artifacts/week7/grounded_runner_v1/final_integrity.json): nguồn và snapshot phiên thật khớp hash; hợp đồng nguồn của study cũ và hai đợt đo reference không bị sửa; ledger cũ và artifact kết quả giữ nguyên.
- Tổng tính vào ngân sách sau probe **4,80444525 USD**, còn **0,19555475 USD** trong hạn mức 5 USD. Tổng known usage hai study cũ + probe là **4,34655405 USD**. Không tự tăng hạn mức.

## Hạn chế và việc chưa làm

- **Reasoning chưa hoàn toàn đúng:** sáu claim số liệu và enum reflection qua validator, nhưng văn bản nói baseline đã cải thiện so với “predecessor” và xác nhận kỳ vọng trước đó. Đây là lượt sau LR khởi tạo, chưa có predecessor/kỳ vọng đã thử. [Đánh giá cụ thể](../artifacts/week7/grounded_runner_v1/reasoning_review.json). Không ghi probe là đã qua đầy đủ gate reasoning.
- Memory hiện đánh dấu khởi tạo là `improved` theo cơ chế incumbent; cần phân biệt rõ trạng thái khởi tạo trong context/prompt ở phiên bản mới trước khi mở rộng chạy có phí. Không sửa nóng nguồn của phiên đã đo.
- Một case đạt target với chi phí thấp không chứng minh mọi nhóm có thể dùng trần 0,01 USD. Các yêu cầu maximize/ngưỡng khác có thể cần nhiều quyết định. Chưa chạy validation hoặc benchmark, trần sáu nhóm mới vẫn chưa được gán.
- Không có log Dagster của người dùng để kết luận hai hệ thống có cùng khối lượng công việc. Thực nghiệm hiện tại chỉ chứng minh trường hợp cụ thể của dự án này cũng có thể hoàn thành dưới 0,01 USD.

## Bước tiếp theo

1. Tạo phiên bản context phân biệt LR khởi tạo với cải thiện có tiền nhiệm; kiểm tra offline trước, giữ nguyên phiên đã đo.
2. Chỉ mở rộng hiệu chỉnh theo từng giai đoạn khi chất lượng reasoning đạt yêu cầu và dự toán nằm trong ngân sách còn được duyệt. Không chạy lại toàn bộ ma trận chỉ để có thêm số liệu.
3. Chọn trần từ các phiên đạt mục tiêu, đo chất lượng/chi phí trên phía xác nhận và báo đúng phạm vi mẫu; chưa công bố sáu trần từ probe này.
