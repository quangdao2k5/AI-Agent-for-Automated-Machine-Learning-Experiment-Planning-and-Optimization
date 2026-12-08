# Báo cáo các công việc gần đây — Phân nhóm, trần chi phí, chọn LLM và cải thiện kết quả

**Cập nhật: 22/11/2026.**

**Trình tự công việc:** phân loại yêu cầu → đo và xác nhận trần từng nhóm → benchmark chọn LLM → chạy so sánh 5 phương pháp → phân tích kết quả chưa đạt → cải tiến và kiểm chứng lại.

**Trạng thái hiện tại:** đã có sáu trần dùng trong pilot và chọn GPT-5 mini theo các trần đó; độ đại diện của cách hiệu chỉnh ngân sách cần được kiểm tra lại. Đã hoàn tất so sánh toàn phiên sau sửa; Agent có feedback hơn LR khởi tạo nhưng chưa hơn nhánh không feedback. Thử nghiệm mới nhất v9 xử lý tốt tính hợp lệ của action, chưa chứng minh cải thiện chất lượng đủ để thay phiên bản đánh giá toàn phiên.

## 1. Phân loại sáu nhóm như thế nào?

Bộ bài toán dùng dữ liệu OpenML, gồm **64 yêu cầu trên 11 dataset: 31 target có cấu hình chứng minh đạt được và 33 Maximize**; không có nghĩa đã chạy API đủ cả 64. Tìm cấu hình công khai nằm trong registry, chạy lại trên đúng dữ liệu/fold/macro-F1 của dự án rồi mới dùng để xây target. Cấu hình chứng minh giữ ở evaluator, không đưa lời giải cho Agent.

Ví dụ Breast-w seed 42: LR (Logistic Regression khởi tạo) đo lại **0,964171**, Extra Trees theo run OpenML 10592483 đạt **0,972395**. Điểm đó chứng minh target khả thi, không phải điểm tối đa dataset. Phía hiệu chỉnh ban đầu gồm Diabetes, Breast-w, MAGIC, Phoneme, Madelon; dữ liệu xác nhận được tách riêng. [Catalog target và nguồn cấu hình](../artifacts/week7/grounded_partition_v1/CATALOG.md).

### 1.1. Chia theo đặc điểm dữ liệu và mục tiêu

| Profile | Điều kiện trên dữ liệu development |
|---|---|
| **A** | Đồng thời: không thiếu giá trị, ≤30 feature, tỷ lệ lớp thiểu số ≥20%. |
| **B** | Có ít nhất một: thiếu giá trị, >30 feature, hoặc tỷ lệ lớp thiểu số <20%. |

Trong mỗi profile có ba loại mục tiêu: **target với khoảng cải thiện thấp hơn**, **target với khoảng cải thiện cao hơn**, **Maximize**. Vì vậy có **2 × 3 = 6 nhóm**, không chia theo bước xử lý; mọi nhóm vẫn được dùng toàn bộ workflow và tám model.

Với target đã có witness, tính:

```text
p = (target macro-F1 − baseline LR) / (1 − baseline LR)
```

`p` là phần khoảng cách từ LR tới điểm 1 mà yêu cầu muốn cải thiện. Ví dụ minh họa LR = 0,80, target = 0,84 thì p = 0,04/0,20 = 0,20. **Không dùng p để tự sinh target**, không coi p là xác suất thành công hoặc tiền phải chi.

### 1.2. Điểm chia thấp/cao được tính, không đặt tùy ý

Chỉ dùng phía hiệu chỉnh: tính p của từng target, lấy **trung vị p trong từng dataset**, rồi lấy **trung vị các giá trị dataset trong cùng profile**. Trung vị là giá trị giữa sau khi sắp xếp; nếu số lượng chẵn, lấy trung bình hai giá trị giữa. Cách làm này tránh dataset có nhiều case chi phối điểm chia.

| Profile | Trung vị p từng dataset hiệu chỉnh | Điểm chia cuối |
|---|---|---:|
| A | MAGIC: 0,2890467818; Phoneme: 0,5302297980 | **0,4096382899** |
| B | Breast-w: 0,1672359214; Madelon: 0,3301497069 | **0,2486928141** |

