# Benchmark lựa chọn LLM — trần v2

**Rà soát 28/11/2026:** bảng dưới là kết quả lịch sử với Agent/3-fold và trần v2. Đã đối chiếu trần v4: GPT-5 mini vẫn dẫn đầu khi chỉ thay cap trên log cũ, nhưng chưa có benchmark ba model cùng Agent v7/9-fold. Có thể dùng lại dữ liệu, công cụ chấm và phiên GPT-5 mini v7; cần bổ sung hai model đối chứng. Xem [báo cáo 059](../reports/059-model-selection-reuse-under-v4.md).

**Cập nhật 16/11/2026.** Đã đối chiếu đủ **18 cặp: 3 model × 6 case chung**, tận dụng log cũ và chạy thêm đúng phần thiếu. **GPT-5 mini low vẫn được chọn**, điểm T/G/V là **76,19/100**. [Cấu hình chọn model v2](../configs/selected_llm_v2.json).

Đây là benchmark chọn LLM cho bộ lập kế hoạch. Phép so sánh năm phương pháp ML trong `MAIN_BENCHMARK_RESULTS.md` là một thí nghiệm khác: có bảng test đối chiếu dưới trần v2 và liên kết tới đợt development sau sửa. [Báo cáo tổng hợp đến 19/11](../reports/048-comprehensive-budget-model-and-system-results.md).

## 1. Tiêu chí và bảng điểm hiện hành

Giữ nguyên trọng số người dùng đã chọn, không đổi sau khi thấy kết quả v2. Ngân sách chỉ là điều kiện, không cộng điểm vì rẻ và không dùng phá hòa.

| Tiêu chí | Điểm tối đa | Cách tính |
| --- | ---: | --- |
| T — Đạt target | 50 | `50 × số target đạt / 4` |
| G — Cải thiện Maximize | 30 | `30 × trung bình [(best − LR)/(1 − LR)]` trên 2 case Maximize; chặn tỷ lệ trong [0,1] |
| V — Đề xuất được thực thi | 20 | `20 × số proposal được thực thi / số API response` |
| Ngân sách | Không tính điểm | Dừng trước call không đủ tiền; không dùng kết quả sau điểm dừng, không bù tiền giữa case |

| Hạng | Model | Target đạt | T /50 | G /30 | V /20 | Tổng /100 | Tiền tố trong trần |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | **GPT-5 mini low** | 4/4 | 50,00 | 6,51 | 19,69 | **76,19** | 6/6 |
| 2 | GPT-4.1 mini | 4/4 | 50,00 | 5,50 | 18,11 | **73,61** | 6/6 |
| 3 | GPT-5.4 nano low | 3/4 | 37,50 | 4,12 | 18,93 | **60,55** | 6/6 |

Tổng tính từ số chưa làm tròn. V lần lượt là **63/64, 48/53 và 71/75**; response bị từ chối vẫn ở mẫu số. Một cấu hình chạy được nhưng không tăng CV vẫn được tính V, hiệu quả nằm ở T/G. V **không phải** tỷ lệ reasoning đúng. G cũng không chuẩn hóa để model đứng đầu tự động nhận đủ 30 điểm.

**Kết luận:** GPT-5 mini đứng đầu theo tiêu chí đã thống nhất, hơn GPT-4.1 mini khoảng 2,58 điểm. Đây là kết quả quan sát trên bộ screening này, chưa chứng minh khác biệt có ý nghĩa thống kê hoặc GPT-5 mini tốt nhất về reasoning.

## 2. Cùng sáu case, trần nào?

| Dataset, seed 42 | Yêu cầu | Nhóm | Cap v2 USD/phiên |
| --- | --- | --- | ---: |
| MAGIC | Target 2 | Target thấp — A | 0,021 |
| Phoneme | Target 2 | Target cao — A | 0,071 |
| Breast-w | Target 1 | Target thấp — B | 0,041 |
| Madelon | Target 1 | Target cao — B | 0,022 |
| Diabetes | Maximize | A | 0,089 |
| Breast-w | Maximize | B | 0,104 |

Ba model dùng cùng case, LR khởi tạo, fold, metric, không gian hành động, prompt/validator và ngân sách tối đa 24 kết quả ML. Snapshot được giữ: `gpt-5-mini-2025-08-07` (low), `gpt-4.1-mini-2025-04-14`, `gpt-5.4-nano-2026-03-17` (low); output tối đa 4.000 token. Các target giữ bằng chứng witness cũ, không đặt lại target để model dễ đạt.

## 3. Benchmark cũ tận dụng được gì?

