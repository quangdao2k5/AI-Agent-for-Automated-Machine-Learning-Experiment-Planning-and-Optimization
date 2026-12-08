# 048 — Báo cáo tổng hợp: phân nhóm yêu cầu, chọn trần, chọn LLM và kết quả năm phương pháp

> **Bản trình bày công việc gần đây, cập nhật 21/11:** [053 — Phân nhóm, trần, chọn LLM và kết quả trước/sau cải tiến](053-progress-presentation.md). Bản 048 dưới đây giữ nội dung tổng hợp đến 19/11.

**Ngày cập nhật:** 19/11/2026  
**Liên quan roadmap:** hiệu chỉnh ngân sách, lựa chọn LLM, benchmark và phân tích chất lượng tuần 7–8  
**Trạng thái:** tổng hợp các thực nghiệm đã hoàn tất đến báo cáo 047; chưa triển khai hướng cải thiện tiếp theo.

## 1. Kết quả chính đến hiện tại

Đã có sáu trần API cho cả phiên tối ưu, benchmark ba LLM để chọn bộ lập kế hoạch, và các đợt so sánh năm phương pháp ML. Các con số có nguồn log và cấu hình lưu trong repo. **Kết quả tối ưu của Agent đã hơn LR khởi tạo, nhưng lợi ích bổ sung của feedback chưa được chứng minh; chưa đạt mục tiêu chất lượng của dự án.**

| Nội dung | Kết quả hiện hành | Phạm vi kết luận |
|---|---|---|
| Trần API | Sáu nhóm: 0,021 / 0,071 / 0,041 / 0,022 / 0,089 / 0,104 USD | Policy v2; bằng chứng pilot, không bảo đảm mọi yêu cầu thành công |
| Chọn LLM | GPT-5 mini low: **76,19/100**, GPT-4.1 mini: 73,61; GPT-5.4 nano low: 60,55 | Ba ứng viên × sáu case; chưa xếp hạng đầy đủ chất lượng reasoning |
| Benchmark hệ thống trên KC2/Blood/QSAR | Agent có feedback chưa hơn TPE hoặc nhánh không feedback tổng thể | Bảng test lịch sử, đối chiếu lại dưới trần v2 |
| Kiểm chứng tiếp theo trên Haberman/PC1/Climate | Bản trước sửa: feedback thấp hơn Random/TPE/không feedback | Test đã được mở trước khi sửa Agent |
| Đợt mới nhất sau sửa | Feedback **0,669681**, không feedback **0,672038**, Random **0,670002** | CV kiểm tra trên development; chưa phải test độc lập |

**Trình tự công việc:** tìm cấu hình tham chiếu công khai → chạy lại để chứng minh target khả thi → phân nhóm → hiệu chỉnh và xác nhận trần → benchmark chọn LLM → so năm phương pháp → chẩn đoán và kiểm chứng bản sửa.

Hai phép benchmark khác nhau: **chọn LLM** so các model API làm bộ lập kế hoạch; **so năm phương pháp** giữ LLM đã chọn và so cách tìm cấu hình ML.

## 2. Phạm vi hệ thống và cách tính kết quả

Bài toán hiện tại là phân loại nhị phân trên dữ liệu bảng. Bộ ngân sách và các benchmark được trình bày ở đây dùng đặc trưng numeric; profile B vẫn là numeric, không có nghĩa đã hỗ trợ text, ảnh hoặc mọi dữ liệu categorical.

Không gian thực thi gồm tám model: **Logistic Regression, Decision Tree, Random Forest, Extra Trees, HistGradientBoosting, SVC, KNN và GaussianNB**, cùng lựa chọn imputation, scaling, class weight ở model hỗ trợ và hyperparameter trong registry. LLM không tự sinh model hay mã huấn luyện ngoài không gian này. [Cấu hình hành động](../configs/experiment_space.json).

Chỉ số chính là **macro-F1**: tính F1 riêng cho hai lớp rồi lấy trung bình, để cả hai lớp có trọng số ngang nhau, phù hợp việc theo dõi kết quả trên các dataset mất cân bằng. Nó không phải accuracy và không chứng minh mọi loại lỗi đều có chi phí nghiệp vụ ngang nhau.

Một phiên tối đa **24 kết quả ML, tính cả LR khởi tạo**. LR do Python khởi tạo; các lượt sau do phương pháp tương ứng đề xuất. Một lượt ML được đánh giá bằng CV, không phải một lần fit duy nhất. Số API call có thể lớn hơn số cấu hình LLM đã thực thi vì đầu ra bị từ chối; LR ban đầu không cần LLM đề xuất. Đạt target thì có thể dừng sớm, hết tiền hoặc gặp điều kiện dừng cũng có thể không đủ 24 lượt.

Mỗi dataset được chia riêng; **không ghép các dataset với nhau**. Các phương pháp trong một case dùng cùng dữ liệu, split, fold, seed và registry. Cấu hình cuối được chọn bằng development/CV; test giữ riêng chỉ dùng khi quy trình đánh giá tương ứng cho phép.

## 3. Bộ bài toán và target có căn cứ

### 3.1. Các dataset dùng vào việc gì?

| Giai đoạn | Dataset | Vai trò |
|---|---|---|
| Hiệu chỉnh ngân sách ban đầu và chọn LLM | Diabetes, Breast-w, MAGIC, Phoneme, Madelon | Xây target, fit điểm chia và trần; sáu case screening chọn LLM |
| Xác nhận ngân sách ban đầu | Mozilla4, KC2, QSAR, Banknote, Blood Transfusion, APS Failure | Kiểm tra chính sách đã khóa trên phía dataset khác |
| Xác nhận mới hai trần Maximize v2 | EEG Eye State, Gina Agnostic, Ozone Level 8hr | Bốn case sau khi khóa ứng viên trần v2 |
| So hệ thống lần đầu | KC2, Blood Transfusion, QSAR | Ba dataset × ba seed × năm phương pháp |
| Kiểm chứng feedback và phát triển bản sửa | Haberman, PC1, Climate Model Simulation Crashes | Ba dataset × ba seed, hai lần lặp mỗi nhánh LLM |