Mỗi profile hiện có hai dataset có target nên bước cuối là trung bình hai số trên. Diabetes vẫn dùng hiệu chỉnh Maximize nhưng không có target cải thiện hợp lệ để tính điểm chia. **Hai điểm chia được khóa trước khi chạy Agent trên bộ này**, không dùng chi phí/kết quả Agent để đổi nhóm.

Các số hiển thị được làm tròn cho dễ đọc; mã phân loại dùng đầy đủ độ chính xác trong snapshot.

| Nhóm | Điều kiện phân loại | Trần hiện hành USD/phiên |
|---|---|---:|
| 1. Target thấp hơn — A | Profile A, p ≤ 0,4096382899 | **0,021** |
| 2. Target cao hơn — A | Profile A, p > 0,4096382899 | **0,071** |
| 3. Target thấp hơn — B | Profile B, p ≤ 0,2486928141 | **0,041** |
| 4. Target cao hơn — B | Profile B, p > 0,2486928141 | **0,022** |
| 5. Maximize — A | Profile A, không có target cố định | **0,089** |
| 6. Maximize — B | Profile B, không có target cố định | **0,104** |

**Ví dụ phân loại thật:** Breast-w seed 42 thuộc B; với target 0,972395 và LR 0,964171, p ≈ **0,22954 < 0,24869** → nhóm 3 → trần **0,041 USD**. Với bài toán mới, giữ nguyên ranh giới, đo LR rồi phân nhóm; không chạy LLM thử trước để tìm trần riêng.

**Căn cứ và phần tự thiết kế:** COCO cung cấp cách nhìn đạt target/đánh giá trong budget; Auto-sklearn 2.0 có hướng chọn chính sách theo đặc điểm dataset. Dự án tham khảo các hướng đó, nhưng **sáu nhóm và mốc 30 feature/20% do dự án chọn**, chưa chứng minh là ranh giới tối ưu. Hai điểm chia p có số liệu tính cụ thể; không xếp sáu nhóm thành thang dễ–khó. [Quy tắc và nguồn nghiên cứu](../docs/GROUNDED_CASE_GROUPS.md), [snapshot điểm chia](../configs/grounded_partition_v1.json).

## 2. Tính và xác nhận trần chi phí

### 2.1. Từ quỹ đạo thực nghiệm tới trần nhóm

1. **Thu quỹ đạo hiệu chỉnh bằng GPT-5 mini low.** Pilot ban đầu có 18 case, ba case/nhóm. Với Maximize v2, mở rộng thành 7 quỹ đạo A và 4 quỹ đạo B có mốc chất lượng; dữ liệu chuyển sang hiệu chỉnh không còn tính là xác nhận độc lập.
2. **Xác định mốc chất lượng.** Target: lần đầu best-CV đạt ngưỡng. Maximize: lần đầu đạt `LR + 0,95 × (best_cả_phiên − LR)` trong quỹ đạo hoàn tất tối đa 24 kết quả. Nếu chưa đạt hoặc gián đoạn, ghi riêng; không gọi tiền đã chi là tiền chắc chắn đủ để thành công.
3. **Tính ngân sách đủ để đi tới mốc.** Mỗi request phải có đủ tiền đã dùng cộng phần dự tính cho chính request đó; lấy mức lớn nhất cần có trên đường tới mốc.
4. **Chốt trần nhóm.** Lấy mức lớn nhất của các case hiệu chỉnh được dùng trong nhóm, làm tròn lên 0,001 USD; khóa trước phần xác nhận.

```text
r_i = (token input ước lượng của request i × giá input
       + giới hạn token output × giá output) / 1.000.000

C_case = max(chi phí trước request i + r_i), với i chạy tới mốc chất lượng
Trần nhóm = làm tròn lên 0,001 USD của max(C_case trong nhóm)
```

Token input được đếm từ messages/schema thực tế; output limit hiệu chỉnh là 4.000 token. Sau response, hạch toán usage đã biết. **r_i là tiền cần có trước khi gửi request i, không phải khoản cộng cho một call thứ 25**; đã bỏ khoản cộng cố định 0,022548 USD của bản cũ. Bộ đếm local vẫn là ước lượng, không phải bảo đảm từ nhà cung cấp.

