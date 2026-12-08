# Ngân sách theo yêu cầu tối ưu ML — căn cứ nghiên cứu

**Điều chỉnh theo yêu cầu người dùng, 27/10/2026:** ưu tiên chất lượng; dùng một model để hiệu chỉnh trước khi benchmark. Xây nhóm bằng mục tiêu và metadata đầu vào, tự tạo bộ bài toán hiệu chỉnh/xác nhận riêng, rồi mới chốt bảng nhóm → trần. Đợt mới được duyệt tối đa **5 USD**, chạy theo giai đoạn. [Giao thức và tiêu chí chất lượng](REQUEST_BUDGET_STUDY.md).

**Chỉ sử dụng trần theo nhóm sau khi vượt qua xác nhận.** Trạng thái và kết quả mới nhất nằm trong [báo cáo 020](../reports/020-request-policy-quality-first.md). Ba mức 0,03/0,04/0,05 USD ở mục 7 là lịch sử đo chi phí theo số lượt với GPT-5 nano; không dùng làm bảng phân loại yêu cầu hiện hành. Dưới đây giữ căn cứ và kết quả cũ để truy vết.

## Chính sách đang hiệu chỉnh — sáu nhóm đã được duyệt 31/10/2026

Dùng đúng **3 mục tiêu × 2 nhóm metadata** trong [bảng phân loại và căn cứ nghiên cứu](REQUEST_GROUPING_RATIONALE.md).
Tài liệu này giải thích nguồn COCO, meta-learning, Auto-sklearn 2.0 và phần thiết kế riêng;
không gán bảng sáu nhóm hay con số USD của project cho paper.
[Giao thức hiệu chỉnh/xác nhận](REQUEST_BUDGET_STUDY.md) giữ nguyên ngưỡng chất lượng.

**Các mục 1–7 bên dưới là lịch sử khảo sát và quyết định cũ.** Những bảng yêu cầu theo
bước workflow, trần theo số lượt, hoặc đề xuất chọn nhiều model không còn là chính sách
hiện hành. Giữ lại để truy vết, không sử dụng chúng để định tuyến yêu cầu mới.

## 1. Nghiên cứu bên ngoài cho biết gì?