Các dataset có vai trò chồng lấp được nêu rõ: KC2/Blood/QSAR đã tham gia xác nhận ngân sách, nên không coi chúng chưa từng được quan sát khi chạy benchmark hệ thống. Haberman/PC1/Climate ban đầu được dùng kiểm chứng trên dữ liệu mới, nhưng sau khi xem test và sửa Agent thì các dataset này trở thành development.

Dữ liệu nguồn đã lưu dạng **ARFF** và metadata JSON của OpenML, có checksum. ARFF là định dạng bảng có phần khai báo cột/kiểu dữ liệu và phần bản ghi; các dòng bắt đầu `%` là mô tả/chú thích, không phải toàn bộ file chỉ có văn bản. [Thư mục nguồn ngân sách](../artifacts/week7/grounded_suite_v1/sources).

### 3.2. Target không được đặt tùy ý

Quy trình xây bài toán đạt ngưỡng:

1. Tìm run/cấu hình công khai trên OpenML, kiểm tra model, preprocessing và tham số có thực thi được trong registry hay không.
2. Chạy lại cấu hình tham chiếu và LR trên đúng dữ liệu, split/fold, seed và macro-F1 của dự án.
3. Chỉ tạo yêu cầu cải thiện khi cấu hình tham chiếu đo lại thực sự hơn LR; target không vượt điểm đã có cấu hình chứng minh.
4. Lưu cấu hình chứng minh (*witness*), nguồn và kết quả ở evaluator. Agent được biết yêu cầu, không được nhận sẵn cấu hình lời giải.

Ví dụ **Breast-w seed 42**: LR **0,964171**, Extra Trees tham chiếu **0,972395 macro-F1**. Nguồn cấu hình là OpenML run 10592483; hai điểm này là **kết quả chạy lại trong dự án**, không sao chép accuracy của nguồn rồi đổi tên thành macro-F1. [Catalog nguồn và witness](../artifacts/week7/grounded_partition_v1/CATALOG.md).

Cấu hình tham chiếu cung cấp một **lời giải khả thi cho target**. Nó không phải điểm tối đa có thể đạt của dataset. Với Maximize, best của phiên 24 lượt cũng chỉ là best quan sát được trong phiên, không phải tối ưu toàn cục.

Bộ bài toán đã xây có **64 yêu cầu trên 11 dataset: 31 target có witness và 33 Maximize**; 90/90 lượt reference/baseline thành công khi xây bộ. Một dataset có thể sinh nhiều yêu cầu do khác seed hoặc cấu hình witness. Không phải mỗi dataset chỉ có một target và không tuyên bố đã chạy API đủ cả 64 yêu cầu. [Bộ request](../configs/grounded_requests_v2.json), [bằng chứng evaluator](../artifacts/week7/grounded_partition_v1/evidence.json).

## 4. Vì sao chia sáu nhóm?

### 4.1. Hai profile dữ liệu × ba loại mục tiêu

| Profile | Điều kiện trên development |
|---|---|
| A | Không thiếu giá trị, tối đa 30 feature, tỷ lệ lớp thiểu số ít nhất 20% |
| B | Có thiếu giá trị, hoặc trên 30 feature, hoặc tỷ lệ lớp thiểu số dưới 20% |

Ba trường hợp mục tiêu: **đạt target với khoảng cải thiện thấp hơn**, **đạt target với khoảng cải thiện cao hơn**, và **Maximize trong ngân sách**. Hai profile nhân ba trường hợp tạo thành sáu nhóm. Tất cả đều có thể dùng toàn bộ workflow ML, không chia thành nhóm “chỉ chọn model” hoặc “chỉ tuning”.

Với target đã có witness, tính:

`p = (target − baseline_LR) / (1 − baseline_LR)`

p biểu diễn phần khoảng cách từ LR tới điểm 1 mà yêu cầu muốn cải thiện. Ví dụ minh họa baseline 0,80, target 0,84 thì p = 0,20. **Không dùng công thức p để tự sinh target**, không coi p là xác suất thành công hoặc số USD.

### 4.2. Điểm chia thấp/cao tính từ dữ liệu

Chỉ dùng phía hiệu chỉnh: lấy trung vị các p trong từng dataset, sau đó trung vị các giá trị dataset trong cùng profile. Cách này cho mỗi dataset một giá trị ở bước cuối, tránh dataset có nhiều target/seed chi phối.

| Profile | Trung vị p từng dataset | Điểm chia |
|---|---|---:|
| A | MAGIC: 0,2890467818; Phoneme: 0,5302297980 | **0,4096382899** |
| B | Breast-w: 0,1672359214; Madelon: 0,3301497069 | **0,2486928141** |

“Trung vị p” là một con số tóm tắt nhiều giá trị p của cùng dataset; ở bước tiếp theo, vì mỗi profile có hai dataset có target, trung vị hai giá trị bằng trung bình của chúng. Diabetes không có target cải thiện hợp lệ trong bộ này nên không quyết định điểm chia, nhưng vẫn có yêu cầu Maximize.

