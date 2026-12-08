# 027 — Sửa kiểm tra reasoning và chạy tiếp sáu quỹ đạo hiệu chỉnh

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày:** 2026-11-05  
**Liên quan roadmap:** tuần 7 — hiệu chỉnh ngân sách trước benchmark  
**Trạng thái:** hoàn thành sửa runner hiệu chỉnh và sáu phiên v4; chưa chốt trần nhóm

## Kết quả chính

Bản hiện hành `grounded-derived-v4` đã chạy xong sáu case thuộc sáu nhóm: **4/4 case đạt target**, hai case maximize hoàn tất 24 kết quả/phiên. Có **69 API call, 68/68 ML experiment mới thành công**, chi phí theo usage **0,28429445 USD**. Sáu LR baseline được tái sử dụng từ bằng chứng đã kiểm tra; không tính vào 68 lượt train mới.

| Case / nhóm | LR macro-F1 | Target | Best CV | API call | USD theo usage | Kết quả |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| MAGIC — ngưỡng thấp hơn, A | 0,756448 | 0,795991 | 0,844802 | 1 | 0,00403600 | Đạt |
| Phoneme — ngưỡng cao hơn, A | 0,683973 | 0,879555 | 0,879748 | 10 | 0,03970475 | Đạt |
| Breast-w — ngưỡng thấp hơn, B | 0,964171 | 0,972395 | 0,972450 | 9 | 0,03465650 | Đạt |
| Madelon — ngưỡng cao hơn, B | 0,539237 | 0,682070 | 0,786428 | 2 | 0,00822850 | Đạt |
| Diabetes — maximize, A | 0,731371 | Không đặt | 0,740763 | 24 | 0,10102345 | Hoàn tất 24 kết quả, gồm LR |
| Breast-w — maximize, B | 0,964171 | Không đặt | 0,978457 | 23 | 0,09664525 | Hoàn tất 24 kết quả, gồm LR |

[Bảng có link tới từng phiên](../artifacts/week7/grounded_stage3_v4/RESULTS.md) · [quỹ đạo từng API call và chi phí](../artifacts/week7/grounded_stage3_v4/analysis.json).

Tổng đợt mới từ probe đến hiện tại: **0,71095655 USD theo usage**, tổng tính vào ngân sách để kiểm soát ngân sách **0,72979175 USD**, còn **4,27020825 USD** trong 5 USD đã được duyệt. Chênh lệch do guard không chiết khấu cache. Đã tính cả phiên trung gian có lỗi, không xóa chi phí đó để làm đẹp kết quả.

## Công việc và quyết định

### Sửa ba điểm trong context/output

- **Protocol cố định:** context nêu rõ cùng folds, seed, metric và dữ liệu development. `conditional_plan` chuyển thành hai action ID lấy từ registry; parser/schema chặn repeated CV, model ngoài danh sách và tham số không có thật.
- **Gắn kế hoạch đúng thí nghiệm:** `latest_test` chứa giả thuyết, kỳ vọng và kế hoạch của chính experiment gần nhất, tra bằng ID. Output phải trả `reviewed_plan_experiment_id` khớp; khởi tạo dùng null.
- **Đổi những gì do Python tính:** Python chuẩn hóa cấu hình, so với incumbent rồi lưu `actual_changes` và `attribution` trong audit. Không yêu cầu LLM làm lại phép tính diff. Raw response được giữ nguyên, không sửa nội dung LLM để báo pass.

Các thay đổi áp dụng cho [runner hiệu chỉnh v4](../scripts/run_grounded_stage3.py), giữ nguyên `src/` và nguồn các phiên lịch sử theo hợp đồng đóng băng. Xem [tài liệu giải thích context, output và vị trí code](../docs/PROTOCOL_BOUND_REASONING.md).

### Lỗi do bản sửa trung gian gây ra — phải ghi rõ

Runtime v3 đã bắt LLM trả danh sách `change_summary` và từ chối nếu cách đếm khác Python. Khi đổi LR sang RF, LLM liệt kê cả model và hyperparameter riêng của RF; Python quy các tham số đó vào một thành phần `model`. Hệ thống đã **từ chối nhầm 16 đề xuất có cấu hình hợp lệ**, khiến các quỹ đạo bị ảnh hưởng.

- V3 dùng **81 API call**, chi phí theo usage **0,32488535 USD**. Riêng 16 response bị từ chối vì quy ước diff tốn **0,06937020 USD**. Không suy ra toàn bộ tiền còn lại là lãng phí, nhưng không dùng quỹ đạo này chọn trần vì chính cơ chế kiểm tra đã ảnh hưởng việc tìm kiếm.
- Tiến trình đã kết thúc trước khi lệnh dừng hệ điều hành tới. Giữ toàn bộ ledger và artifact; ghi [disposition](../artifacts/week7/grounded_stage2_v3/disposition.json) để loại khỏi mẫu hiệu chỉnh trần, vẫn tính đầy đủ vào ngân sách.
- V4 bỏ trường diff do LLM tự khai, dùng phép tính của Python. Replay offline cả **16/16** cấu hình/claim/plan của các đề xuất đó qua bản sửa thành công, không gọi API và không train lại. Replay chuyển đổi schema để kiểm tra, không thay artifact gốc hoặc mô tả là 16 phản hồi API mới.

### Chống tiếp tục chi tiền khi phát hiện lỗi

V4 chạy theo vòng, mỗi case thêm một experiment rồi chuyển case kế tiếp. Nếu một phiên có hai đề xuất liên tiếp bị từ chối hoặc hết budget, dừng cả giai đoạn chẩn đoán. Cờ `STOP` được kiểm tra trước API call tiếp theo; test xác nhận không gọi transport và không ghi reservation khi STOP đã có. Trần bảo vệ giai đoạn vẫn **1 USD trong tổng 5 USD**, không phải trần nhóm đã hiệu chỉnh.