| Phần xử lý | Số cặp | Kết quả |
| --- | ---: | --- |
| Giữ nguyên phần đã chấm | 14 | Không cần gọi API hay train lại |
| Cắt tiền tố theo trần mới | 2 | GPT-5 mini/Diabetes: 24 → 19 response; nano/Madelon: 10 → 7 |
| Mở rộng bằng log đã có | 1 | GPT-5 mini/Breast-w Maximize: 19 → 23 response, không gọi API |
| Chạy tiếp phần thiếu | 1 | GPT-4.1 mini/Breast-w: thêm 4 response, 2 experiment, sau đó dừng do 2 output không hợp lệ liên tiếp |

Hai chi phí phiên cũ không thể bê nguyên sang v2: GPT-5 mini/Diabetes **0,10234825 > 0,089 USD**; nano/Madelon **0,02565675 > 0,022 USD**. Ta giữ dữ liệu lịch sử nhưng chỉ chấm kết quả trước bước đầu tiên không được guard v2 cho phép. Không xóa chi phí đã phát sinh khỏi ledger nghiên cứu.

Không chỉ so tổng tiền với cap: mỗi request phải vượt qua kiểm tra **tiền đã dùng + reservation của request đó ≤ cap**. Token input được đếm từ messages/schema đã lưu, với profile riêng cho từng snapshot; giá và output cap giữ nguyên. Profile được fit hồi cứu từ log cũ trước phần chạy thêm, cả ba allowance input dương đều bằng 0; đây không phải bảo đảm số token do nhà cung cấp cam kết. Bốn response mới đều nằm trong ước lượng.

GPT-4.1 mini trước đây có 20 kết quả ML và dừng trước transport do guard cũ. Nhánh mới giữ nguyên byte của 20 kết quả, chỉ tiếp tục phần còn lại. Sau 2 experiment, 2 response bị từ chối vì nhãn hành động không khớp thay đổi cấu hình, nên kết thúc ở **22/24 kết quả** theo giao thức. Không sửa prompt riêng, không chạy lại để loại lỗi. Các phiên cũ đã dừng vì output không hợp lệ cũng được giữ nguyên.

## 4. Chi phí và phạm vi kết luận

| Model | Tổng chi phí tính vào ngân sách của các tiền tố được chấm |
| --- | ---: |
| GPT-5 mini low | 0,26227925 USD |
| GPT-4.1 mini | 0,18606760 USD |
| GPT-5.4 nano low | 0,17458025 USD |

Đây là chi phí tương ứng các tiền tố chấm điểm, **không phải khoản tiền vừa chi mới**. Phần gọi mới chỉ **0,01454680 USD theo usage**, hoặc **0,01665880 USD tính vào ngân sách**. Tổng nghiên cứu hiện **4,24144285/5 USD**.

Benchmark v2 là **replay tiền tố có kiểm tra + một nhánh chạy bổ sung**, không phải 18 phiên vừa chạy lại live dưới cap mới. Mỗi quyết định được đối chiếu với lịch sử/memory và cấu hình thực thi; không lấy bước tốt nằm sau điểm phải dừng. Input dùng số lượt ML còn lại, không thay prompt theo cap USD nên prefix được tái sử dụng theo cùng giao thức.

Giới hạn: một seed, sáu case trên năm dataset; cap hiệu chỉnh bằng GPT-5 mini nên chưa thể coi ngân sách là trung lập tuyệt đối giữa model. Chưa chấm đầy đủ chất lượng reasoning E/H/A/F/U cho cả ba ứng viên. Không dùng điểm T/G/V để khẳng định lập luận luôn đúng hoặc model vượt mọi lựa chọn khác.

## 5. Minh chứng mở khi trình bày

- [18 kết quả từng case, có link quyết định](../artifacts/week7/model_selection_v2/RESULTS.md).
- [Số liệu và bảng điểm đầy đủ](../artifacts/week7/model_selection_v2/analysis.json), [kiểm tra](../artifacts/week7/model_selection_v2/verification.json).
- [Contract phần chạy thêm](../artifacts/week7/model_selection_v2/extension_contract.json), [ledger mới](../artifacts/week7/model_selection_v2/ledger.jsonl), [profile token riêng mỗi model](../artifacts/week7/model_selection_v2/profiles.json).
- [Mã tính lại benchmark](../scripts/rebenchmark_selection_v2.py), [mã chạy phần thiếu](../scripts/extend_selection_v2.py).
- [Báo cáo đầu việc 037](../reports/037-llm-selection-under-budget-v2.md), [bản trình bày v1 lưu lại](LLM_SELECTION_BENCHMARK_V1.md).