| Nhóm | Mục tiêu | Profile | Điều kiện |
|---|---|---|---|
| 1 | Target thấp hơn | A | p ≤ 0,4096382899 |
| 2 | Target cao hơn | A | p > 0,4096382899 |
| 3 | Target thấp hơn | B | p ≤ 0,2486928141 |
| 4 | Target cao hơn | B | p > 0,2486928141 |
| 5 | Maximize | A | Không dùng p |
| 6 | Maximize | B | Không dùng p |

**Sáu nhóm và các mốc 30 feature/20% do dự án thiết kế**, chưa chứng minh đây là cách chia tốt nhất. Không mặc định B đắt hơn A hoặc target cao hơn luôn tốn hơn. Phân nhóm được khóa trước Agent chạy trên bộ này, nhưng sau phép đo reference để tạo task. [Quy tắc đầy đủ](../docs/GROUNDED_CASE_GROUPS.md), [snapshot phân nhóm](../configs/grounded_partition_v1.json).

## 5. Các bước xác định trần hiện hành

### 5.1. Đo mốc chất lượng của từng case

Bộ pilot ban đầu chọn **18 case hiệu chỉnh, ba case/nhóm**, từ năm dataset; xác nhận bằng **13 case trên sáu dataset phía khác**, gồm bảy target và sáu Maximize. Dùng GPT-5 mini low để hiệu chỉnh trước, chưa mặc định đó là LLM tốt nhất. Nhiều seed cùng dataset không được tính là nhiều dataset độc lập.

- **Target:** xác định thời điểm đầu best-CV đạt target. Chưa đạt thì ghi chưa đạt; chi phí đã dùng không được coi là chi phí chắc chắn đủ để đạt.
- **Maximize hoàn tất:** trong quỹ đạo 24 kết quả, tìm thời điểm đầu đạt `LR + 0,95 × (best_cả_phiên − LR)`.
- **Phiên gián đoạn:** giữ log và chi phí, không giả định là quỹ đạo 24 lượt hoàn chỉnh. Phiên không tăng so với LR được báo là không có gain, không ép phải tăng bằng cách chạy lại.

Mốc 95% là **giữ 95% phần cải thiện quan sát được trong phiên**; không phải 95% xác suất thành công, 95% điểm F1 hay 95% tối ưu toàn cục. Con số này là mức chấp nhận do dự án chọn.

### 5.2. Đã bỏ cách cộng cố định một request

V1 từng lấy max chi phí căn cứ trong nhóm rồi cộng **0,022548 USD** và làm tròn cent. Khoản cộng này xuất phát từ envelope input quá rộng, lớn so với nhiều phiên ngắn. **Cách đó đã được thay thế ở v2**, không dùng làm công thức hiện hành.

V2 đếm token local trên **messages và schema thực tế** bằng tokenizer phù hợp snapshot. Profile GPT-5 mini được fit từ 203 response; sai lệch dương lớn nhất của usage input so với ước lượng bằng 0 nên allowance input bằng 0. Kiểm tra hồi cứu thêm 153 response không gặp input vượt ước lượng. Đây vẫn là ước lượng local, không phải bảo đảm bộ đếm của nhà cung cấp.

Với request i:

`reservation_i = (input_estimate_i × input_price + output_limit × output_price) / 1.000.000`

`cap_required(k) = max(cost_before_i + reservation_i), với i = 1…k`

k là call đầu đạt mốc chất lượng. cost_before_i là chi phí tích lũy trước call đó, tính theo quy tắc ngân sách. Trần nhóm lấy mức đủ cho các mốc hiệu chỉnh được dùng, làm tròn lên **0,001 USD**. Công thức xét khả năng gửi từng request dẫn tới mốc; **không cộng thêm một lượt gọi ngoài quỹ đạo**.

Output limit vẫn 4.000 token trong hiệu chỉnh, bao gồm token reasoning nếu API tính chúng trong completion. Giá được khóa theo snapshot lúc thực nghiệm. Khi API trả usage, cập nhật tiền thực đã biết; nếu thiếu usage giữ khoản đã dành cho request và chặn tự gọi tiếp. [Bản sửa guard và phép replay](034-request-specific-budget-guard.md).

### 5.3. Bảng trần v2 và số liệu tạo ra chúng

Với Target, giữ bộ hiệu chỉnh gốc. Với Maximize, ứng viên ban đầu chưa đáp ứng kiểm tra nên đã mở rộng dữ liệu hiệu chỉnh: **7 quỹ đạo A và 4 quỹ đạo B** có mốc chất lượng. Một phần là dữ liệu từng dùng xác nhận; từ lúc chuyển sang hiệu chỉnh không còn được gọi là bằng chứng xác nhận độc lập. Sau đó khóa trần và chạy một bộ xác nhận mới riêng.

| Nhóm | Mức cần để gửi tới mốc chất lượng ở case quyết định | Case quyết định | Trần sau làm tròn USD/phiên |
|---|---:|---|---:|
| Target thấp hơn — A | 0,02007225 | MAGIC seed 137 target 2 | **0,021** |
| Target cao hơn — A | 0,07014600 | Phoneme seed 137 target 2 | **0,071** |
| Target thấp hơn — B | 0,04063425 | Breast-w seed 42 target 1 | **0,041** |
| Target cao hơn — B | 0,02126825 | Madelon seed 2026 target 1 | **0,022** |
| Maximize — A | 0,08822975 | Banknote seed 2026 | **0,089** |
| Maximize — B | 0,10392350 | QSAR seed 42 | **0,104** |

Cột thứ hai là **ngân sách cần để guard cho phép đi tới mốc**, không phải tiền usage của call cuối hoặc tiền đã thanh toán. Maximize B có tính **0,019998 USD giữ cho hai request QSAR cũ chưa rõ usage**. Đó là sự cố đã xảy ra, được hạch toán riêng, không phải khoản cộng giả định cho mọi case.

