# 059 — Khả năng dùng lại benchmark chọn LLM sau sáu trần v4

**Ngày:** 2026-11-28  
**Liên quan roadmap:** benchmark chọn LLM sau hiệu chỉnh ngân sách  
**Trạng thái:** hoàn tất đối chiếu offline; chưa chạy so sánh LLM trên giao thức hiện hành.

## Kết quả chính

**Không cần làm lại toàn bộ phần chọn model. Cần làm mới phần so sánh các ứng viên trên cùng Agent v7/9-fold, dùng lại dữ liệu, witness, công cụ chấm và các phiên GPT-5 mini tương thích đã có.**

- Tái lập đúng 18/18 kết quả chọn model v2 trước khi thay trần; đối soát 200 response và 190 action đã thực thi. Không gọi API, không train mới.
- Khi chỉ thay sáu trần và giữ nguyên Agent/3-fold cũ: 8/18 tiền tố giữ nguyên, 9 phải cắt ngắn, 1 mở rộng được từ log sẵn có. Có 7/18 tiền tố từng chấm có chi phí thực dùng vượt trần mới; kiểm tra trước request khiến thêm các phiên phải dừng dù tổng usage cũ chưa vượt trần.
- GPT-5 mini vẫn đứng đầu trong phép đối chiếu chỉ thay trần. Đây là bằng chứng lịch sử để giữ model trong danh sách ứng viên, **chưa phải kết luận model tốt nhất trên Agent v7/9-fold**.

## 1. Vì sao không giữ nguyên bảng chọn model?

| Thành phần | Benchmark chọn model cũ | Giao thức đã xác định trần mới | Hệ quả |
| --- | --- | --- | --- |
| Agent | grounded-derived-v4; memory/typed plan cũ | planning_v7 và nhánh sửa đề xuất | Prompt, schema, validator, chiến lược khám phá khác; không ghép kết quả như cùng một Agent |
| Đánh giá ML | 3-fold | 3 lần × 3-fold = 9-fold | Điểm feedback, baseline, witness và thứ tự cấu hình có thể đổi |
| Xử lý output lỗi | Tối đa 2 lần đề xuất trong giao thức cũ | Nhánh repair sau 4 lần từ chối, giới hạn output riêng | Tỷ lệ V và chi phí có thể đổi |
| Trần | Policy v2 | Policy v4 | Phải dừng tại request đầu tiên không được phép, không chọn kết quả tốt sau điểm dừng |
| Model | Ba snapshot đã đo | Đợt xác định trần mới chỉ có GPT-5 mini | Chưa có phép đối chiếu ba model trên cùng giao thức mới |

Không thể chỉ chấm lại điểm của cấu hình cũ trên 9-fold rồi giữ nguyên chuỗi quyết định LLM: feedback thay đổi có thể làm model chọn bước tiếp theo khác. Target cũ đo trên 3-fold cũng không được chuyển thẳng sang 9-fold.

## 2. Kết quả đối chiếu riêng ảnh hưởng của trần

Giữ nguyên bốn target, hai Maximize và trọng số T=50, G=30, V=20 của benchmark cũ. Chỉ đổi các cap số học sang v4. **Bảng dưới là phân tích độ nhạy trên log cũ, không phải bảng chọn model v4.**

| Model | Điểm đã công bố v2 | Điểm khi chỉ thay trần | Target đạt trong trần mới |
| --- | ---: | ---: | ---: |
| GPT-5 mini low | 76.19 | 62.37 | 3/4 |
| GPT-4.1 mini | 73.61 | 48.96 | 2/4 |
| GPT-5.4 nano low | 60.55 | 35.21 | 1/4 |

T = 50 × tỷ lệ target đạt; G = 30 × trung bình phần cải thiện `(best−LR)/(1−LR)` trên hai Maximize; V = 20 × số proposal thực thi / số response. Ngân sách vẫn là điều kiện, không cộng điểm vì rẻ. V không đánh giá độ đúng của lý giải; chấm reasoning/feedback thuộc rubric riêng.