| Nhóm | Case quyết định mức lớn nhất | Mức cần để đi tới mốc → trần USD |
|---|---|---:|
| 1 | MAGIC, seed 137, target 2 | 0,02007225 → **0,021** |
| 2 | Phoneme, seed 137, target 2 | 0,07014600 → **0,071** |
| 3 | Breast-w, seed 42, target 1 | 0,04063425 → **0,041** |
| 4 | Madelon, seed 2026, target 1 | 0,02126825 → **0,022** |
| 5 | Banknote, seed 2026 | 0,08822975 → **0,089** |
| 6 | QSAR, seed 42 | 0,10392350 → **0,104** |

Các mức trước làm tròn là **ngân sách cần để guard cho phép chạy tới mốc**, không phải tiền đã thanh toán. Nhóm 6 gồm 0,019998 USD giữ cho hai request QSAR cũ chưa rõ usage; đây là sự cố có log, không phải khoản giả định cộng cho mọi case. Nhóm 4 rẻ hơn nhóm 3 phản ánh các quỹ đạo quan sát, không chứng minh target cao nói chung dễ/rẻ hơn.

### 2.2. Kiểm tra trần có giữ được chất lượng không?

- **Target:** replay bảy case xác nhận cũ dưới trần mới, giữ được **cả sáu target từng đạt**; một case APS vốn chưa đạt vẫn chưa đạt. Đây là kiểm tra hồi cứu.
- **Maximize:** khóa hai trần rồi thu bốn quỹ đạo mới; so best trong đoạn được trần cho phép với best cả phiên. EEG seed 731 giữ **96,51% gain**; EEG seed 991, Gina và Ozone giữ **100%**. Đạt 2/2 case mỗi nhóm theo tiêu chí khóa trước.

Đợt thu quỹ đạo Maximize dùng hạn mức 0,20 USD/case để có đối chứng đủ 24 lượt, **sau đó replay** trần 0,089/0,104 USD; không gọi đây là bốn phiên live bắt đầu với cap thấp. Mốc 95% là phần cải thiện giữ được, không phải 95% xác suất thành công. Đây là policy pilot, chưa chứng minh trần tối ưu cho mọi bài toán; sửa Agent sau này vẫn cần kiểm chứng lại chất lượng dưới trần. [Tính trần và xác nhận](036-expanded-budget-confirmation.md), [policy hiện hành](../configs/grounded_cost_policy_v2.json).

## 3. Benchmark chọn LLM: bộ kiểm, cách chấm và quyết định

### 3.1. Cho các model làm cùng việc

**3 LLM × 6 case = 18 cặp**, cùng seed 42, LR, fold, metric, prompt/validator, registry và tối đa 24 kết quả ML. Bốn case target là MAGIC, Phoneme, Breast-w, Madelon, lần lượt nhóm 1–4; hai case Maximize là Diabetes nhóm 5 và Breast-w nhóm 6. Áp đúng trần trong mục 1.

Snapshot: GPT-5 mini `2025-08-07` (low), GPT-4.1 mini `2025-04-14`, GPT-5.4 nano `2026-03-17` (low). Đánh giá dưới trần v2 tận dụng log đã kiểm chứng, cắt tại request đầu không đủ ngân sách và bổ sung phần thiếu; **không phải 18 phiên đều vừa chạy lại từ đầu**. Không lấy điểm đạt sau lúc phải dừng.

### 3.2. Quy đổi thành điểm /100

| Tiêu chí | Điểm tối đa | Công thức | Ý nghĩa |
|---|---:|---|---|
| **T — Đạt target** | **50** | `50 × số target đạt / 4` | Ưu tiên đáp ứng yêu cầu; mỗi target đạt được 12,5 điểm. |
| **G — Cải thiện Maximize** | **30** | `30 × (g₁ + g₂)/2`, với `g = (best − LR)/(1 − LR)`, chặn g trong [0,1] | Đo phần khoảng cách tới 1 được cải thiện trên hai case Maximize. |
| **V — Đề xuất được thực thi** | **20** | `20 × số proposal thực thi / số response API` | Đo mức sử dụng được của đầu ra; response bị từ chối vẫn nằm trong mẫu số. |
| **Ngân sách** | **Không tính điểm** | Chỉ chấm đoạn kết quả được guard cho phép trong trần | Không thưởng thêm vì rẻ hoặc chuyển tiền thừa giữa case. |