Trần chọn theo mức lớn nhất của tập hiệu chỉnh quan sát được là một quyết định pilot. Chưa chứng minh đó là mức tối ưu chi phí cho phần lớn người dùng, hoặc percentile có bảo đảm thống kê. Nhóm Target cao B rẻ hơn Target thấp B phản ánh bộ case/quỹ đạo cụ thể, không chứng minh quan hệ tổng quát về độ khó.

Bằng chứng: [quỹ đạo và mốc từng case](../artifacts/week7/budget_recovery_v2/replay/replay.json), [kế hoạch khóa v2](../artifacts/week7/budget_policy_v2_confirmation/plan.json), [policy máy đọc được](../configs/grounded_cost_policy_v2.json).

### 5.4. Xác nhận chất lượng dưới trần

**Bốn nhóm Target:** replay dưới trần mới giữ được **cả sáu target từng đạt** trên bảy case xác nhận cũ; một case APS vốn chưa đạt vẫn chưa đạt. Đây là hồi cứu, chưa phải đợt Target mới trên dữ liệu chưa dùng.

**Hai nhóm Maximize:** khóa 0,089/0,104 USD trước khi chạy bốn case mới:

| Case | Nhóm | LR | Best đủ 24 lượt | Best trong prefix được trần cho phép | Gain giữ được |
|---|---|---:|---:|---:|---:|
| EEG Eye State seed 731 | A | 0,576441 | 0,947219 | 0,934277 | **96,51%** |
| EEG Eye State seed 991 | A | 0,581466 | 0,938750 | 0,938750 | **100%** |
| Gina Agnostic seed 731 | B | 0,826444 | 0,953491 | 0,953491 | **100%** |
| Ozone Level 8hr seed 991 | B | 0,671829 | 0,721339 | 0,721339 | **100%** |

Tiêu chí khóa trước là ít nhất 80% case đánh giá được trong mỗi nhóm giữ ≥95% gain; với hai case/nhóm cần 2/2. Kết quả đạt **2/2 mỗi nhóm**, không đổi trần sau khi xem kết quả.

Để có quỹ đạo đối chứng 24 lượt, đợt thu thập cho phép tới 0,20 USD/case, rồi replay guard của trần ứng viên để xác định prefix được phép. **Không gọi đây là bốn phiên live mới ngay từ đầu với cap 0,089/0,104 USD.** Hai seed EEG có tương quan; CV ngẫu nhiên trên EEG/Ozone không đánh giá dự báo tương lai theo thời gian.

**Kết luận ngân sách:** đã có trần vận hành và kiểm chứng trong phạm vi pilot, không bảo đảm luôn đạt target hoặc đủ 24 lượt. Trần gắn với model, giá, prompt/payload và registry đã đo. Sau các sửa đổi Agent, việc tuân thủ trần được kiểm tra lại, nhưng chưa có xác nhận chất lượng lại cho đủ sáu nhóm của mọi phiên bản Agent mới. [Báo cáo xác nhận 036](036-expanded-budget-confirmation.md).

## 6. Benchmark chọn LLM trong các trần đã khóa

### 6.1. Bộ kiểm và tiêu chí

Ba ứng viên là **GPT-5 mini low**, **GPT-4.1 mini**, **GPT-5.4 nano low**. Snapshot lần lượt `2025-08-07`, `2025-04-14`, `2026-03-17`. Chúng dùng cùng sáu case seed 42, LR, fold, metric, prompt/validator, registry và giới hạn tối đa 24 kết quả ML.

| Case | Yêu cầu | Nhóm | Cap USD |
|---|---|---|---:|
| MAGIC | Target 2 | Target thấp A | 0,021 |
| Phoneme | Target 2 | Target cao A | 0,071 |
| Breast-w | Target 1 | Target thấp B | 0,041 |
| Madelon | Target 1 | Target cao B | 0,022 |
| Diabetes | Maximize | A | 0,089 |
| Breast-w | Maximize | B | 0,104 |

Trọng số hiện hành đã được thống nhất trước khi chấm lại dưới v2. **Ngân sách là điều kiện; không cộng điểm vì rẻ.** Các công thức/trọng số được chọn trong dự án, không phải thang điểm chuẩn từ bài báo.

| Tiêu chí | Điểm tối đa | Công thức và ý nghĩa |
|---|---:|---|
| T — Đạt target | **50** | `50 × số target đạt / 4` |
| G — Cải thiện Maximize | **30** | `30 × trung bình [(best − LR)/(1 − LR)]` trên hai case Maximize, chặn tỷ lệ trong [0,1] |
| V — Đề xuất thực thi được | **20** | `20 × số proposal đã thực thi / số response API` |

**V là tính thực thi**, không phải reasoning đúng: output qua kiểm tra và được đưa đi train. Cấu hình không tăng điểm vẫn nhận V; hiệu quả được phản ánh ở T/G. Response bị từ chối vẫn ở mẫu số. G không tự cho người đứng đầu đủ 30 điểm và không dùng witness làm mẫu số của thang điểm này.

Lịch sử có các quy tắc chấm khác trong báo cáo 032; chúng được giữ để truy vết. Bảng dưới là **T/G/V = 50/30/20 dưới policy v2**, không trộn với điểm v1 hoặc thang từng có điểm chi phí.

### 6.2. Kết quả chọn model

| Hạng | Model | Target đạt | T /50 | G /30 | V /20 | Tổng /100 | Trong trần |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | **GPT-5 mini low** | 4/4 | 50,00 | 6,51 | 19,69 | **76,19** | 6/6 |
| 2 | GPT-4.1 mini | 4/4 | 50,00 | 5,50 | 18,11 | **73,61** | 6/6 |
| 3 | GPT-5.4 nano low | 3/4 | 37,50 | 4,12 | 18,93 | **60,55** | 6/6 |