| Nguồn gốc | Số liệu hoặc quy tắc đã công bố | Có thể dùng làm căn cứ nào? |
| --- | --- | --- |
| **BudgetMLAgent**, Gandhi và cộng sự (2024), §4.4, Table 2 — [bài báo](https://arxiv.org/html/2411.07464v1) | Trung bình mỗi phiên: cấu hình Gemini + GPT-4 có expert, không retrieval là **0,054 USD khi Gemini miễn phí**, **0,120 USD khi tính phí Gemini**; baseline GPT-4 không retrieval là **0,931 USD**. | Chứng cứ trực tiếp rằng agent thực nghiệm ML có thể được nghiên cứu ở quy mô phần nhỏ của một USD/phiên. Đây là trung bình thực nghiệm, **không phải trần** hoặc giá hiện hành. |
| **BudgetMLAgent**, cùng Table 2 | Hai cấu hình Gemini đơn có trung bình tính phí **0,034 và 0,044 USD/phiên**. Cấu hình Gemini + GPT-4 có expert, không retrieval ở bài spaceship-titanic có chi phí tính phí **0,213 USD/phiên**. | Cho các mốc chi phí quan sát được để thiết kế phép thử ngân sách; không chứng minh tương ứng dễ/vừa/khó. Phải đánh giá cả chất lượng, không chỉ giá. |
| **AIDE**, Jiang và cộng sự (2025), Appendix B.2 — [Cost Analysis](https://arxiv.org/html/2502.13138v1) | Phần lớn nhiệm vụ Weco-Kaggle dưới **1,50 USD**, một số khoảng **2,50 USD** tiền LLM; dùng GPT-4 Turbo và giá đầu năm 2024. | Cho thấy chi phí theo nhiệm vụ biến động. Agent tự viết/sửa mã có phạm vi rộng hơn repo; không dùng con số này để yêu cầu project phải chi từng ấy. |
| **MLE-bench**, Chan và cộng sự, bản v3 (2024), §2.1/A.2 — [bài báo](https://arxiv.org/html/2410.07095v3) | Chia Low/Medium/High theo thời gian kỹ sư có kinh nghiệm tạo lời giải hợp lý: **<2 giờ, 2–10 giờ, >10 giờ**, không tính thời gian train. Thí nghiệm chính dùng **24 giờ/phiên**. | Căn cứ cho việc phân loại độ phức tạp yêu cầu trước thực nghiệm. **Paper không cung cấp bảng trần USD theo ba nhóm**; giờ làm của người không thể đổi trực tiếp thành tiền API. |

Các số thuộc model, phiên bản giá, task và cách tính của từng nghiên cứu. Không cộng chi phí API với GPU/CPU rồi so như cùng một loại; không biến trung bình thành mức tối đa; không so hiệu quả của repo với paper khi chưa chạy cùng giao thức.

**Kết luận từ nguồn:** có căn cứ cho phân loại nhiệm vụ và đo chi phí theo phiên, nhưng chưa tìm được trong các nguồn đã đọc một bảng chuẩn “yêu cầu dễ = X USD, khó = Y USD” áp dụng trực tiếp cho project. Số đo calibration ở mục 6 bổ sung bằng chứng cho project, không thay thế hoặc được gán thành kết luận của các paper trên.

## 2. Các mức tiền có thể đem kiểm chứng trước khi chọn LLM

Đề xuất khảo sát **0,05 / 0,12 / 0,25 USD cho cả phiên**. Đây là **các trần ứng viên do project đề xuất để thử**, không phải kết luận paper, không phải mức chi bắt buộc và chưa gắn nhãn dễ/vừa/khó.

| Trần ứng viên | Cách hình thành con số | Giới hạn của suy luận |
| --- | --- | --- |
| **0,05 USD** | Làm tròn lên mốc trung bình 0,044 USD của cấu hình chi phí thấp trong BudgetMLAgent | Trung bình thấp không chứng minh mọi run hoàn thành dưới 0,05; đây là phép thử ngân sách thấp. |
| **0,12 USD** | Dùng trực tiếp mốc trung bình tính phí 0,120 USD của cấu hình có expert | Một mốc tham chiếu có nguồn, không phải bảo đảm thành công hay trần đã được chứng minh. |
| **0,25 USD** | Làm tròn lên mốc 0,213 USD ở một nhiệm vụ của cùng nghiên cứu | Việc làm tròn là lựa chọn thực nghiệm của project; không phải hệ số độ khó khoa học. |

**Khuyến nghị hiện tại:** lấy ba mức này làm lưới ngân sách để đánh giá ứng viên LLM, với **0,25 USD là mức cao nhất được đề xuất cho một phiên thử**, không tự áp mức này cho mọi yêu cầu. Đợt calibration đã được phép chạy với tổng bảo vệ dưới 1 USD; xem mục 6. Không mặc định GPT-4o-mini; không dùng giá model đã có để suy ngược ra trần.

Muốn nói “nhóm khó cần 0,25 USD” với giảng viên, phải có kết quả cho thấy ở mức thấp hơn nhóm đó thường không đáp ứng yêu cầu, còn mức cao hơn cải thiện đủ để biện minh chi phí. Hiện chưa có kết quả ấy. Nếu tất cả ứng viên không đạt trong lưới này, báo chưa đáp ứng hoặc thu hẹp yêu cầu; không tự nâng trần.

## 3. Phân loại yêu cầu ban đầu, rồi hiệu chỉnh ngân sách theo nhóm

Các nhóm dưới đây là thiết kế của project lấy cảm hứng từ phân loại theo nhiệm vụ của MLE-bench, không phải nhãn do paper gán cho dataset của ta.

| Nhóm yêu cầu | Ví dụ hợp đồng đầu vào | Cách xác định trước khi chạy |
| --- | --- | --- |
| **Khởi tạo/khảo sát** | Tạo pipeline hợp lệ và mốc chất lượng ban đầu; không cam kết vượt một baseline mạnh | Dữ liệu/target/metric đã xác định, không có điều kiện cải thiện khắt khe. |
| **Tối ưu trong không gian đã khai báo** | Tìm cấu hình có CV tốt nhất trong tám model và ngân sách cho phép | Nhiều hướng model/preprocessing, cần lựa chọn và tuning; chưa đòi ngưỡng tăng cụ thể so với incumbent mạnh. |
| **Cải thiện có mục tiêu/ràng buộc** | Vượt baseline hiện có một mức được yêu cầu, hoặc đạt metric đồng thời đáp ứng giới hạn tài nguyên đã được hỗ trợ | Có baseline tham chiếu, ngưỡng chấp nhận và điều kiện cần thỏa; phải kiểm tra yêu cầu có nằm trong khả năng hệ thống. |

Một yêu cầu gắt hơn chỉ tạo **giả thuyết cần nhiều ngân sách hơn**, không chứng minh chắc chắn khó hơn/khả thi. Không dùng số dòng dataset hoặc F1 thấp để tự gán “khó”. Yêu cầu latency/inference là mở rộng cần đo và triển khai trước, chưa coi là chức năng hiện có.

Phiếu yêu cầu cần có: dataset/target; metric; mục tiêu tìm tốt nhất hay đạt ngưỡng; baseline và nguồn số đo nếu có; constraints; giới hạn thời gian/train; trần API; tiêu chí kết thúc. Kết quả tốt nhất được chọn bằng CV; test giữ riêng để đánh giá, không dùng làm tín hiệu tăng ngân sách hay chọn LLM.

## 4. Quy trình chọn model và benchmark sau khi chốt trần

1. Chốt các yêu cầu phát triển đại diện cho từng nhóm và tiêu chí chấp nhận, trước khi xem kết quả. “Pipeline chạy được” và “cải thiện baseline” phải báo riêng.
2. Sàng lọc LLM theo ngân sách ứng viên, khả năng output có cấu trúc và context; xác minh đơn giá chính thức tại thời điểm chạy. Chưa chốt model trong tài liệu này.
3. So các ứng viên trên cùng yêu cầu, seed, search space và giới hạn ML/thời gian. Đánh giá chi phí cả phiên, tỷ lệ đáp ứng yêu cầu, chất lượng CV và reasoning; tính cả retry và run thất bại.
4. Với mỗi nhóm, chọn mức ngân sách thấp nhất đáp ứng tiêu chí đã thống nhất trên các phiên phát triển; công bố số mẫu và độ bất định. Nếu dữ liệu ít, gọi đó là mức tạm thời, không công bố bảo đảm xác suất thành công.
5. Đóng băng bảng nhóm yêu cầu → trần phiên → model/chính sách đã chọn, rồi mới chốt ma trận benchmark độc lập. Không tăng trần vì một phương pháp đang thua. Các baseline dùng cùng hợp đồng nhiệm vụ, giới hạn ML và cách chọn kết quả; đối chứng bỏ feedback giữ cùng model và trần để tránh lẫn ảnh hưởng.

**Tổng ngân sách phải tính sau khi có thiết kế:** `tổng trần = Σ(số phiên của từng mức × trần mức đó)`, cộng các phiên chọn model/chạy lại đã dự trù. Ví dụ toán học: nếu vẫn có 18 phiên LLM và tất cả nhận trần 0,12 USD thì tổng trần là **2,16 USD**; ở 0,25 USD là **4,50 USD**. Đây là kịch bản, không phải đề nghị chạy lại ma trận cũ hoặc số tiền chắc chắn phải chi. Các phiên chọn LLM nằm ngoài hai phép nhân đó.

## 5. Điều phải hoàn thiện trước thực thi

Runtime benchmark chính có guard USD riêng cho GPT-4o-mini. Harness calibration riêng ở mục 6 đã có guard đa-model và ledger tổng; chưa thay thế runtime benchmark chính. Cần hỗ trợ bảng giá có phiên bản, tổng ledger và giữ chỗ chi phí trước request để không vượt trần phiên/tổng; thiếu usage thì dừng đối soát. Cache chỉ giảm chi thực tế, không dùng giảm giá chưa chắc nhận được để hứa trần. Không chỉ kiểm tra đã tiêu bao nhiêu sau khi request hoàn tất.

Phần 1–5 ghi lại căn cứ và đề xuất nghiên cứu ban đầu. Calibration trả phí triển khai sau đó nằm ở mục 6; **chưa hoàn thành tuần 7**. Mức dễ/vừa/khó cuối cùng phải được hiệu chỉnh bằng thử nghiệm, thay vì gán ba con số từ cảm tính.


## 6. Thực nghiệm hiệu chỉnh theo yêu cầu — 26/10/2026

**Trạng thái 27/10/2026:** ma trận 48 phiên đã kết thúc; [báo cáo 019](../reports/019-diverse-budget-calibration.md) có số liệu. Bốn phiên xác nhận 20 lượt đã có kết quả ở mục 7; chưa chạy benchmark chính. Cấu hình đã đóng băng trong [contract](../artifacts/week7/budget_calibration_v2_20261025/contract.json), không đổi prompt/model/tiêu chí theo kết quả từng phiên.

Ma trận: **8 loại yêu cầu × 3 LLM × 2 seed = 48 phiên dự kiến**. Mỗi phiên có LR khởi tạo chung, 3-fold CV, registry đủ tám model; 4 lượt ML cho khảo sát và 10 lượt cho các yêu cầu còn lại. Giới hạn 14 API attempt/phiên, tối đa 4.000 output token/call (gồm reasoning token). Đây là phép đo phạm vi nhỏ để chọn model/ngân sách, chưa phải benchmark chính.

| Yêu cầu ban đầu | Dữ liệu phát triển | Tiêu chí |
| --- | --- | --- |
| Khởi tạo pipeline | Dữ liệu tổng hợp phân tách tương đối rõ | Có ít nhất hai experiment ML thành công, gồm LR ban đầu |
| Tìm cấu hình cho quan hệ phi tuyến | Two moons có nhiễu | Báo best CV và mức tăng; không bịa ngưỡng tối ưu toàn cục |
| Tối ưu dữ liệu hỗn hợp | Số + phân loại, 8% ô thiếu | Báo best CV và mức tăng; cho phép thay preprocessing |
| Đạt ngưỡng khi lệch lớp | Tổng hợp lệch lớp xấp xỉ 90/10 | CV macro-F1 ≥ 0,80 |
| Cải thiện baseline yếu | Two moons, LR ban đầu | Tăng ≥ 0,01 so với LR |
| Cải thiện baseline mạnh | Phần development Breast Cancer | Tăng ≥ 0,005 so với LR |
| Đạt ngưỡng trên nhiều feature nhiễu | Tổng hợp 80 feature, 8 informative | CV macro-F1 ≥ 0,85; không bổ sung feature selection ngoài registry |
| Yêu cầu rất cao trên dữ liệu nhiễu | Tổng hợp với `flip_y=0.25` | CV macro-F1 ≥ 0,99; báo không đạt nếu kết quả chưa đạt |

Các ngưỡng trên là **yêu cầu ví dụ đặt trước**, không phải chuẩn khoa học về độ khó. Ca 0,99 chưa được chứng minh bất khả thi. Hai ca moons cùng dữ liệu nhưng yêu cầu khác nhau để kiểm tra cả ảnh hưởng của mục tiêu đầu vào. Không ghép các dataset; mỗi ca chạy độc lập. Không dùng Adult/Credit Default/Spambase hoặc test score để chọn LLM. Dữ liệu tổng hợp hỗ trợ kiểm soát đặc tính nhưng chưa đại diện đầy đủ cho dữ liệu thực tế.

### Model và chi phí

Đơn vị bảng giá: USD/1 triệu token, Standard API; [giá chính thức](https://developers.openai.com/api/docs/pricing), xác minh 25/10/2026.

| Snapshot | Input | Cached input | Output | Thiết lập |
| --- | ---: | ---: | ---: | --- |
| `gpt-4o-mini-2024-07-18` | 0,15 | 0,075 | 0,60 | temperature 0,3 |
| `gpt-5-nano-2025-08-07` | 0,05 | 0,005 | 0,40 | reasoning effort low |
| `gpt-5.4-nano-2026-03-17` | 0,20 | 0,02 | 1,25 | reasoning effort low |

Ban đầu có GPT-4.1 nano, nhưng API trả 404/model deprecated ở bước thử và kiểm tra lại. Đã giữ [lỗi gốc](../artifacts/week7/budget_calibration_20261025/diagnostic_error.json), chuyển sang contract v2 trước khi so sánh ba model. Không coi model có trong API list là bằng chứng gọi được endpoint.

Trần thử nghiệm là **0,25 USD/phiên**, **0,78 USD toàn đợt v2**; cộng **0,2127152 USD dự phòng** của hai request bị từ chối ở đợt đầu, tổng bảo vệ **0,9927152 USD < 1 USD**. Khoản dự phòng không phải tiền đã được xác nhận tính phí.

Harness lưu giữ chỗ trước mỗi call theo toàn bộ context tối đa và output tối đa, chưa trừ cache; sau khi có usage mới thay bằng chi phí token. Cách này bảo thủ: dự phòng/call lần lượt là **0,0216 / 0,0216 / 0,085 USD**, lớn hơn nhiều tiền request thực tế. Do đó trần được guard hiện tại chấp nhận không đồng nghĩa với số tiền nhiệm vụ thực sự cần.

Một request timeout ở v2 không có usage: giữ nguyên toàn bộ dự phòng, đánh dấu phiên gián đoạn, không tự retry hoặc xem phí bằng 0. [Policy tiếp tục](../artifacts/week7/budget_calibration_v2_20261025/continuation_policy.json) cho phép chạy phiên khác trong phần trần còn lại sau khi trừ khoản đó. Báo riêng **chi phí có usage**, **chi phí bảo thủ không cache + dự phòng chưa rõ**, và **trần**.

### Đọc kết quả đúng phạm vi

- [Harness](../scripts/run_budget_calibration.py), [cấu hình](../configs/budget_calibration.json), [ledger](../artifacts/week7/budget_calibration_v2_20261025/ledger.jsonl) và [kiểm tra offline](../scripts/summarize_budget_calibration.py).
- Tiếp tục đủ số lượt ngay cả khi đạt mục tiêu sớm để quan sát đường cong; `first_goal_cost_usd` cho biết chi phí tại lần đầu đạt mục tiêu. Mỗi lượt đều giữ incumbent tốt nhất, không thay bằng cấu hình mới tệ hơn.
- “Completed” nghĩa là hoàn tất số lượt, không bảo đảm mọi đề xuất hợp lệ hoặc mục tiêu chất lượng đã đạt. Báo riêng lỗi, trùng, số ML thành công, tỷ lệ đạt yêu cầu và chi phí cả phiên.
- Hai seed chỉ đủ khuyến nghị tạm thời. Không suy ra rằng yêu cầu khó nhất định cần nhiều tiền hơn; nếu mục tiêu không đạt thì chưa có bằng chứng tăng trần sẽ giải quyết được.
- Chưa chấm rubric định tính trong calibration này. Validator kiểm chứng claim có cấu trúc, không chứng minh toàn bộ lời giải thích hoặc chất lượng reasoning.


## 7. Kết quả thăm dò lịch sử — 27/10/2026 (không phải policy theo loại yêu cầu)

Đã đi qua **48 phiên so ba LLM** (47 hoàn tất, một gián đoạn), thêm **4 phiên xác nhận 20 lượt**. Chi phí API có usage của hai giai đoạn **0.546633 USD**; tổng bảo thủ gồm mọi dự phòng **0.817478 USD**, dưới trần 1 USD. [Báo cáo đầy đủ và kết quả từng ca](../reports/019-diverse-budget-calibration.md).

**GPT-5 nano là ứng viên ưu tiên về chi phí**: rẻ nhất theo trung bình trong cả tám nhóm; có nhiều cấu hình bị từ chối hơn GPT-4o-mini (nhãn thống kê cũ đã được đính chính trong báo cáo 019). Chưa chấm rubric để chọn model reasoning tốt nhất. Ba mức dưới là **trần cả phiên**, gắn với phạm vi yêu cầu ban đầu, không cấp tiền cho từng quyết định:

| Phạm vi yêu cầu | Lượt ML tối đa | Trần cả phiên (USD) | Chi phí đã đo (USD/phiên) | Căn cứ |
| --- | ---: | ---: | --- | --- |
| Khởi tạo/khảo sát | 4 | **0.03** | 0.00171–0.00260 | Replay guard từ ledger, làm tròn lên 1 cent |
| Tìm kiếm/cải thiện trong phạm vi thử | 10 | **0.04** | 0.00571–0.00855 | Replay guard từ ledger, làm tròn lên 1 cent |
| Tìm kiếm mở rộng, khai báo từ đầu | 20 | **0.05** | 0.01373–0.01573 | Chạy xác nhận trực tiếp ở trần này |

**Căn cứ con số:** lưới nghiên cứu ban đầu 0,05/0,12/0,25 USD có nguồn ở mục 1–2; phép thử sau đó cho số liệu chi phí thấp hơn. Trần 4/10 lượt được suy ra bằng replay guard: lấy mức lớn nhất của `chi phí không cache trước call + reservation call`, làm tròn lên 1 cent. Trần 0,05 USD đã được chạy trực tiếp trên bốn phiên 20 lượt. [Chi tiết số đo/công thức](../artifacts/week7/budget_confirmation_20/budget_recommendations.json).

**Giới hạn áp dụng:** snapshot GPT-5 nano đang thử, cùng context/registry/output cap; xác nhận 20 lượt chỉ trên ca hỗn hợp/thiếu và nhiều feature, hai seed. Hai trần đầu là suy luận từ ledger, chưa phải thử nghiệm mới ở đúng trần đó. Không phải chi phí tối thiểu được chứng minh hoặc cam kết cho mọi dataset.

**Theo yêu cầu khó hơn:** phân nhóm thủ công theo mục tiêu/phạm vi; hiện chưa đủ bằng chứng gán ngân sách cao hơn chỉ vì yêu cầu có ngưỡng F1 hoặc baseline mạnh. Các mục tiêu chưa đạt vẫn chưa có ngân sách đủ để đạt được chứng minh. Có thể đề xuất phạm vi tìm kiếm mở rộng từ đầu với trần 0,05 USD, nhưng không gọi đó là bảo đảm thành công hoặc tự nâng tiền khi kết quả thấp.

Chưa tích hợp phân nhóm tự động/policy này vào runtime benchmark chính. Phần lớn tiền dự phòng guard đến từ giả định dùng toàn bộ context; phải tách điều đó khỏi mức phí thực sự quan sát được. Không lấy guard lớn của GPT-5.4 nano làm bằng chứng rằng nhiệm vụ ML cần nhiều tiền hơn.