**Tổng = T + G + V.** Trọng số 50/30/20 là lựa chọn của dự án đã thống nhất trước khi chấm lại dưới v2, không phải chuẩn từ bài báo. V không đánh giá lời giải thích đúng: cấu hình hợp lệ nhưng không tăng F1 vẫn nhận V; hiệu quả nằm ở T/G. G không tự cho model đứng đầu đủ 30 điểm.

Phân biệt hai tỷ lệ: **95% ở bước chốt trần** so với phần cải thiện tốt nhất quan sát trong phiên; **g để chấm G** so với khoảng cách từ LR tới điểm 1. Chúng phục vụ hai phép đánh giá khác nhau.

### 3.3. Ví dụ tính đầy đủ — GPT-5 mini

| Thành phần | Số liệu thực đo và phép tính |
|---|---|
| T | Đạt 4/4 target → `50 × 4/4 = 50`. |
| g₁ — Diabetes | LR 0,731371 → best 0,740763; `(best − LR)/(1 − LR) ≈ 0,03496346`. |
| g₂ — Breast-w | LR 0,964171 → best 0,978457; `(best − LR)/(1 − LR) ≈ 0,39872295`. |
| G | `30 × (0,03496346 + 0,39872295)/2 ≈ 6,505296`. |
| V | 63 proposal thực thi / 64 response → `20 × 63/64 = 19,6875`. |
| **Tổng** | `50 + 6,505296 + 19,6875 = 76,192796` → **76,19/100**. |

LR/best trong ví dụ hiển thị làm tròn; phép chấm dùng số đầy đủ. Tổng cũng lấy số chưa làm tròn, nên cộng các cột hiển thị hai chữ số có thể lệch 0,01.

| LLM | Target đạt | T /50 | G /30 | V /20 | Tổng /100 |
|---|---:|---:|---:|---:|---:|
| **GPT-5 mini low** | **4/4** | 50,00 | 6,51 | 19,69 | **76,19** |
| GPT-4.1 mini | 4/4 | 50,00 | 5,50 | 18,11 | 73,61 |
| GPT-5.4 nano low | 3/4 | 37,50 | 4,12 | 18,93 | 60,55 |

V hai model còn lại tính từ **48/53** và **71/75**. Cả ba được chấm trên sáu đoạn quỹ đạo trong trần. Chọn **GPT-5 mini low** vì tổng cao nhất trên bộ kiểm này, hơn GPT-4.1 mini khoảng 2,58 điểm; chưa khẳng định tốt nhất nói chung hoặc tốt nhất về reasoning. Bộ kiểm nhỏ, trần hiệu chỉnh bằng GPT-5 mini, chưa chấm reasoning đầy đủ cho cả ba hoặc benchmark lại trên v9. [Điểm nguồn và từng case](../artifacts/week7/model_selection_v2/analysis.json), [bản benchmark chi tiết](../docs/LLM_SELECTION_BENCHMARK.md).

## 4. Với LLM đã chọn, kết quả 5 phương pháp thay đổi ra sao?

### 4.1. Cách so sánh

Giữ **GPT-5 mini low** cho hai nhánh LLM. Cùng dữ liệu/split/fold/registry tám model, LR khởi tạo và tối đa **24 kết quả ML gồm LR**; tất cả yêu cầu trong phần này là **Maximize**. Các phiên LLM áp trần nhóm A/B, baseline CPU không tốn API nhưng vẫn bị giới hạn lượt ML.