Chi tiết số response được chấm dưới v2 → khi chỉ thay cap sang v4:

| Case cũ, seed 42 | GPT-5 mini | GPT-4.1 mini | GPT-5.4 nano |
| --- | ---: | ---: | ---: |
| MAGIC — Target thấp A | 1 → 1 | 1 → 1 | 5 → 3 |
| Phoneme — Target cao A | 10 → 10 | 14 → 12 | 11 → 11 |
| Breast-w — Target thấp B | 9 → 1 | 7 → 2 | 11 → 3 |
| Madelon — Target cao B | 2 → 2 | 2 → 2 | 7 → 8 |
| Diabetes — Maximize A | 19 → 7 | 5 → 5 | 23 → 14 |
| Breast-w — Maximize B | 23 → 14 | 24 → 17 | 18 → 18 |

Số trên là **API response**, không phải số lượt ML; LR không gọi LLM, output bị từ chối vẫn tính tiền. Nano/Madelon có sẵn 10 response: trần v2 cho chấm 7, cap mới cho chấm 8; không cần gọi thêm. Các lần dừng vì output không hợp lệ được giữ nguyên, không tự coi là phiên thiếu để chạy lại.

Ví dụ quan trọng: GPT-5 mini/Breast-w Target thấp B trước đạt sau 9 response; cap 0,012 USD chỉ cho phép 1 response trong lịch sử cũ và chưa đạt target. Đây là lý do không được giữ nguyên 4/4 target và 76,19 điểm cũ dưới trần mới.

## 3. Phần nào tận dụng được?

| Thành phần | Quyết định | Điều kiện |
| --- | --- | --- |
| Tiêu chí T/G/V và trọng số 50/30/20 | Giữ | Nếu mở rộng số case, dùng tỷ lệ tương ứng và khóa cách cân bằng dataset/seed/nhóm trước khi chạy; không giữ mẫu số 4/2 một cách máy móc |
| Ba snapshot LLM | Giữ làm danh sách ứng viên ban đầu | Không khẳng định bao quát mọi model; cùng prompt/schema/giao thức, cấu hình reasoning hỗ trợ như đã định |
| Dataset tải về, nguồn công khai và cấu hình witness | Giữ | Dùng kết quả witness đã đo trên đúng 9-fold; không dùng điểm 3-fold cũ |
| Loader, runner, registry, kiểm tra ngân sách, ledger và cách chấm | Giữ các thành phần phù hợp | Dùng phiên bản v7/repair và kiểm tra trước request; không sửa prompt riêng cho từng model |
| 18 chuỗi chọn model cũ | Giữ làm lịch sử và chẩn đoán | Không coi là 18 phiên của giao thức hiện hành, kể cả 8 tiền tố không bị cắt |
| Các chuỗi GPT-5 mini v7 trong đợt trần mới | Có thể dùng lại theo tiền tố | Cùng snapshot, dữ liệu/fold/seed, prompt/schema/validator/repair, 24 lượt và cache semantics; áp stop theo từng mục tiêu/cap |
| Cache ML mới | Dùng lại khi trùng đầy đủ điều kiện | So receipt dữ liệu/fold/config/phiên bản thư viện/giao thức; cùng tên model hoặc cùng điểm chưa đủ |
| Hai model đối chứng trên v7/9-fold | Cần chạy bổ sung | Không có bằng chứng tương thích trong benchmark chọn model cũ; không cần chạy lại GPT-5 mini nếu giữ nguyên giao thức |

Đã lập danh mục **24 phiên GPT-5 mini trên 8 dataset × 3 seed** ở tập hiệu chỉnh. Danh mục phủ đủ sáu nhóm:

| Nhóm | Số mục tiêu có sẵn trong 24 quỹ đạo |
| --- | ---: |
| Target thấp A | 10 |
| Target cao A | 11 |
| Target thấp B | 8 |
| Target cao B | 10 |
| Maximize A | 9 |
| Maximize B | 15 |

