# 026 — Đợt ngân sách mới và sáu case hiệu chỉnh đầu tiên

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày:** 2026-11-05  
**Liên quan roadmap:** tuần 7 — hiệu chỉnh ngân sách trước benchmark  
**Trạng thái:** hoàn thành giai đoạn chẩn đoán đầu tiên; chưa khóa trần sáu nhóm

## Kết quả chính

Đã chạy **sáu case thuộc sáu nhóm, trên năm dataset hiệu chỉnh**, dùng **29 API call, 29/29 ML experiment mới thành công**, tốn **0,098651 USD theo usage**. Sáu baseline LR được tái sử dụng từ bằng chứng đã kiểm tra, không tính là sáu lượt train mới. Ba trong bốn case có target đạt yêu cầu; hai case maximize đều cải thiện so với LR.

Người dùng đã duyệt **5 USD riêng cho bộ case mới**, chạy theo giai đoạn. Tính cả probe trước 0,00312575 USD, đợt mới đã dùng **0,10177675 USD**, còn **4,89822325 USD**. Không tính chi phí hai study cũ vào hạn mức mới, không tiêu hết ngân sách chỉ vì đã được duyệt.

| Case / nhóm | LR macro-F1 | Target | Best macro-F1 | API call | USD đã đo | Kết luận tại checkpoint |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| MAGIC — đạt ngưỡng thấp hơn, A | 0,756448 | 0,795991 | 0,852359 | 3 | 0,00943150 | Đạt, dừng ngay |
| Phoneme — đạt ngưỡng cao hơn, A | 0,683973 | 0,879555 | 0,874600 | 7 | 0,02398425 | Chưa đạt, tạm dừng |
| Breast-w — đạt ngưỡng thấp hơn, B | 0,964171 | 0,972395 | 0,972544 | 4 | 0,01317650 | Đạt, dừng ngay |
| Madelon — đạt ngưỡng cao hơn, B | 0,539237 | 0,682070 | 0,786428 | 1 | 0,00321275 | Đạt, dừng ngay |
| Diabetes — maximize, A | 0,731371 | Không đặt | 0,740763 | 7 | 0,02511350 | Cải thiện, chưa kết luận tối ưu |
| Breast-w — maximize, B | 0,964171 | Không đặt | 0,976470 | 7 | 0,02373250 | Cải thiện, chưa kết luận tối ưu |

[Bảng có link tới từng quyết định](../artifacts/week7/grounded_stage1_v2/RESULTS.md) · [quỹ đạo điểm–chi phí từng call](../artifacts/week7/grounded_stage1_v2/analysis.json).

## Công việc và quyết định

- Tách đợt `grounded-study-20261105-5usd`. Giữ ledger cũ nguyên vẹn: `request_policy_v1/v2` có tổng tính vào ngân sách 4,80131950 USD. Probe thuộc bộ mới được tính vào đợt mới đúng một lần. Con số 4,80444525 USD trong báo cáo 025 là cách tổng hợp tại thời điểm trước phê duyệt mới, không bị xóa hoặc viết lại.
- Phiên bản runtime v2 phân biệt **`initial_baseline`** với `improved`, thêm trạng thái có/không tiền nhiệm và kế hoạch Agent đã được thử. Schema động và validator buộc phản hồi khởi tạo khớp trạng thái này. Thay đổi có phiên bản; không sửa nguồn/phiên v1 đã đo.
- Chọn sáu case seed 42 trước khi xem kết quả v2; dùng năm dataset hiệu chỉnh, không mở phía xác nhận. Giữ nguyên các target có witness, model GPT-5 mini snapshot, reasoning low, registry tám model, dữ liệu/folds/metric.
- Chạy một quyết định mỗi case để review khởi tạo trước; sau đó tiếp tục đến checkpoint tám kết quả mỗi phiên chưa đạt target. Budget trong context vẫn là 24 slots, checkpoint là điểm tạm dừng vận hành có thể resume, không phải loại yêu cầu hay trần nhóm.
- Giới hạn bảo vệ giai đoạn **0,60 USD / 60 attempt** là quyết định vận hành nằm trong 5 USD được duyệt. Mức này chưa có nghĩa mỗi case cần 0,60 USD. Guard trước call vẫn yêu cầu đủ tiền dự phòng theo giới hạn request; chi phí thực báo bằng usage.

## Ta đã thu được gì để chọn trần?

- Đã có chi phí tới target thực cho ba case: **0,00943150; 0,01317650; 0,00321275 USD**. Không có call nào sau khi đạt target.
- Phoneme chi **0,02398425 USD** vẫn chưa đạt ở checkpoint, nên không được lấy số đó làm trần bảo đảm thành công. Khoảng còn thiếu khoảng 0,004955 macro-F1; target giữ nguyên vì đã có cấu hình chứng minh đạt.
- Hai case maximize có quỹ đạo riêng: Diabetes tăng khoảng **0,009392**, Breast-w tăng **0,012299** macro-F1. Phí hiện tại mô tả đoạn quỹ đạo đã quan sát, chưa chứng minh thêm tiền sẽ không cải thiện.
- Trong mẫu này, Madelon đạt ngưỡng cao hơn nhưng rẻ hơn Breast-w đạt ngưỡng thấp hơn. Không được áp giả định “khoảng cải thiện lớn luôn tốn tiền hơn”; mỗi nhóm cần đo riêng, trên nhiều case. Đây là quan sát từng case, chưa phải kết luận thống kê về các nhóm.

## Chất lượng reasoning: điều đã sửa và điều còn yếu