| Phương pháp | Cách chọn cấu hình tiếp theo | Vai trò đối chứng |
|---|---|---|
| Random Search | Bộ lấy mẫu của dự án chọn trong registry, không dùng điểm cũ để đề xuất. | Có tốt hơn tìm ngẫu nhiên không? |
| Optuna TPE | Dùng sampler TPE có sẵn của Optuna, tích hợp vào runner cùng registry và phép đo. | So với thuật toán HPO dùng lịch sử điểm số. |
| Theo luật | Quy tắc lập trình sẵn quyết định các bước. | Có tốt hơn chiến lược cố định không cần LLM không? |
| LLM có feedback | Nhận lịch sử kết quả/chẩn đoán để quyết định bước tiếp. | Hệ thống đang nghiên cứu. |
| LLM không feedback | Cùng thiết lập nhưng **không nhìn metric khi đề xuất**. | Tách tác dụng thêm của feedback khỏi việc sử dụng LLM. |

Nhánh không feedback vẫn được **evaluator bên ngoài** chọn cấu hình tốt nhất từ các đề xuất; không chọn ngẫu nhiên cấu hình cuối. Đây là so chiến lược tìm cấu hình trong runner chung, không phải chạy toàn bộ Auto-sklearn/AutoGluon. LR là mốc khởi tạo chung, không phải phương pháp tối ưu thứ sáu.

### 4.2. Kết quả ban đầu sau khi áp trần v2

Chạy **3 dataset × 3 seed × 5 phương pháp = 45 kết quả**, bằng log đã kiểm chứng và phần bổ sung cần thiết dưới trần mới. Trần KC2/Blood: 0,089 USD; QSAR: 0,104 USD. Bảng dưới là **macro-F1 test trung bình ba seed** của đợt ban đầu; giữ cả kết quả kém và phiên gián đoạn.

| Phương pháp | KC2 | Blood Transfusion | QSAR |
|---|---:|---:|---:|
| Random Search | 0,644529 | 0,610456 | 0,846874 |
| Optuna TPE | **0,698302** | 0,619320 | 0,835801 |
| Theo luật | 0,663978 | 0,590957 | **0,859808** |
| **LLM có feedback** | 0,691827 | **0,557601** | 0,849917 |
| LLM không feedback | 0,678844 | **0,629642** | 0,839252 |

**Vấn đề:** feedback thấp hơn không feedback trung bình **0,016131**, thấp hơn TPE **0,018026**; đặc biệt đứng cuối trên Blood. Vì vậy chuyển trọng tâm sang chất lượng lựa chọn và kiểm chứng tác dụng feedback, không chỉ hoàn thiện việc giải thích. Đây là bảng test lịch sử đã được xem, không phải test độc lập mới. [Kết quả ban đầu](038-main-benchmark-under-budget-v2.md).

### 4.3. Vấn đề sau lần chạy đầu và hướng sửa

Log trên KC2/Blood/QSAR cho thấy năm điểm cần xử lý:

| Vấn đề | Bằng chứng cụ thể | Hướng sửa |
|---|---|---|
| **Bám vào ít model, bỏ lỡ hướng khác** | Blood seed 42 chỉ thử **4/8 họ model**; 13/21 kết quả là Random Forest. | Khám phá đủ các họ trước khi tinh chỉnh; đổi hướng khi nhiều lượt không cải thiện. |
| **Giữ lựa chọn chưa kiểm chứng** | Blood seed 42: cả 20 cấu hình sau LR đều dùng `balanced`, chưa kiểm tra lựa chọn này trên từng họ model. | So sánh `balanced` với `None` trên cùng cấu hình, ở model hỗ trợ. |
| **Tốn lượt chạy lại cùng một cấu hình** | Blood có 4 feature: đổi RF từ `sqrt` sang `log2` vẫn là xét **2 feature mỗi nút**; các tham số còn lại giống nhau. | Chặn cấu hình tương đương về thực thi, không chỉ so tên tham số. |
| **CV cao nhưng test thấp** | Blood seed 42: có feedback **CV 0,693 / test 0,574**; không feedback **CV 0,686 / test 0,670**. Cách chọn theo CV chưa cho thứ hạng ổn định. | Đánh giá trên nhiều lần chia CV trong development trước khi chọn cuối; giữ test ngoài quá trình chọn. |
| **Phiên gián đoạn làm khó đối chiếu** | Blood seed 2026: nhánh không feedback chỉ có LR khởi tạo vì API gián đoạn. | Báo cả số lượt hoàn tất; khôi phục phiên theo ngân sách và kiểm chứng lại đối chứng. |