Tổng tính từ số chưa làm tròn; V tương ứng **63/64**, **48/53**, **71/75**. GPT-5 mini đứng đầu bộ screening, hơn 4.1 mini khoảng **2,58 điểm**. Chọn vì đạt target, cải thiện Maximize và đề xuất thực thi được theo trọng số, không phải chỉ vì rẻ.

18 cặp model–case được hoàn thiện bằng: giữ 14 cặp; cắt prefix hai cặp vượt guard mới; dùng thêm log sẵn có một cặp; chạy thêm bốn response cho một cặp GPT-4.1 mini/Breast-w. Không gọi lại toàn bộ 18 phiên. Hai phiên cũ vượt cap mới không được lấy kết quả sau điểm phải dừng để chấm.

**Giới hạn:** một seed, sáu case trên năm dataset; trần được hiệu chỉnh bằng GPT-5 mini nên không hoàn toàn trung lập với mọi model. Chưa chấm đủ reasoning bằng cùng rubric cho cả ba ứng viên. Vì vậy kết luận là **chọn được ứng viên tốt nhất theo bộ kiểm và thang điểm này**, chưa phải LLM tốt nhất nói chung hoặc giải thích đúng nhất.

[Bản benchmark chọn LLM](../docs/LLM_SELECTION_BENCHMARK.md), [điểm nguồn](../artifacts/week7/model_selection_v2/analysis.json), [18 kết quả từng case](../artifacts/week7/model_selection_v2/RESULTS.md), [cấu hình LLM được chọn](../configs/selected_llm_v2.json).

## 7. Năm phương pháp được chạy như thế nào?

| Phương pháp | Ai chọn cấu hình tiếp theo? | Có dùng kết quả trước để đề xuất? |
|---|---|---|
| Random Search | Bộ lấy mẫu ngẫu nhiên trong không gian hợp lệ | Không |
| Optuna TPE | Thuật toán TPE của Optuna, tích hợp qua proposer | Có, từ các trial trước |
| Theo luật | Các quy tắc lập trình sẵn trong dự án | Có, theo điều kiện của luật |
| LLM có feedback | LLM nhận lịch sử kết quả/chẩn đoán, đề xuất và giải thích | Có |
| LLM không feedback | Cùng LLM, nhận metadata và cấu hình đã thử, không nhận outcome/metric | Không khi đề xuất |

Random/TPE là đối chứng tìm kiếm cấu hình; ta tích hợp thư viện, không tự nhận phát minh thuật toán TPE. Chúng được chạy trong **registry và số lượt của dự án**, không tương đương chạy toàn bộ Auto-sklearn hay mọi công cụ AutoML nổi tiếng.

Tất cả cùng bắt đầu LR do protocol quy định để có mốc so sánh chung. Ở cả nhánh không feedback, **Python vẫn đo CV và chọn best để trả kết quả cuối**; LLM chỉ không thấy điểm khi lên thí nghiệm tiếp theo. Vì vậy nhánh không feedback vẫn có thể đạt chất lượng tốt.

Các ma trận hệ thống đã chạy dưới đây là **Maximize**. Chúng không xác nhận lại đầy đủ cả bốn nhóm Target. LLM có giải thích trước khi thực thi; validator kiểm tra schema, tham số, cấu hình trùng và liên kết bằng chứng. Việc dẫn đúng ID hoặc qua schema chưa chứng minh lời giải thích đúng về ML.

## 8. Kết quả chạy năm phương pháp

### 8.1. Benchmark hệ thống dưới trần v2: KC2, Blood Transfusion, QSAR

Ma trận **3 dataset × 3 seed × 5 phương pháp = 45 phiên**. Tối đa 24 cấu hình gồm LR; trần 0,089 USD với KC2/Blood và 0,104 USD với QSAR. Cấu hình được chọn bằng CV, sau đó refit/test. Đối chiếu v2 dùng lại 42 kết quả test có cùng cấu hình, refit/test ba cấu hình thay đổi; test đã từng được mở ở v1.

Macro-F1 **test**, trung bình ba seed:

| Phương pháp | KC2 | Blood Transfusion | QSAR |
|---|---:|---:|---:|
| Random Search | 0,644529 | 0,610456 | 0,846874 |
| Optuna TPE | **0,698302** | 0,619320 | 0,835801 |
| Theo luật | 0,663978 | 0,590957 | **0,859808** |
| LLM có feedback | 0,691827 | 0,557601 | 0,849917 |
| LLM không feedback | 0,678844 | **0,629642** | 0,839252 |

Feedback thấp hơn TPE trung bình **0,018026**, thấp hơn không feedback **0,016131**. Blood là điểm yếu rõ rệt; không quy kết dataset có lỗi chỉ vì Agent kém. Lỗi hạ tầng và những phiên dừng sớm được giữ trong mẫu.

[Bảng từng seed và cấu hình](../artifacts/main_benchmark_v2/RESULTS.md), [kiểm chứng v2](../artifacts/main_benchmark_v2/verification.json), [báo cáo 038](038-main-benchmark-under-budget-v2.md).

### 8.2. Kiểm chứng có/không feedback trên Haberman, PC1, Climate — trước sửa

Để kiểm soát ablation rõ hơn, chạy **36 phiên LLM**: ba dataset × ba seed × hai lần lặp × hai nhánh; cộng **27 baseline CPU**. Tổng 63 phiên, khóa lựa chọn rồi mở test cùng 9 LR: **72 kết quả test**.

