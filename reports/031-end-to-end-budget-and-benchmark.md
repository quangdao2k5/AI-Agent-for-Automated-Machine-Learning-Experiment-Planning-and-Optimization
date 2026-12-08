# 031 — Phân nhóm yêu cầu, xác định trần chi phí và kết quả chạy hệ thống

> **Cập nhật 16/11:** đã chốt sáu trần v2 trong phạm vi pilot; Maximize A/B là 0,089/0,104 USD và đạt 4/4 case xác nhận mới. Xem [báo cáo 036](036-expanded-budget-confirmation.md). Các bảng ngân sách v1 bên dưới giữ làm lịch sử; riêng phần 5 là kết quả hệ thống cập nhật v2.
> **Chọn LLM dưới v2:** đã hoàn tất đối chiếu và bổ sung, xem [benchmark hiện hành](../docs/LLM_SELECTION_BENCHMARK.md) và [báo cáo 037](037-llm-selection-under-budget-v2.md). Phần 5 đã cập nhật hệ thống theo v2; chi tiết [báo cáo 038](038-main-benchmark-under-budget-v2.md).

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Trạng thái:** đã hoàn tất policy sáu nhóm trong phạm vi pilot, lựa chọn LLM và benchmark chính. Báo cáo tổng hợp các thực nghiệm đã có; không phát sinh lượt gọi API mới.

## 1. Kết quả chính và trình tự thực hiện

Dự án xây dựng Agent đề xuất thí nghiệm ML trong không gian tám model, preprocessing và hyperparameter được kiểm soát. Mục tiêu là vừa tìm cấu hình tốt, vừa lưu được bằng chứng, giả thuyết, hành động và cập nhật kế hoạch để đánh giá chất lượng quyết định.

Trình tự đã làm:

**Tìm cấu hình tham chiếu công khai → chạy lại để chứng minh target khả thi → phân nhóm yêu cầu → chạy hiệu chỉnh ngân sách → khóa sáu trần → xác nhận trên dataset riêng → chọn LLM trong trần → benchmark năm phương pháp → phân tích kết quả và reasoning.**

| Giai đoạn | Đầu ra đã có |
| --- | --- |
| Xây dựng bộ bài toán | 64 yêu cầu trên 11 dataset: 31 yêu cầu đạt ngưỡng có cấu hình chứng minh và 33 yêu cầu maximize |
| Xác định ngân sách | 18 case hiệu chỉnh, ba case mỗi nhóm; 13 case xác nhận; sáu trần từ 0,04 đến 0,14 USD/phiên |
| Đánh giá hệ thống sau chọn model | 45 phiên = ba dataset × ba seed × năm phương pháp; 45 cấu hình cuối đã đánh giá test |
| Phân tích reasoning | Đối soát dữ liệu có cấu trúc và đọc/chấm 64 mẫu; có cả minh chứng cập nhật kế hoạch và lỗi kiến thức ML |

## 2. Vì sao chia thành sáu nhóm?

### 2.1. Chia theo yêu cầu đầu ra, không chia theo các bước workflow

Mọi nhóm đều có quyền chọn model, preprocessing và hyperparameter trong cùng action space. Ta không chia thành nhóm “chỉ chọn model”, “chỉ tuning” hay “chỉ xử lý dữ liệu”. Khác biệt nằm ở mục tiêu cần đạt và đặc điểm dữ liệu biết trước khi tối ưu.

Có hai dạng mục tiêu:

- **Đạt ngưỡng (`reach_target`):** tìm cấu hình có CV macro-F1 ít nhất bằng target, đạt thì dừng.
- **Maximize:** tìm điểm cao nhất có thể trong ngân sách cho phép, không có target cố định. Không đồng nghĩa tìm được tối ưu toàn cục.