**Nhận định:** cần sửa cả cách khám phá, tránh thử trùng và chọn cấu hình cuối. Các log chỉ ra điểm yếu cụ thể, nhưng chưa chứng minh mỗi yếu tố gây ra bao nhiêu phần điểm giảm; riêng chênh lệch CV/test chưa đủ kết luận overfitting.

[Minh chứng và phân tích chi tiết](039-agent-planning-diagnostic.md).

### 4.4. Đã sửa gì và kết quả ra sao?

Các thay đổi dưới đây ứng với **năm vấn đề ở mục 4.3**, được triển khai qua các phiên bản thử nghiệm:

| Vấn đề ở mục 4.3 | Đã thay đổi | Kết quả và phần còn hạn chế |
|---|---|---|
| **Bám vào ít model** | Yêu cầu khám phá đủ tám họ trước khi tinh chỉnh; thêm số lượt/model và số lượt không cải thiện vào context. | Bản v5 thử đủ **8 họ trong 8 lượt đầu ở 5/5 case**. Chưa ngăn hoàn toàn việc bám một họ ở các lượt sau. |
| **Giữ lựa chọn chưa kiểm chứng** | Cho LLM biết các class weight đã thử theo từng họ; yêu cầu kiểm tra lại giả định khi đổi model. | Đã bổ sung thông tin để ra quyết định; **chưa có thử nghiệm tách riêng** chứng minh thay đổi này làm F1 tăng. |
| **Chạy lại cấu hình tương đương** | Chuẩn hóa theo số feature thực tế, loại alias trước khi chạy; bản mới nhất cho chọn action hợp lệ bằng ID. | Xử lý được cặp `sqrt/log2` tương đương. Probe v9 có **24/24 quyết định hợp lệ ngay lần đầu**, nhưng chưa chứng minh hết lỗi trong mọi phiên. |
| **CV cao nhưng test thấp** | Thử mở danh sách ứng viên cuối từ 3 lên 6; sau đó dùng **3 lần CV × 3 fold** khi tìm kiếm, khóa cấu hình trước CV kiểm tra. | Trong pilot v6, đổi cách chọn cuối giúp feedback **0,635981 → 0,643250** trên cùng CV kiểm tra; không feedback cũng đạt 0,643250. Chưa chứng minh lợi ích riêng của feedback. |
| **Phiên gián đoạn làm khó đối chiếu** | Lưu trạng thái để chạy tiếp trong ngân sách còn lại; chạy đợt đối chứng được kiểm soát trên Haberman/PC1/Climate. | Đợt toàn phiên sau sửa: **62/63 phiên đủ 24 cấu hình**; một phiên dừng ở 22 do trần. Cả 63 phiên được kiểm chứng, vẫn giữ trường hợp dừng sớm trong kết quả. |

**Kết quả của gói sửa đầu tiên:** trên cùng ba seed Blood, F1 tăng **0,557601 → 0,607048**; hai seed tăng, một seed giảm. Tuy nhiên KC2 seed 42 giảm, QSAR seed 42 giữ nguyên. Gói sửa có ích ở một số case, **chưa cải thiện đồng đều và chưa vượt nhánh không feedback trên Blood**.

Đây là kết quả phát triển trên dữ liệu đã xem. Vì sửa nhiều thành phần cùng lúc, chưa thể quy mức tăng cho riêng một thay đổi. **Bảng toàn phiên sau sửa ở mục 4.5; thử nghiệm v9 mới nhất ở mục 4.6.**

Minh chứng: [gói sửa đầu tiên](040-agent-v5-exploration-experiment.md), [kiểm tra cách chọn cuối](045-agent-validation-and-selection-repair.md), [đợt toàn phiên sau sửa](047-expanded-feedback-quality-results.md).

### 4.5. Kết quả toàn phiên gần nhất sau sửa