**Đã kiểm chứng:** cả sáu quyết định đầu nhận đúng trạng thái khởi tạo, không còn lỗi baseline tự nhận cải thiện so với tiền nhiệm. Tổng **112 claim số liệu trong 29 quyết định** qua đối chiếu; tất cả cấu hình thực thi hợp lệ.

**Ví dụ cập nhật có căn cứ:** Breast-w target giảm C không cải thiện, Agent chuyển sang RF rồi tăng số cây và đạt target. Breast-w maximize thử HGB kém incumbent, quay lại RF thử class_weight; điểm tăng. Có thể mở trực tiếp các decision/outcome trong bảng kết quả.

**Hạn chế có bằng chứng, không che bằng việc score tốt:**

- Madelon nói “single model-family switch” nhưng đồng thời đổi imputation/scaling/class_weight; không thể quy riêng mức cải thiện cho model.
- Diabetes nhiều lần đề nghị repeated CV trong conditional plan, dù folds cố định và thao tác này nằm ngoài tập hành động. Cấu hình thực thi vẫn hợp lệ; phần kế hoạch văn bản chưa được ràng buộc tương đương.
- Một reflection Breast-w maximize nhắc lại HGB thất bại ở lượt cũ, trong khi thí nghiệm ngay trước là RF đổi max_depth. ID/enum đúng không bảo đảm phần diễn giải nói đúng thí nghiệm gần nhất.

[Review định tính có trích quyết định và hash phản hồi](../artifacts/week7/grounded_stage1_v2/reasoning_review.json). Đây là ví dụ được đọc đối chiếu, không phải điểm rubric đầy đủ hoặc đánh giá mù. Không tuyên bố đã ngăn mọi hallucination.

## Đầu ra

- [Giao thức và cách tách ngân sách](../docs/GROUNDED_BUDGET_STUDY.md), [phê duyệt](../artifacts/week7/grounded_stage1_v2/authorization.json), [cấu hình](../configs/grounded_stage1_v2.json).
- [Runtime v2](../scripts/grounded_runtime_v2/runtime.py), [CLI theo giai đoạn](../scripts/run_grounded_stage.py), [phân tích chi phí offline](../scripts/summarize_grounded_stage.py).
- [Ledger](../artifacts/week7/grounded_stage1_v2/ledger.jsonl), [summary](../artifacts/week7/grounded_stage1_v2/summary.json), [live contract](../artifacts/week7/grounded_stage1_v2/live_contract.json), source archive giữ nguyên theo contract.
- [Kiểm tra đầu vào](../artifacts/week7/grounded_stage1_v2/preflight.json), [review trước khi mở rộng](../artifacts/week7/grounded_stage1_v2/initial_review.json), [35 test đạt](../artifacts/week7/grounded_stage1_v2/tests.log).

## Kiểm tra và bằng chứng

- 35 unit/regression test đạt: khởi tạo không phải improvement; schema/validator từ chối sai reflection; feedback thật vẫn so với incumbent; resume không lặp API/ML; nguồn v1 giữ nguyên; hạn mức mới chỉ tính probe một lần.
- Preflight sáu case kiểm tra development/folds/baseline/nhóm, context không chứa witness. Sau đó hai lệnh live `--phase initial` và `--phase trajectory`, không chạy ma trận lớn ngầm.
- Script phân tích đối chiếu hash nguồn/archive, result commit, macro-F1 từ confusion matrices, chi phí từng response, điểm incumbent và không call sau target. Tổng 29 response có usage, không có attempt chưa rõ usage ở giai đoạn này.
- Số tiền quy đổi theo bảng giá Standard đã đối chiếu trong báo cáo 025; không thay thế hóa đơn riêng của nhà cung cấp API trung gian.
- [Đối soát cuối](../artifacts/week7/grounded_stage1_v2/verification.json): ledger/analysis/summary khớp, nguồn các phiên bản và reference cũ nguyên hash, không có attempt chưa rõ usage; kiểm tra liên kết tài liệu và giữ trần nhóm chưa gán.

## Hạn chế và việc chưa làm

- Mỗi nhóm mới có **một case/seed**, chỉ đo phía hiệu chỉnh. Không lấy số tiền của một case làm sáu trần chính thức; mọi trần trong partition vẫn `null`.
- Phoneme và hai maximize là quỹ đạo tạm dừng, không phải bằng chứng bế tắc hoặc tối ưu toàn cục. Breast-w target vượt rất nhỏ trên CV cố định, không khẳng định khác biệt có ý nghĩa thống kê.
- V1 và v2 có prompt khác; MAGIC v1 đạt bằng một call, v2 bằng ba call. Một cặp phiên không đủ quy chênh lệch này cho sửa prompt; không trộn hai phiên bản thành cùng mẫu hiệu chỉnh.

## Bước tiếp theo

1. Làm rõ protocol cố định, thay đổi cấu hình thực tế và kế hoạch gắn với experiment gần nhất trong context phiên bản kế tiếp; kiểm tra offline các lỗi vừa quan sát trước khi mở rộng có phí.
2. Tiếp tục hiệu chỉnh trên các case/seed còn lại với phiên bản đã khóa, ưu tiên dữ liệu giúp chọn trần; giữ toàn bộ lỗi và phiên chưa đạt trong thống kê.
3. Khóa trần đề xuất từ hiệu chỉnh rồi chạy phía xác nhận. Ngân sách mới còn 4,89822325 USD, mọi giai đoạn tiếp tục phải tính cộng dồn trong hạn mức 5 USD.