Cách tách này tham khảo hai góc nhìn *fixed-target* và *fixed-budget* trong [COCO — Performance Assessment, mục Fixed-Budget versus Fixed-Target](https://numbbo.github.io/coco-doc/perf-assessment/#fixed-budget-versus-fixed-target-approach). COCO đo chi phí bằng số lần đánh giá hàm; dự án vận dụng cách nhìn đó để theo dõi phí API, không lấy mức USD từ COCO.

### 2.2. Tách hai profile dữ liệu

| Profile | Quy tắc trên development data |
| --- | --- |
| A — `numeric` | Không thiếu dữ liệu, tối đa 30 feature, tỷ lệ lớp thiểu số ít nhất 20% |
| B — `structured` | Có thiếu dữ liệu, hoặc hơn 30 feature, hoặc tỷ lệ lớp thiểu số dưới 20% |

Cả A và B trong phiên bản này vẫn là **dữ liệu numeric**, không phải A là bảng số còn B là text/ảnh/categorical. Thiếu dữ liệu, số chiều và mất cân bằng lớp được chọn để phân tầng những điều kiện có thể ảnh hưởng đến lựa chọn ML và diễn giải của Agent. Đây là giả thuyết thiết kế cần kiểm chứng, không phải kết luận B luôn khó hoặc đắt hơn A.

Hướng dùng đặc điểm dataset để chọn chính sách có tiền lệ trong [Auto-sklearn 2.0 — Feurer và cộng sự, JMLR 2022, mục 4.1](https://jmlr.org/papers/volume23/21-0992/21-0992.pdf): họ học bộ chọn chính sách, dùng số mẫu và số feature làm meta-feature đơn giản. Ta dùng router theo luật, không triển khai bộ học chính sách tương đương. **Mốc 30 feature, 20% và quy tắc missing của ta không lấy từ bài này**, mà là quy ước pilot kế thừa; chưa có nghiên cứu loại bỏ từng yếu tố để chứng minh đây là ranh giới phân nhóm tốt nhất.

### 2.3. Với target, phân khoảng cải thiện thấp hơn/cao hơn

Sau khi đã có target thực đo, tính:

`p = (target − baseline) / (1 − baseline)`

Baseline là CV macro-F1 của LR khởi tạo. `p` biểu diễn phần khoảng cách còn lại tới điểm 1 mà yêu cầu muốn cải thiện; không phải xác suất thành công hay dự báo chi phí. Ví dụ minh họa công thức: baseline 0,80, target 0,84 thì p = 0,20. Ví dụ này chỉ giải thích phép tính, không phải target dùng trong thực nghiệm.

Điểm chia được fit **chỉ từ target phía hiệu chỉnh**: tính trung vị p trong từng dataset, rồi trung vị giữa các dataset cùng profile. Cách này tránh dataset có nhiều target/seed chi phối phép chia.

| Profile | Trung vị p từng dataset hiệu chỉnh | Điểm chia cuối |
| --- | --- | ---: |
| A | MAGIC: 0,2890467818; Phoneme: 0,5302297980 | 0,40963828987535333 |
| B | Breast-w: 0,1672359214; Madelon: 0,3301497069 | 0,24869281414083166 |

Công thức p và cách lấy trung vị là lựa chọn phân tầng của dự án. Các giá trị điểm chia là **kết quả tính từ dữ liệu reference**, không phải con số trích từ bài báo. Phân nhóm được khóa trước chạy Agent trên bộ này, nhưng sau khi đã xem reference CV để xây dựng task; không gọi là đăng ký trước mọi phép đo.

### 2.4. Sáu nhóm cuối cùng

| Nhóm | Mục tiêu | Profile | Điều kiện bổ sung |
| --- | --- | --- | --- |
| 1 | Đạt ngưỡng, khoảng cải thiện thấp hơn | A | p ≤ 0,40963828987535333 |
| 2 | Đạt ngưỡng, khoảng cải thiện cao hơn | A | p > 0,40963828987535333 |
| 3 | Đạt ngưỡng, khoảng cải thiện thấp hơn | B | p ≤ 0,24869281414083166 |
| 4 | Đạt ngưỡng, khoảng cải thiện cao hơn | B | p > 0,24869281414083166 |
| 5 | Maximize | A | Không dùng p |
| 6 | Maximize | B | Không dùng p |

**Vì sao là sáu:** hai profile × ba trường hợp mục tiêu = sáu ô thực nghiệm. Đây là phương án phân tầng nhỏ, giải thích được và có dữ liệu ở cả hai phía hiệu chỉnh/xác nhận; chưa chứng minh sáu tốt hơn bốn hay tám nhóm. Không xếp sáu nhóm thành một thứ tự dễ–khó.

Bằng chứng: [quy tắc và phép tính đầy đủ](../docs/GROUNDED_CASE_GROUPS.md), [snapshot phân nhóm có checksum](../configs/grounded_partition_v1.json), [64 request đã gán nhóm](../configs/grounded_requests_v2.json).

## 3. Target lấy từ đâu, làm sao biết có thể đạt?

Không tự lấy `baseline + một tỷ lệ tùy chọn` rồi yêu cầu Agent đạt. Quy trình hiện hành:

1. Tìm run/cấu hình công khai, chủ yếu trên OpenML; kiểm tra model, toàn bộ preprocessing và hyperparameter có nằm trong registry không.
2. Chạy lại cấu hình tương thích và LR trên cùng dữ liệu, split, seed và development CV của dự án.
3. Chỉ tạo yêu cầu cải thiện khi cấu hình tham chiếu thực sự hơn LR; target không vượt kết quả đã đo của cấu hình đó.
4. Lưu cấu hình chứng minh (*witness*), nguồn, kết quả và checksum riêng. Agent nhận yêu cầu và baseline, **không nhận lời giải witness**.

Ví dụ Breast-w seed 42: LR đạt 0,964171, Extra Trees tham chiếu đạt 0,972395 macro-F1. Cấu hình có nguồn [OpenML run 10592483](https://www.openml.org/search?type=run&id=10592483); điểm trên là **đo lại trong dự án**, không gán accuracy của nguồn thành macro-F1 của ta. Nguồn và kết quả local được nối trong [catalog target hiện hành](../artifacts/week7/grounded_partition_v1/CATALOG.md).

OpenML lưu run gắn với task, flow/cấu hình và kết quả để truy vết; một run cộng đồng không mặc nhiên là bài báo phản biện. Xem [tài liệu chính thức về run](https://openml.github.io/docs/concepts/runs/). Reference có RF ngoài số cây được phép, SMOTE hoặc xử lý ngoài registry không được dùng để chứng minh target của action space hiện tại.

Bộ cuối có 90/90 experiment reference/baseline thực thi thành công, sinh 31 target và 33 maximize. Một target có witness chỉ chứng minh **tồn tại lời giải trên CV đã khóa**, không chứng minh Agent tìm thấy, không chứng minh đạt trên test, và không chứng minh tối ưu toàn cục.

Các pilot cũ dùng target tổng hợp và trần cũ được giữ làm lịch sử, không dùng làm bằng chứng chính cho sáu trần hiện hành. Spambase là bước kiểm tra phương pháp trước đó, không cộng thành dataset thứ 12 của bộ hiện hành.

## 4. Các bước thực nghiệm xác định trần

### 4.1. Tách dữ liệu và khóa điều kiện

| Vai trò | Dataset | Cách dùng |
| --- | --- | --- |
| Hiệu chỉnh | Diabetes, Breast-w, Phoneme, Madelon, MAGIC | Fit điểm chia, xây dựng trần; sau đó dùng phía này để chọn LLM |
| Xác nhận ngân sách | Mozilla4, KC2, QSAR, Banknote, Blood Transfusion, APS Failure | Chạy Agent dưới trần đã khóa, không chỉnh trần từ kết quả này |

Đây là tách **theo dataset**, khác với tách development/test bên trong mỗi dataset. Reference CV của cả hai phía đã được quan sát khi xây dựng task; chỉ kết quả Agent phía xác nhận là chưa mở khi khóa trần.

Từ 64 yêu cầu, chọn **18 case hiệu chỉnh, ba case mỗi nhóm**, và **13 case xác nhận** gồm bảy target, sáu maximize. Không tuyên bố đã chạy toàn bộ 64. Có nhóm chỉ một dataset hiệu chỉnh; nhiều seed không thay thế nhiều dataset độc lập.

Chạy hiệu chỉnh với GPT-5 mini snapshot, reasoning low, Agent v4, tám model ML, tối đa 24 kết quả/phiên gồm LR ban đầu. Chọn một LLM để đo trước; chưa coi đây là LLM tốt nhất. Registry, prompt, fold và metric được khóa để chi phí có điều kiện đo rõ ràng.

### 4.2. Đo chi phí cần dùng trong mỗi case

- **Target:** lấy chi phí tích lũy tới lần đầu đạt target. Nếu chưa đạt, giữ trạng thái chưa đạt và chi phí đã quan sát; không gọi đó là mức đủ tiền để đạt.
- **Maximize hoàn tất:** xem quỹ đạo 24 kết quả, lấy thời điểm đầu đạt ít nhất `baseline + 0,95 × (best_cả_phiên − baseline)`. Lấy chi phí tới thời điểm đó làm căn cứ. 95% là mức giữ phần cải thiện quan sát được, **không phải 95% xác suất thành công hoặc 95% tối ưu toàn cục**.
- **Ngoại lệ MAGIC:** timeout sau 21 kết quả. Dùng toàn bộ chi phí tính vào ngân sách gồm reservation lỗi; không coi quỹ đạo thiếu là đủ 24 lượt hay lấy 95% như một phiên hoàn tất.

Mốc 95% và quy tắc xử lý là lựa chọn vận hành của dự án, không phải định mức từ bài báo. Phép tính dùng chi phí không cache để giảm phụ thuộc vào cache tình cờ; usage có cache được báo riêng. [Phương pháp và điều kiện đã khóa](../docs/GROUNDED_CAP_METHOD.md).

**Lưu ý cập nhật 15/11:** phép cộng dự phòng ở phần dưới là phương pháp v1 đã dùng, hiện đang được rà soát lại vì guard yêu cầu quá nhiều tiền trước call. [Bằng chứng và hướng sửa](033-budget-margin-research-and-diagnostic.md). Chưa có trần v2 được xác nhận; giữ số liệu cũ để truy vết.

### 4.3. Từ chi phí đo sang trần nhóm

`Trần nhóm = làm tròn lên 0,01 USD(max chi phí căn cứ của ba case + 0,022548 USD)`

Lấy max để bao phủ cả ba quan sát hiệu chỉnh, cộng một request dự phòng và làm tròn cho dễ áp dụng. Đây là lựa chọn chừa thêm tiền dự phòng cho pilot nhỏ, **không phải ước lượng percentile có bảo đảm thống kê**.

Dự phòng 0,022548 USD tính từ envelope request và đơn giá đã khóa trong cấu hình thực nghiệm:

`58.192 token input × 0,25 USD/triệu + 4.000 token output × 2 USD/triệu = 0,022548 USD`.

58.192 là giới hạn input nội bộ để hạch toán (50.000 byte payload cộng allowance 8.192 token), không phải context window tối đa của model. Đây là dự phòng kỹ thuật của dự án, không phải phí thực của mọi call hay bảo đảm hóa đơn từ nhà cung cấp. [Cấu hình giá/envelope đã dùng](../configs/grounded_budget_completion_v3.json).

Trước call, client kiểm tra còn đủ dự phòng trong trần phiên, giai đoạn và cả đợt. Đạt target thì dừng; lỗi/retry/response bị validator từ chối vẫn tính phí. Thiếu usage thì giữ reservation. Vì vậy dừng vì trần không có nghĩa đã tiêu hết từng cent.

### 4.4. Sáu trần và phép tính cụ thể

Đơn vị: USD API cho cả phiên tối ưu, không phải cho từng quyết định; không bao gồm quy đổi chi phí CPU.

| Nhóm | Max căn cứ thực đo | Cộng dự phòng | Trần sau làm tròn | Case quyết định max |
| --- | ---: | ---: | ---: | --- |
| 1. Target thấp hơn — A | 0,01383725 | 0,03638525 | **0,04** | MAGIC seed 137 target 2 |
| 2. Target cao hơn — A | 0,06424625 | 0,08679425 | **0,09** | Phoneme seed 137 target 2 |
| 3. Target thấp hơn — B | 0,03465650 | 0,05720450 | **0,06** | Breast-w seed 42 target 1 |
| 4. Target cao hơn — B | 0,01514625 | 0,03769425 | **0,04** | Madelon seed 2026 target 1 |
| 5. Maximize — A | 0,10905275 | 0,13160075 | **0,14** | MAGIC seed 42, phiên gián đoạn |
| 6. Maximize — B | 0,07347925 | 0,09602725 | **0,10** | Breast-w seed 42 |

Nhóm 4 rẻ hơn nhóm 3 không phải lỗi: đây là kết quả trên những case và quỹ đạo Agent khác nhau, không phải quan hệ chi phí đơn điệu theo p. Maximize A còn bị ảnh hưởng bởi timeout và khoản dự phòng giữ lại. Không dùng bảng này để khẳng định A khó hơn B hoặc target cao luôn rẻ hơn.

Mở [policy chính thức](../configs/grounded_cost_policy_v1.json) để xem **cả ba case căn cứ của mỗi nhóm**, số call và chi phí; không chỉ case max trong bảng trên.

### 4.5. Khóa trần rồi xác nhận trên dataset riêng

| Nhóm | Kết quả xác nhận dưới trần |
| --- | --- |
| 1 | 2/2 target đạt |
| 2 | 2/2 target đạt |
| 3 | 1/1 target đạt |
| 4 | 1/2 target đạt |
| 5 | 4/4 maximize cải thiện so với LR |
| 6 | 2/2 maximize cải thiện so với LR |

Tổng **6/7 target đạt, 6/6 maximize tăng điểm, 13/13 phiên nằm trong trần**; 147/151 lượt train mới thực thi thành công. Không sửa trần sau khi xem các kết quả này.

Case APS `case_41138_42_target_1` chưa đạt: best 0,880085 so target 0,891890; chi phí tính vào ngân sách 0,02063750/0,04 USD, phần còn lại không đủ reservation call tiếp theo. Có witness nhưng Agent chưa tìm thấy lời giải trong phiên này; không suy ra target bất khả thi hoặc thêm tiền chắc chắn giải quyết được.

QSAR maximize timeout sau 18 kết quả, chi phí tính vào ngân sách 0,09571550/0,10 USD; giữ trong mẫu và giữ khoản chưa rõ usage. Maximize xác nhận chỉ chứng minh tăng điểm trong trần, **chưa kiểm tra giữ 95% lợi ích so với chạy dài hơn ngoài mẫu**.

[Bảng từng case và log](../artifacts/week7/grounded_budget_final_v3/RESULTS.md), [audit](../artifacts/week7/grounded_budget_final_v3/verification.json), [báo cáo kỹ thuật 028](028-grounded-budget-ceilings.md).

Phần benchmark chọn model được trình bày riêng tại [LLM_SELECTION_BENCHMARK.md](../docs/LLM_SELECTION_BENCHMARK.md). Các phiên đánh giá hệ thống dưới đây sử dụng **GPT-5 mini low** đã được chọn.

## 5. Kết quả chạy và so sánh hệ thống sau lựa chọn LLM

### 5.1. Thiết kế và ý nghĩa

Ba dataset KC2/Blood Transfusion/QSAR × ba seed 42/137/2026 × năm phương pháp = 45 phiên. Mỗi phiên tối đa 24 kết quả ML, khởi tạo LR chung, cùng fold và không gian tám model. Hai biến thể LLM dùng trần maximize đã khóa: 0,14 USD cho A và 0,10 USD cho B.

| Phương pháp | Cách chọn thí nghiệm tiếp theo |
| --- | --- |
| Random Search | Lấy mẫu cấu hình trong không gian hợp lệ |
| Optuna TPE | Dùng điểm các thử nghiệm trước để đề xuất cấu hình |
| Theo luật | Áp dụng quy tắc đã viết sẵn |
| LLM có feedback | Nhận lịch sử, chẩn đoán và bằng chứng để đề xuất, cập nhật kế hoạch |
| LLM không feedback | Không nhận outcome các lần chạy; đối chứng với gói thông tin bị loại bỏ |

Cấu hình cuối được chọn bằng CV trên development; refit rồi đánh giá test giữ riêng. Dataset benchmark không dùng chọn LLM, nhưng đã dùng ở bước xác nhận ngân sách; không gọi toàn bộ dữ liệu hoàn toàn chưa được quan sát.

**Ma trận chính chỉ là maximize.** Sáu nhóm được nghiên cứu ở bước ngân sách; không nói benchmark 45 phiên xác nhận lại cả sáu loại mục tiêu. Đây là giới hạn độ phủ hiện tại.

### 5.2. Kết quả test theo trần v2 — cập nhật 16/11

Macro-F1 trung bình ba seed. Trần KC2/Blood 0,089 USD, QSAR 0,104 USD; tối đa 24 ML.

| Phương pháp | KC2 | Blood Transfusion | QSAR |
| --- | ---: | ---: | ---: |
| Random Search | 0,644529 | 0,610456 | 0,846874 |
| Optuna TPE | 0,698302 | 0,619320 | 0,835801 |
| Theo luật | 0,663978 | 0,590957 | 0,859808 |
| LLM có feedback | 0,691827 | 0,557601 | 0,849917 |
| LLM không feedback | 0,678844 | 0,629642 | 0,839252 |

Agent kém TPE trung bình 0,018026 trên test (3 thắng/1 hòa/5 thua), kém bản không feedback 0,016131 (4/1/4). Không kết luận Agent hay feedback giúp điểm test tốt hơn.

Dùng lại 42 kết quả test, refit/test 3 cấu hình đổi incumbent; rút ngắn 5 prefix và bổ sung 8 response/8 ML cho 3 phiên QSAR. Giữ các ca hạ tầng trong mẫu. Đây là replay + bổ sung, không phải 45 phiên mới; test đã từng được xem ở v1. Toàn bộ TPE vẫn dùng revision 3, không chọn bản điểm cao hơn.

[Bảng đầy đủ và log](../artifacts/main_benchmark_v2/RESULTS.md), [bản trình bày](../docs/MAIN_BENCHMARK_RESULTS.md), [kiểm chứng](../artifacts/main_benchmark_v2/verification.json), [báo cáo 038](038-main-benchmark-under-budget-v2.md).

### 5.3. Minh chứng reasoning

Blood seed 42, lượt 4 không cải thiện sau khi giảm C=0,01; lượt 5 nhận feedback và đổi C=0,2, CV tăng nhẹ. Blood seed 2026, lượt 4 tăng C nhưng giải thích sai là tăng regularization. Các lượt này còn trong prefix v2, cho thấy cả cập nhật kế hoạch lẫn lỗi lập luận. [Mở quyết định và kết quả](../artifacts/main_benchmark_v1/presentation_evidence.json).

Bản chấm 64 mẫu và thống kê audit v1 là lịch sử; không đổi nhãn thành rubric v2. Chưa chấm lại toàn bộ rubric hoặc có người chấm độc lập. Schema/claim số khớp không bảo đảm mọi giải thích ML đúng.

## 6. Phần nào tham khảo, phần nào tự thiết kế, phần nào thực đo?

| Nội dung | Căn cứ | Phạm vi có thể khẳng định |
| --- | --- | --- |
| Đo chi phí tới target / chất lượng trong budget | COCO, nguồn ở mục 2.1 | Tham khảo cách đánh giá; không lấy USD hay sáu nhóm từ nguồn |
| Chọn chính sách dựa trên đặc điểm dataset | Auto-sklearn 2.0, mục 4.1, nguồn ở mục 2.2 | Có tiền lệ cho hướng thích ứng; router theo luật của ta đơn giản hơn và khác phương pháp |
| Cấu hình tham chiếu và provenance | OpenML runs, nguồn ở mục 3 | Có cấu hình công khai để đối chiếu; run không đồng nghĩa bài báo phản biện |
| Target khả thi | Chạy lại cấu hình hợp lệ trên CV của dự án | Điểm do ta đo, không lấy nguyên điểm nguồn; witness không gửi Agent |
| Sáu nhóm; mốc 30 feature/20%; công thức p | Dự án tự thiết kế | Phân tầng pilot, chưa chứng minh tối ưu |
| Hai điểm chia p | Tính từ reference phía hiệu chỉnh | Số liệu tái tạo được; không dùng phí Agent để chia nhóm |
| Mốc giữ 95%, max cộng một reservation, làm tròn cent | Quy tắc kỹ thuật của dự án | Không có bảo đảm xác suất thành công thống kê |
| Sáu mức USD | Quỹ đạo Agent hiệu chỉnh + công thức đã nêu | Có bảng tính/case nguồn; chất lượng ngoài mẫu đo riêng |
| Kết quả chạy hệ thống và lỗi reasoning | Log thực, test, audit và đọc mẫu | Có bằng chứng hiệu năng và hành vi quan sát được; chưa có chấm reasoning độc lập |

Các nguồn phương pháp COCO, bài Auto-sklearn 2.0 và tài liệu OpenML đã được đọc đối chiếu lại ngày 15/11/2026. Trang giao diện một run OpenML không tải được qua công cụ web ở lượt tổng hợp này; provenance chi tiết vẫn dựa trên snapshot/catalog đã lưu khi xây dựng bộ case, không tuyên bố vừa tái tải và xác nhận toàn bộ run từ mạng.

## 7. Chi phí toàn bộ đợt nghiên cứu và kiểm tra

| Mốc | Chi phí tính vào ngân sách lũy kế, USD |
| --- | ---: |
| Chốt và xác nhận sáu trần | 1,99105275 |
| Sau chọn LLM | 2,34309155 |
| Sau đánh giá hệ thống | **3,59981980** |
| Hạn mức được duyệt | **5,00** |

Phần chạy hệ thống sau chọn model: usage 1,11838025 USD, tính vào ngân sách 1,25672825 USD. Còn 1,40018020 USD. Đây là **đợt grounded-study mới**, không phải tổng chi phí từ đầu project; các đợt cũ đã hạch toán riêng. Không gọi số tiền tính vào ngân sách là hóa đơn đã thanh toán. Giá trị này giữ phí lỗi và dự phòng request chưa có usage; không cộng lại lịch sử replay.

Đối soát cuối có ở [ngân sách](../artifacts/week7/grounded_budget_final_v3/verification.json), [chọn model](../artifacts/week7/model_selection_v1/verification.json) và [đánh giá hệ thống](../artifacts/main_benchmark_v1/verification.json). Lượt viết báo cáo này kiểm tra lại phép làm tròn trần, số liệu policy và đường dẫn tài liệu; không chạy lại train/test hay gọi LLM.

## 8. Kết luận, giới hạn và bước tiếp theo

**Đã có:** sáu loại yêu cầu được định nghĩa trước chạy Agent; bộ target có lời giải thuộc action space; bảng trần có phép tính từ dữ liệu; xác nhận chất lượng dưới trần; kết quả chạy hệ thống sau chọn LLM trong phạm vi đã khóa. Khi nhận yêu cầu mới thuộc phạm vi numeric binary classification, router dùng mục tiêu, baseline và metadata để gán nhóm rồi áp trần, không chạy cả phiên trước mới báo trần. Router không tự chứng minh một target mới bất kỳ là khả thi.

**Chưa chứng minh:** sáu nhóm là cách chia tốt nhất, trần luôn đủ để đạt mục tiêu, hay Agent có hiệu năng vượt baseline. Mẫu ngân sách nhỏ, một số nhóm chỉ một dataset; đánh giá hệ thống chỉ ba dataset và mục tiêu maximize. 95% gain ngoài mẫu chưa được kiểm chứng bằng quỹ đạo dài hơn. LLM cũng chưa trực tiếp lập kế hoạch theo số USD còn lại: context báo slot ML, guard tiền nằm ở client.

**Kết luận khoa học hiện tại:** hệ thống cho phép truy vết và kiểm tra chuỗi quyết định ML, thấy được cả cập nhật kế hoạch lẫn lỗi lập luận; lợi ích về test score chưa được chứng minh. Bước tiếp theo là đối chiếu rubric với người chấm độc lập và hoàn thiện demo/báo cáo từ artifact đã khóa. Nếu sửa Agent theo các lỗi vừa thấy, phải ghi phiên bản mới và đánh giá riêng, không sửa ngược kết quả này.