**Haberman, PC1, Climate; 3 seed/dataset; 2 lần lặp mỗi nhánh LLM:** 36 phiên LLM + 27 phiên baseline = **63 phiên**, thêm 9 LR làm mốc đối chiếu. Giữ trần Haberman 0,089 USD, PC1/Climate 0,104 USD mỗi phiên LLM.

Mỗi cấu hình dùng 3 lần CV × 3 fold; chọn và khóa cấu hình cuối rồi kiểm tra bằng các lần chia CV khác. **Bảng sau sửa là development, không phải test độc lập** vì các dataset này đã được dùng để sửa hệ thống. Trung bình ba seed, với LLM trung bình cả hai lần lặp, không lấy lần tốt nhất.

**Cách đọc điểm:** mỗi hàng là kết quả của cấu hình cuối đã khóa; không phải trung bình tất cả cấu hình đã thử. Trung bình chung cho ba dataset trọng số ngang nhau. Hai nhánh LLM có cùng chính sách khám phá; so với Random/TPE là so cả chiến lược, không chỉ riêng văn bản reasoning.

| Phương pháp | Haberman | PC1 | Climate | Trung bình macro-F1 |
|---|---:|---:|---:|---:|
| **LLM có feedback** | 0,631471 | **0,684095** | 0,693477 | **0,669681** |
| LLM không feedback | 0,636315 | 0,683187 | 0,696612 | **0,672038** |
| Random Search | 0,642518 | 0,666443 | **0,701046** | 0,670002 |
| Optuna TPE | **0,646620** | 0,661457 | 0,689259 | 0,665779 |
| Theo luật | 0,638099 | 0,678700 | 0,690342 | 0,669047 |
| LR khởi tạo | 0,551841 | 0,585076 | 0,620591 | 0,585836 |

**Nhận xét:** feedback hơn LR ở cả 9 cặp dataset/seed, tăng trung bình **0,083845**. Trung bình nhỉnh hơn TPE/theo luật, nhưng thấp hơn Random **0,000321** và không feedback **0,002357**; các chênh lệch nhỏ chưa được chứng minh có ý nghĩa thống kê. Không kết luận thắng AutoML nói chung.

**Vận hành:** 1.510 lượt ML thành công; 62 phiên đủ 24 cấu hình, một phiên dừng ở 22 vì trần. Đã kiểm chứng 63/63 phiên và 72/72 kết quả CV cuối. Chi phí API toàn ma trận theo usage **2,2282 USD**, từng phiên giữ đúng trần. [Kết quả và minh chứng toàn phiên](047-expanded-feedback-quality-results.md).

**Cách hiểu trước/sau:** đã cải thiện rõ khả năng chạy hết phiên và kiểm chứng kết quả. Tuy nhiên, không lấy 0,669681 sau sửa trừ 0,642065 trước sửa để công bố mức tăng F1: một bên là CV development, một bên là test. Bảng KC2/Blood/QSAR còn dùng dataset khác. Bằng chứng hiện tại cho thấy vận hành tốt hơn; **hiệu quả riêng của feedback vẫn chưa đạt**.

### 4.6. Kết quả thử nghiệm cải tiến mới nhất — v9

Sau bảng toàn phiên, đã làm rõ kết quả mới nhất so với incumbent, kiểm tra cấu hình tương đương và chuyển v9 sang **chọn action có ID, mốc tham chiếu và thay đổi cụ thể**. Python kiểm chứng rồi dựng config; hai nhánh nhận cùng danh sách action, không lọc sẵn theo điểm tốt/xấu.

**Thử nghiệm v9:** 6 trạng thái lịch sử × 2 nhánh × 2 lần lặp = **24 quyết định**, mỗi quyết định thử một bước tiếp theo. Đây chưa phải 24 phiên hoặc benchmark cả quỹ đạo mới.

| Chỉ số | Có feedback | Không feedback |
|---|---:|---:|
| Hợp lệ ngay response đầu, chạy ML thành công | 12/12 | 12/12 |
| Quyết định cải thiện incumbent | 3/12 | 2/12 |
| Mức tăng incumbent trung bình | 0,000136 | **0,000474** |