Có 39 target có witness và 24 mục tiêu Maximize trong danh mục. **63 mục tiêu này không phải 63 phiên độc lập**: một quỹ đạo có thể được đánh giá với nhiều điều kiện dừng. Đây là tài nguyên có thể dùng, chưa phải ma trận benchmark mới đã khóa. Không chọn các case chỉ vì biết GPT-5 mini thắng.

## 4. Bước tiếp theo đề xuất

1. Khóa ma trận chọn model từ dữ liệu development đã có, phủ sáu nhóm và nhiều seed, dựa vào metadata/witness; giữ cùng ma trận cho ba ứng viên. Khóa cách tính T/G/V cân bằng trước khi xem kết quả đối chứng.
2. Dùng lại tiền tố GPT-5 mini v7 phù hợp; chạy hai model đối chứng với cùng v7/9-fold và trần v4. Một chuỗi chung có thể phục vụ nhiều target bằng bộ dừng bên ngoài, vì target/cap không đi vào prompt. Dừng thu thập khi đã đủ cho các mục tiêu được giao, không mặc định trả tiền để cả phiên luôn đủ 24 lượt.
3. Lập bảng điểm mới rồi quyết định có đổi LLM hay không. Mọi lần từ chối, timeout và tiền đã dùng phải được tính; trường hợp không đạt giữ trong mẫu. Không thay model chỉ vì một vài case thuận lợi.
4. Sau khi khóa Agent/model, dùng dataset chưa được dùng để sửa/chọn hệ thống cho đánh giá cuối. Dataset từng dùng hiệu chỉnh trần hoặc chọn model không trở lại thành dữ liệu kiểm tra độc lập.

## Kiểm tra và bằng chứng

- Chạy `.venv/bin/python scripts/audit_selection_reuse_v4.py`: tái lập 18/18 tiền tố v2, đối soát giá/token/context và binding 200 response, 190 action; kiểm tra hash nguồn cũ và phiên bản v7/repair/registry hiện hành.
- [Kết quả offline từng cặp](../artifacts/model_selection_reuse_v4/analysis.json), [danh mục phiên v7 có thể dùng lại](../artifacts/model_selection_reuse_v4/reference_inventory.json), [mã đối chiếu](../scripts/audit_selection_reuse_v4.py).
- [Benchmark v2 lịch sử](../artifacts/week7/model_selection_v2/analysis.json), [sáu trần v4](../configs/grounded_cost_policy_v4.json), [báo cáo xác nhận trần 058](058-six-group-cap-validation-results.md).
- Toàn bộ kết luận ở đây dựa trên artifact thực nghiệm của repo; đây là kiểm tra tính tương thích và tính lại số liệu, không phải đề xuất phương pháp khoa học mới hoặc khảo sát model mới. Không dùng số liệu ngoài để thay kết quả chưa chạy.

## Hạn chế và trạng thái cấu hình

- Chưa có bảng so sánh ba LLM trên Agent v7 dưới cap v4; chưa thể khẳng định thứ hạng sẽ giữ nguyên. Phép replay chỉ thay tiền ở mục 2 không bù được khác biệt giao thức.
- Trần được fit bằng GPT-5 mini; dữ liệu dự kiến tận dụng đã tham gia phát triển policy. Phép chọn model tiếp theo là screening trên development, không phải kiểm chứng tổng quát độc lập và không hoàn toàn trung lập với model hiệu chỉnh.
- Chưa gọi API/train thêm; chưa đổi `selected_llm_v2.json`, runner mặc định hoặc bảng so sánh năm phương pháp. Không ghép kết quả các Agent v8/v9 probe một bước vào chuỗi v7 cả phiên.
- Rubric reasoning/feedback giữ là đầu việc riêng. Chưa chấm thêm hoặc dùng điểm rubric chưa có để thay thứ hạng.