## Bằng chứng sau sửa

- **48 test đạt**, gồm negative tests về action ngoài registry, tham chiếu kế hoạch sai, replay 16 false rejection, resume không gọi/train lại, STOP trước transport và dừng giai đoạn trước case tiếp theo.
- Audit offline tái dựng đúng memory/schema từ lịch sử đã commit cho **69/69 quyết định**; kiểm tra **261 claim số liệu** của 68 quyết định được thực thi; đối chiếu raw response với cấu hình thực thi.
- **68/68 experiment mới thành công**. Không API call nào phát sinh sau khi một phiên đạt target. Không có attempt chưa rõ usage trong giai đoạn v4.
- Một response của Diabetes bị từ chối: khai `tune_hyperparameters` cho cấu hình RF, trong khi reference incumbent là LR. Theo quy ước so với incumbent của validator, đó là `switch_model`; lần đề xuất sau chạy được. Đây là sai khác nhãn/điểm tham chiếu theo protocol, **không phải RF ngoài registry hoặc cấu hình ML không hợp lệ**. Chi phí response này vẫn nằm trong tổng của phiên.

[Log 48 test](../artifacts/week7/grounded_stage3_v4/tests.log) · [audit quyết định](../artifacts/week7/grounded_stage3_v4/decision_audit.json) · [ledger](../artifacts/week7/grounded_stage3_v4/ledger.jsonl).

[Đối soát cuối](../artifacts/week7/grounded_stage3_v4/verification.json): bốn ledger đợt mới tính đúng một lần, không có attempt chưa rõ usage, nguồn các phiên bản/reference cũ giữ nguyên hash và các liên kết tài liệu hợp lệ.

## Thu được gì cho việc chọn trần?

- Bốn mức chi phí tới target đã đo được ở cùng phiên bản: **0,004036; 0,03970475; 0,03465650; 0,00822850 USD**. Đây là số đo của từng case, không tự biến thành trần cho cả nhóm.
- Diabetes maximize đạt best từ call thứ **3**, ở **0,01109325 USD**; phần chạy tiếp **0,08993020 USD** không nâng best trong phiên 24 kết quả này.
- Breast-w maximize đạt best lần đầu ở call thứ **18**, **0,07347925 USD**. Ngừng quá sớm như sau vài call sẽ bỏ lỡ mức cải thiện này; tổng phiên là 0,09664525 USD.
- Như vậy đã có quỹ đạo đủ dài để xem lợi ích của chi phí thêm, và thấy rõ hai case maximize có hành vi khác nhau. Đây là phân tích nhìn lại, không phải quy tắc dừng online đã được xác nhận hoặc bằng chứng không còn cải thiện sau 24 kết quả.

## Đầu ra

- [Thiết kế hiện hành](../docs/PROTOCOL_BOUND_REASONING.md), [schema/validator v4](../scripts/grounded_runtime_v4/decision.py), [runtime v4](../scripts/grounded_runtime_v4/runtime.py), [CLI theo vòng](../scripts/run_grounded_stage3.py).
- [Cấu hình giai đoạn](../configs/grounded_stage3_v4.json), [live contract](../artifacts/week7/grounded_stage3_v4/live_contract.json), source archive tương ứng.
- [Kết quả và chi phí](../artifacts/week7/grounded_stage3_v4/summary.json), [audit script](../scripts/audit_grounded_v4.py), [kết quả v3 được giữ để truy vết](../artifacts/week7/grounded_stage2_v3/analysis.json).

## Hạn chế và việc chưa làm

- Đây là sáu case/seed đã dùng để sửa thiết kế ở phía hiệu chỉnh; không phải sáu case độc lập chưa từng quan sát. Chưa chạy phía xác nhận hoặc benchmark chính, trần nhóm vẫn chưa gán.
- Kiểm tra đúng ID, kế hoạch thuộc registry và fact số không chứng minh toàn bộ văn bản reasoning đúng. `free_text_semantics_verified=false`; vẫn cần rubric và đánh giá việc đổi kế hoạch. Tính diff đúng cũng không chứng minh nhân quả.
- Quy ước `action_type` hiện so với incumbent; nếu LLM đang tune một model đã thử nhưng không phải incumbent, nhãn có thể khác quy ước này. Phải đọc cùng reference/config, không gọi mọi bất đồng nhãn là hallucination.
- Chênh lệch vượt target của Phoneme/Breast-w nhỏ trên CV cố định; không khẳng định khác biệt thống kê hoặc generalization trên test. Maximize là tốt nhất trong phiên, không phải tối ưu toàn cục.
- Không gộp v2/v3/v4 như cùng một phương pháp để tính trần. Phiên v3 có lỗi bị loại khỏi chọn trần nhưng chi phí vẫn được giữ.

## Bước tiếp theo

1. Giữ phiên bản hiện hành ổn định, mở rộng phía hiệu chỉnh sang các case/seed còn lại theo từng giai đoạn, báo số dataset/case thật; không dùng một phiên thắng làm trần nhóm.
2. Chọn trần dựa trên chi phí đạt mục tiêu và quỹ đạo maximize, giữ cả case chưa đạt trong thống kê; khóa đề xuất trước khi mở phía xác nhận.
3. Xác nhận trần trên bộ riêng rồi mới benchmark các phương pháp/model. Tiếp tục cộng dồn chi phí trong hạn mức còn 4,27020825 USD, không tự tăng tiền.