| Phương pháp | Haberman | PC1 | Climate | Trung bình test |
|---|---:|---:|---:|---:|
| Random Search | 0,650154 | 0,619187 | 0,695916 | 0,655086 |
| TPE | 0,652984 | 0,641073 | 0,704447 | **0,666168** |
| Theo luật | 0,636580 | 0,632355 | 0,649082 | 0,639339 |
| LLM có feedback | 0,629694 | 0,627579 | 0,668921 | **0,642065** |
| LLM không feedback | 0,654048 | 0,630477 | 0,673845 | 0,652790 |
| LR khởi tạo | 0,543601 | 0,515685 | 0,644888 | 0,568058 |

Feedback thấp hơn không feedback ở cả ba dataset. **13/18 phiên feedback dừng sau đầu ra lỗi liên tiếp**, gồm sai ID reflection, cấu hình tương đương, thiếu evidence. Đây là lỗi điều phối/đề xuất, không phải lỗi train ML; 1.361 lượt ML tìm kiếm đều thành công.

[Báo cáo và nguyên nhân 044](044-independent-feedback-benchmark-results.md), [kết quả test nguồn](../artifacts/matched_feedback_v1/test_comparison.json). Sau đợt này, dữ liệu đã dùng để sửa Agent, nên các phép đo tiếp theo trên cùng dữ liệu được gọi là development.

### 8.3. Những thay đổi đã kiểm tra sau kết quả kém

| Bước sửa/kiểm tra | Kết quả đã đo | Kết luận |
|---|---|---|
| V6: chọn trong menu cấu hình hợp lệ | Sáu phiên đủ 24 lượt, không có đầu ra bị từ chối | Sửa được vận hành, chưa chứng minh lợi ích feedback |
| Kiểm tra shortlist rộng hơn | Có trường hợp khôi phục ứng viên tốt bị loại sớm, nhưng không tăng đồng đều | Không chọn bản tốt theo riêng outcome đẹp |
| V7: CV lặp chín fold cho mọi phương pháp; summary theo họ model; sửa đề xuất lỗi | Pilot sau nối tiếp: feedback 0,647958, không feedback 0,646486 | Chênh nhỏ, cần mở rộng; chưa coi là đạt |
| Mở rộng V7 và nối tiếp lỗi hạ tầng | Hoàn tất 63 phiên | Bảng đầy đủ ở phần tiếp theo không xác nhận ưu thế pilot |

Các bước đều giữ artifact riêng, không ghi đè số liệu lịch sử. [Báo cáo 045](045-agent-validation-and-selection-repair.md), [046](046-repeated-cv-feedback-repair.md).

### 8.4. Kết quả mới nhất sau sửa — development audit

Ma trận vẫn **ba dataset × ba seed**, hai lần lặp mỗi nhánh LLM và một phiên mỗi baseline/seed. Nhập lại toàn bộ 15 phiên pilot; chạy phần thiếu, không chọn lại pilot tốt nhất. Từng cấu hình được đo bằng **ba bộ CV ba fold = chín fold**, cùng phép đo cho cả năm phương pháp.

Chọn cấu hình có trung bình chín fold cao nhất, hòa giữ cấu hình xuất hiện trước. Sau khi khóa tất cả lựa chọn, đo CV kiểm tra bằng seed 1103/2207. **Đây không phải test độc lập hoặc dữ liệu mới**: cùng development, các fold/lần chia có thể chồng lấp.

Macro-F1 CV kiểm tra:

| Phương pháp | Haberman | PC1 | Climate | Trung bình |
|---|---:|---:|---:|---:|
| Random Search | 0,642518 | 0,666443 | **0,701046** | 0,670002 |
| TPE | **0,646620** | 0,661457 | 0,689259 | 0,665779 |
| Theo luật | 0,638099 | 0,678700 | 0,690342 | 0,669047 |
| **LLM có feedback** | 0,631471 | **0,684095** | 0,693477 | **0,669681** |
| LLM không feedback | 0,636315 | 0,683187 | 0,696612 | **0,672038** |
| LR khởi tạo | 0,551841 | 0,585076 | 0,620591 | 0,585836 |

Mỗi dataset trung bình ba seed; mỗi seed LLM trung bình hai lần lặp, không lấy best repeat. Trung bình toàn bộ cho ba dataset trọng số ngang nhau, không để dataset nhiều dòng lấn át.

So feedback với từng đối chứng sau khi trung bình hai lần lặp trong mỗi dataset/seed:

| Đối chứng | Chênh feedback − đối chứng | Thắng / hòa / thua trên 9 cặp |
|---|---:|---:|
| Không feedback | **−0,002357** | 3 / 2 / 4 |
| Random Search | **−0,000321** | 3 / 1 / 5 |
| TPE | +0,003902 | 4 / 0 / 5 |
| Theo luật | +0,000634 | 4 / 2 / 3 |
| LR khởi tạo | **+0,083845** | 9 / 0 / 0 |

Ở cấp case/lần lặp, feedback thắng/hòa/thua không feedback **5/5/8 trên 18 cặp**. Những cặp này không phải 18 dataset độc lập. Chưa có bằng chứng thống kê để khẳng định các khoảng cách nhỏ là khác biệt ổn định.

**Không feedback có trung bình cao nhất trong đợt này**, nhưng không dẫn đầu cả ba dataset; nó hơn Random khoảng 0,002036 và TPE 0,006259. Kết quả dưới số lượt/registry cụ thể không chứng minh LLM không feedback tốt hơn HPO/AutoML nói chung.

Đã có **1.510 lượt ML tìm kiếm thành công**: 62 phiên đủ 24 cấu hình, một phiên feedback Haberman dừng tại 22 vì ngân sách. **63/63 phiên qua kiểm tra replay; 72/72 điểm audit hợp lệ; 16 unit test đạt**. Passed ở đây là tính nhất quán và đúng giới hạn, không phải đạt mục tiêu chất lượng.