**Ví dụ thật — PC1 sau 19 cấu hình:** incumbent HGB đạt **0,649963**. Agent chọn giảm `max_leaf_nodes: 31 → 15`; Python kiểm tra và chạy, đạt **0,650917**, tăng **0,000954**. Giữ nguyên bằng chứng về cấu hình tham chiếu, thay đổi và metric. Đây là một lần thành công; lần lặp khác không cải thiện. [Mở quyết định thực tế](../artifacts/feedback_v9_probe/tasks/openml_1068_seed_42/prefix_19/with_feedback/repeat_1/decision.json).

Mức tăng trong bảng tính bằng `max(0, CV_đề_xuất − incumbent)`, rồi lấy trung bình 12 quyết định mỗi nhánh. Điểm cấu hình mới kém hơn vẫn giữ incumbent. Hai nhánh dùng cùng sáu trạng thái; đây là dữ liệu development và lịch sử nguồn từ Agent có feedback, chưa thay thế đối chứng cả quỹ đạo.

**Kết luận v9:** vận hành đúng trong 24/24 quyết định, 18 kiểm thử đạt, usage **0,0659 USD**. Nhưng lợi ích feedback vẫn chưa đạt: số lần tăng nhiều hơn, mức tăng trung bình thấp hơn. Không lấy kết quả một bước thay cho bảng toàn phiên. [Kết quả và replay v9](052-structured-action-selection-results.md).

## 5. Kết luận hiện tại và hướng tiếp theo

**Vấn đề chính:** Agent đã chạy được và có cải thiện so với khởi tạo, nhưng chưa sử dụng feedback đủ hiệu quả. Trong v9, cả 12/12 quyết định feedback đều chọn tinh chỉnh incumbent, dù còn hướng khác có khả năng tốt hơn. Đây là dấu hiệu cần kiểm tra, chưa chứng minh là nguyên nhân duy nhất. Cấu hình hợp lệ cũng chưa đồng nghĩa lập luận đúng hoặc kết quả tốt.

1. **Kiểm tra lại độ đại diện của trần:** hai nhóm target B hiện chủ yếu dựa trên Breast-w và Madelon khác nhau, nên ảnh hưởng dataset lẫn với mức yêu cầu. Bổ sung target thấp/cao có witness trên cùng dataset/seed, tận dụng quỹ đạo để đo chi phí tới từng mức; lặp trên nhiều dataset rồi xác nhận riêng. Sáu con số hiện tại là trần pilot, chưa là policy tổng quát. Nếu đổi trần, đối chiếu lại benchmark chọn LLM.
2. **Cải thiện và tách nguyên nhân:** kiểm tra riêng khám phá/đổi hướng, class weight và cách chọn cấu hình cuối; đánh giá có/không feedback dưới cùng điều kiện. Theo dõi đồng thời độ phủ, lượt trùng, mức tăng CV và điểm kiểm tra sau khóa. Không ép chọn sẵn cấu hình đã biết thắng hoặc chỉ sửa prompt để làm đẹp bảng cũ.
3. **Đánh giá cuối trên dữ liệu mới:** hoàn thiện trên development rồi khóa LLM, prompt, memory, registry, trần và quy tắc chọn cuối; chạy đủ 5 phương pháp trên các dataset chưa dùng sửa. Giữ test khỏi context và quá trình chọn, chỉ mở sau khi khóa cấu hình. Dữ liệu đã xem test để sửa hệ thống có rủi ro overfit trong quá trình phát triển; chạy lại trên đó không phải xác nhận độc lập, cũng không tự động chứng minh nhãn test đã rò trực tiếp vào train.

Điều kiện sàng lọc hiện hành trước khi mở rộng: feedback có mức tăng incumbent trung bình **dương, cao hơn nhánh không feedback**, và số quyết định được chấp nhận không thấp hơn. V9 chưa đạt điều kiện này. Đây là ngưỡng quyết định thử tiếp của dự án, chưa phải kiểm định thống kê.

**Trạng thái báo cáo:** tạm dừng phát triển/thực nghiệm để trình bày; bản này chỉ tổng hợp số liệu đã kiểm chứng, không phát sinh API hoặc huấn luyện mới.