[Bảng từng dataset/seed/phiên](../artifacts/quality_study_v1/RESULTS.md), [kết quả và audit](../artifacts/quality_study_v1/comparison.json), [báo cáo chi tiết 047](047-expanded-feedback-quality-results.md).

## 9. Feedback hiện đang vướng ở đâu?

### 9.1. Đề xuất trùng vẫn làm tốn call

| Nhánh | Response | Đã thực thi ML | Bị từ chối | Usage của đầu ra bị từ chối |
|---|---:|---:|---:|---:|
| Có feedback | 465 | 412 | **53** | **0,15716640 USD** |
| Không feedback | 416 | 414 | 2 | 0,01067675 USD |

Feedback có **51 cấu hình tương đương đã thử**, hai đầu ra chưa hoàn chỉnh/bị từ chối. Validator ngăn chạy lại ML, nhưng chưa ngăn LLM lặp đề xuất. Sửa điểm này có thể giảm chi phí/lượt sửa; chưa suy ra F1 chắc chắn tăng, vì 17/18 phiên feedback đã đủ 24 cấu hình.

### 9.2. Tăng điểm tìm kiếm chưa chuyển thành điểm kiểm tra tốt hơn

Sau tám cấu hình đầu, feedback tăng best-CV thêm ở 15/18 phiên, trung bình **0,007496**; không feedback là 11/18 và **0,005966**. Nhưng điểm tìm kiếm của cấu hình cuối cao hơn điểm audit trung bình **0,007049** ở feedback, so với **0,003088** ở không feedback.

Số liệu phù hợp giả thuyết Agent đang tập trung tối ưu tín hiệu CV đã thấy nhưng chọn cấu hình chưa ổn định khi đổi lần chia. Chưa chứng minh nguyên nhân duy nhất hoặc chỉ thêm fold là đủ giải quyết. Không trừ điểm CV hiện tại với điểm test cũ để tính mức cải thiện trước/sau.

### 9.3. Giải thích còn sai dù cấu hình hợp lệ

Sáu mẫu đọc ở vị trí cố định lượt 10/20, seed 42/lần lặp 1 trên ba dataset, có lưu cả quyết định tiếp theo:

- Haberman lượt 10: dùng khả năng underfitting để giải thích tăng capacity khi train–CV gap của incumbent khoảng 0,204; dữ kiện này chưa chứng minh underfitting. Trial đạt 0,534685, thấp hơn incumbent 0,640968. Lượt 11 có nhắc thất bại và đổi cấu hình nhưng vẫn chưa vượt incumbent.
- PC1 lượt 20: gọi lượt 17 là kết quả mới nhất trong khi vừa chạy lượt 19; lượt 17 thực tế là incumbent. ID hợp lệ chưa kiểm tra được nghĩa của lời nói.

Đây là minh họa có bằng chứng, chưa phải điểm rubric đại diện toàn bộ. Một giả thuyết thử rồi thất bại không mặc định là reasoning sai; cần phân biệt đề xuất khám phá hợp lý với diễn giải sai dữ kiện. [Ví dụ nguyên văn và kết quả](../artifacts/quality_study_v1/fixed_decision_examples.json).

## 10. Phần nào tham khảo, phần nào dự án tự thiết kế?

| Nội dung | Căn cứ tham khảo | Phần thực sự của dự án |
|---|---|---|
| Đo phí tới target và chất lượng trong budget | COCO phân biệt fixed-target/fixed-budget | Áp sang USD API, chọn mốc giữ 95% gain và bộ task |
| Chọn chính sách theo đặc điểm dataset | Auto-sklearn 2.0 nghiên cứu meta-learning/chính sách vận hành và phân bổ budget | Router theo luật A/B, mốc 30 feature/20%, sáu nhóm; không nhận đã triển khai thuật toán như họ |
| Cấu hình công khai tái lập được | OpenML lưu run/task/flow/cấu hình và kết quả | Lọc pipeline nằm trong registry, đo lại macro-F1 local, xây witness và target |
| Kiểm tra sai lệch do chọn model theo CV | Cawley & Talbot phân tích quá khớp tiêu chí model selection | Đo CV lặp, khóa cấu hình, audit bằng lần chia khác; chưa biến dữ liệu cũ thành test mới |
| Sáu mức USD, các điểm chia p | Log và phép tính trong repo | Là kết quả đo/thiết kế nội bộ, không lấy USD từ bài báo |
| Điểm chọn LLM T/G/V | Yêu cầu đánh giá của dự án/người dùng | Trọng số 50/30/20 và công thức; không là chuẩn phổ quát |

Nguồn đã đối chiếu lại khi tổng hợp:

- [COCO — Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/): hai cách đọc chất lượng và ngân sách; không cung cấp sáu nhóm hoặc mức USD của dự án.
- [Feurer và cộng sự — Auto-sklearn 2.0, JMLR 2022](https://jmlr.org/papers/v23/21-0992.html): thiết kế AutoML dùng meta-learning và phân bổ tài nguyên; không chứng minh các mốc phân nhóm của ta.
- [OpenML — Runs](https://openml.github.io/docs/concepts/runs/): cơ chế lưu thí nghiệm có provenance. Một run cộng đồng không mặc nhiên là bài báo phản biện; điểm công bố không thay cho điểm macro-F1 đo lại.
- [Cawley & Talbot — On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation, JMLR 2010](https://www.jmlr.org/beta/papers/v11/cawley10a.html): tối ưu một tiêu chí CV có phương sai có thể làm quá khớp tiêu chí chọn cấu hình.

**Chưa chạy Auto-sklearn/AutoGluon trong benchmark này**. Không lấy việc tham khảo bài của họ làm bằng chứng hệ thống của ta đã thắng hoặc so thực nghiệm với họ.

## 11. Chi phí: đọc đúng từng phạm vi

Các số là quy đổi từ bảng giá đã khóa và ledger, chưa đối soát hóa đơn. “Theo usage” dùng token đã báo, có giá cache; “tính vào ngân sách” dùng giá không giảm cache và giữ tiền request chưa rõ usage. Không gọi tiền giữ lại là chi phí đã được xác nhận thu.

| Phạm vi | Theo usage USD | Tính vào ngân sách USD | Cách đọc |
|---|---:|---:|---|
| Xác nhận mới hai trần Maximize v2 | 0,40107550 | 0,41293475 | Một giai đoạn của đợt nghiên cứu ngân sách cũ |
| Bổ sung để hoàn thiện chọn LLM v2 | 0,01454680 | 0,01665880 | Chỉ bốn response mới; replay không tạo tiền mới |
| Bổ sung benchmark hệ thống v2 | 0,03795650 | 0,04816200 | Không phải chi phí chạy lại 45 phiên từ đầu |
| Kiểm chứng feedback trước sửa, báo cáo 044 | 1,87795280 | 1,92198800 | Ma trận riêng, không thuộc số cộng dồn của đợt ngân sách cũ |
| Ma trận development sau sửa, báo cáo 047, gồm pilot tận dụng | **2,22820270** | **2,34105050** | 36 phiên LLM, đã bao gồm usage pilot nhập lại |
| Trong dòng trên: phần chạy thêm ngoài pilot | 1,85585725 | — | Là tập con, không cộng thêm lần nữa |
| Trong dòng trên: phát sinh sau nạp credit ngày 19/11 | 0,86168940 | — | Là tập con, không cộng thêm lần nữa |

Tổng lũy kế **đợt nghiên cứu ngân sách cũ** sau chốt trần v2/chọn LLM/hệ thống lần lượt **4,22478405 → 4,24144285 → 4,28960485 USD tính vào ngân sách**. Đây là ba mốc lũy kế, không cộng chúng với nhau. Chúng không phải tổng toàn bộ project đến hiện tại.

Ma trận mới có **0,044707 USD** giữ cho năm request lỗi chưa có usage. Mọi phiên vẫn giữ cap cũ 0,089/0,104 USD, không chuyển tiền thừa giữa phiên. Một phiên có thể dừng khi còn tiền nhưng thiếu mức cần để gửi request kế tiếp. Toàn bộ các bảng chi phí không quy tiền CPU.

Báo cáo này tổng hợp/kiểm tra số liệu có sẵn, **không gọi API hay chạy lại ML**, không triển khai hướng sửa tiếp theo.

## 12. Kiểm tra, kết luận và phần để làm tiếp

Khi tổng hợp đã đối chiếu bảng trần với policy v2 và replay, bảng điểm LLM với analysis 18 cặp, test hệ thống với báo cáo/verification v2, kết quả mới nhất với comparison và release verification 047. Các liên kết local được kiểm tra tồn tại. Kiểm tra lần này xác nhận nội dung báo cáo khớp artifact, không thay cho việc thực nghiệm được xác nhận độc lập.

**Đã hoàn thành và có bằng chứng:** tạo task có witness, phân sáu nhóm, xác định và xác nhận pilot trần v2, chọn GPT-5 mini theo thang điểm đã thống nhất, chạy và lưu đầy đủ các đợt so năm phương pháp, tìm được lỗi đầu ra và lỗi diễn giải cụ thể.

**Chưa đạt/chưa đủ căn cứ:** Agent có feedback chưa hơn Random tổng thể và chưa chứng minh lợi ích so với nhánh không feedback; chưa chấm reasoning đồng đều giữa các LLM; chưa xác nhận chất lượng bản sửa trên dữ liệu độc lập mới; mẫu ngân sách còn nhỏ và bốn nhóm Target v2 chỉ có kiểm tra hồi cứu.

Hướng tiếp theo để người dùng xem xét sau báo cáo: sửa phản hồi lỗi cấu hình trùng; làm rõ “mới nhất”/“incumbent” trong context; kiểm tra độ ổn định chọn cấu hình bằng dữ liệu sẵn có trước khi mở một ma trận API lớn khác. **Các hướng này chưa được triển khai hoặc tính là kết quả đạt trong báo cáo.**

### Các file mở nhanh

| Muốn xem | Bằng chứng |
|---|---|
| Sáu trần hiện hành | [Policy v2](../configs/grounded_cost_policy_v2.json) |
| Từng case và công thức ra trần | [Replay chi phí–chất lượng](../artifacts/week7/budget_recovery_v2/replay/replay.json) |
| Bốn case xác nhận Maximize | [Confirmation](../artifacts/week7/budget_policy_v2_confirmation/confirmation.json) |
| Chọn LLM theo điểm | [Benchmark LLM](../docs/LLM_SELECTION_BENCHMARK.md), [analysis](../artifacts/week7/model_selection_v2/analysis.json) |
| Kết quả hệ thống KC2/Blood/QSAR | [Bảng từng seed](../artifacts/main_benchmark_v2/RESULTS.md) |
| Test trước sửa trên ba dataset mới | [Báo cáo 044](044-independent-feedback-benchmark-results.md) |
| Kết quả mới nhất sau sửa | [Bảng đầy đủ](../artifacts/quality_study_v1/RESULTS.md), [báo cáo 047](047-expanded-feedback-quality-results.md) |
| Kiểm tra cuối ma trận mới | [Release verification](../artifacts/quality_study_v1/release_verification.json) |
