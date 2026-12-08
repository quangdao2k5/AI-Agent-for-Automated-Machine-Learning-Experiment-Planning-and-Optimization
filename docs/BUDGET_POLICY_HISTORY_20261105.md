# Trần chi phí theo sáu nhóm yêu cầu

**Mới nhất 05/11 — v4 đã có sáu quỹ đạo:** 4/4 target đạt, hai maximize hoàn tất 24 kết quả/phiên; 69 API call, 68 ML mới thành công, **0,28429445 USD**. Tổng đợt mới **0,71095655 USD theo usage / 0,72979175 USD bảo thủ**, còn **4,27020825 USD**. Đã tính cả phiên v3 có lỗi validator (không dùng phiên đó chọn trần). [Báo cáo 027](../reports/027-protocol-repair-and-grounded-trajectories.md), [chi phí từng case](../artifacts/week7/grounded_stage3_v4/RESULTS.md). Chưa gán trần nhóm từ một case/nhóm; phía xác nhận chưa chạy. Các mốc giai đoạn trước bên dưới là lịch sử.

**05/11 — ngân sách mới được duyệt riêng:** người dùng duyệt tối đa **5 USD cho bộ case có witness**, chạy theo giai đoạn (`grounded-study-20261105-5usd`). Chi phí probe MAGIC **0,00312575 USD** được tính vào đợt mới đúng một lần; hai study `request_policy_v1/v2` có tổng bảo thủ 4,80131950 USD thuộc đợt cũ. Không dùng phần dư 0,19555475 USD của cách tính trước làm hạn mức cho bộ case mới. Ledger và báo cáo lịch sử giữ nguyên. [Phê duyệt và cách tách sổ](../artifacts/week7/grounded_stage1_v2/authorization.json).

Giai đoạn đầu chọn sáu case hiệu chỉnh / năm dataset, một case mỗi nhóm; giới hạn bảo vệ 0,60 USD, tối đa 60 attempt. Kiểm tra quyết định khởi tạo trước khi chạy tiếp tới checkpoint 8 kết quả mỗi phiên (gồm LR tái sử dụng); budget Agent nhìn thấy vẫn là 24 slots để có thể resume cùng hợp đồng. Target đạt thì dừng ngay; maximize chỉ đo quỹ đạo điểm–chi phí, không khẳng định tối ưu toàn cục. Những giới hạn vận hành này **không phải trần nhóm đã hiệu chỉnh**. [Cấu hình](../configs/grounded_stage1_v2.json), [sổ tổng hợp giai đoạn](../artifacts/week7/grounded_stage1_v2/summary.json).

**Kết quả giai đoạn đầu:** 29 API call / 29 ML mới thành công, **0,098651 USD**; 3/4 target đạt, hai maximize cải thiện. Tổng đợt mới gồm probe **0,10177675 USD**, còn **4,89822325 USD**. Chưa chốt trần nhóm từ một case/nhóm; tiếp tục xử lý điểm yếu trong kế hoạch/diễn giải trước mở rộng. [Báo cáo 026](../reports/026-grounded-budget-stage-one.md), [giao thức đợt mới](GROUNDED_BUDGET_STUDY.md).

**Cập nhật 03/11/2026 — tạm ngừng áp policy cho yêu cầu mới.** Các target tổng hợp trước đây chưa có cấu hình chứng minh khả thi trong action space. Bảng dưới giữ làm kết quả lịch sử của pilot, không phải ngân sách đã được xác nhận cho bài toán có target khả thi. `configs/request_budget_policy.json` đã chuyển sang trạng thái suspended; hàm định tuyến từ chối sử dụng. Bản lịch sử ở `artifacts/week7/request_policy_v2/operating_policy.json` được giữ nguyên.

Trình tự hiện hành: nguồn công khai → cấu hình hợp lệ → đo cùng CV/metric → khóa target khả thi → hiệu chỉnh/xác nhận ngân sách → benchmark. Cập nhật 05/11: đã bổ sung witness và [khóa sáu nhóm case mức pilot](GROUNDED_CASE_GROUPS.md): 31 target + 33 maximize, tổng 90/90 ML reference thành công trên 11 dataset. Ranh giới khoảng cải thiện được fit từ yêu cầu hiệu chỉnh; không còn loại p > 0,40. Cả sáu nhóm có case ở hai phía nhưng một số nhóm chỉ có một dataset. [Báo cáo 024](../reports/024-grounded-case-groups.md). Mọi trần của bộ mới đang là `null`; giai đoạn đầu chưa đủ xác nhận mức tiền cho các nhóm. Không diễn giải tỷ lệ thất bại cũ là bằng chứng Agent kém hoặc cần tăng tiền.

**Chốt 01/11/2026 — phạm vi pilot.** Dùng `gpt-5-mini-2025-08-07`, reasoning low,
registry tám model, tối đa 24 lượt ML và guard API của bản hiệu chỉnh này.
Đây là trần cho **cả phiên**, không phải từng quyết định; tiền thực chi thường thấp hơn trần.

## 1. Bảng trần được chốt

| Nhóm | Trần USD/phiên | Hiệu chỉnh tại trần | Xác nhận | Trạng thái chất lượng |
| --- | ---: | --- | --- | --- |
| 1 — Ngưỡng cải thiện nhỏ, dữ liệu A | **0.16** | 5/6 | 1/3 | Best effort; không đạt gate |
| 2 — Ngưỡng cải thiện nhỏ, dữ liệu B | **0.16** | 6/6 | 2/3 | Best effort; không đạt gate |
| 3 — Ngưỡng cải thiện lớn, dữ liệu A | **0.24** | 4/6 | 1/3 | Best effort; không đạt gate |
| 4 — Ngưỡng cải thiện lớn, dữ liệu B | **0.24** | 4/6 | 0/3 | Best effort; không đạt gate |
| 5 — Tìm best, dữ liệu A | **0.16** | 6/6 | 3/3 | Đạt gate pilot |
| 6 — Tìm best, dữ liệu B | **0.16** | 6/6 | 3/3 | Đạt gate pilot |

Trong lưới đã thử, A/B nhận cùng trần cho từng mục tiêu. Chưa có bằng chứng
để gán mức tiền khác nhau chỉ vì metadata; sáu nhóm vẫn được giữ để theo dõi
chất lượng riêng. Không khẳng định phân nhóm metadata đã giúp giảm chi phí.

**2/6 nhóm đạt cả gate hiệu chỉnh và xác nhận.** Nhóm best effort vẫn có
trần vận hành cụ thể; hệ thống phải báo đúng việc chưa đạt mục tiêu và giữ
incumbent thực đo, không tự tăng tiền hoặc gọi kết quả đó là thành công.

A: toàn số, không thiếu, ≤30 feature, lớp thiểu số ≥20%. B: có categorical,
missing, >30 feature hoặc lớp thiểu số <20%. Đây là nhóm đặc tính, không phải
nhãn dễ/khó. Với mục tiêu đạt ngưỡng, p=(target−baseline)/(1−baseline):
nhỏ là 0<p≤0,10, lớn là 0,10<p≤0,40. Ví dụ baseline 0,80 thì mục tiêu 0,82
và 0,88 lần lượt thuộc hai mức. Baseline phải có CV tương thích và được cung cấp.

## 2. Vì sao mỗi nhóm nhận mức tiền đó?

- **1 — Ngưỡng cải thiện nhỏ, dữ liệu A:** 0.12 USD: 4/6; 0.16 USD: 5/6; 0.24 USD: 6/6. Mức thấp nhất đạt ít nhất 5/6 trên hiệu chỉnh. Mean best CV theo mức tiền: 0.12: 0.90433; 0.16: 0.92346; 0.24: 0.92450. Xác nhận độc lập: 1/3; usage đã ghi nhận trung bình 0.04649 USD, lớn nhất 0.05379 USD.
- **2 — Ngưỡng cải thiện nhỏ, dữ liệu B:** 0.12 USD: 4/6; 0.16 USD: 6/6; 0.24 USD: 6/6. Mức thấp nhất đạt ít nhất 5/6 trên hiệu chỉnh. Mean best CV theo mức tiền: 0.12: 0.84063; 0.16: 0.87951; 0.24: 0.88013. Xác nhận độc lập: 2/3; usage đã ghi nhận trung bình 0.02261 USD, lớn nhất 0.05473 USD.
- **3 — Ngưỡng cải thiện lớn, dữ liệu A:** 0.12 USD: 3/6; 0.16 USD: 4/6; 0.24 USD: 4/6. Không mức nào đạt 5/6; chọn mức có nhiều ca đạt nhất, rồi mean best CV cao hơn, rồi mức rẻ hơn khi hòa. Đây là trần best effort, không phải bằng chứng đạt yêu cầu với tỷ lệ 80%. Mean best CV theo mức tiền: 0.12: 0.90474; 0.16: 0.91847; 0.24: 0.92117. Xác nhận độc lập: 1/3; usage đã ghi nhận trung bình 0.05863 USD, lớn nhất 0.08830 USD.
- **4 — Ngưỡng cải thiện lớn, dữ liệu B:** 0.12 USD: 3/6; 0.16 USD: 3/6; 0.24 USD: 4/6. Không mức nào đạt 5/6; chọn mức có nhiều ca đạt nhất, rồi mean best CV cao hơn, rồi mức rẻ hơn khi hòa. Đây là trần best effort, không phải bằng chứng đạt yêu cầu với tỷ lệ 80%. Mean best CV theo mức tiền: 0.12: 0.85435; 0.16: 0.88223; 0.24: 0.88327. Xác nhận độc lập: 0/3; usage đã ghi nhận trung bình 0.08975 USD, lớn nhất 0.09133 USD.
- **5 — Tìm best, dữ liệu A:** 0.12 USD: 3/6; 0.16 USD: 6/6; 0.24 USD: 6/6. Mức thấp nhất đạt ít nhất 5/6 trên hiệu chỉnh. Mean best CV theo mức tiền: 0.12: 0.89784; 0.16: 0.92159; 0.24: 0.92409. Xác nhận độc lập: 3/3; usage đã ghi nhận trung bình 0.05339 USD, lớn nhất 0.05373 USD.
- **6 — Tìm best, dữ liệu B:** 0.12 USD: 4/6; 0.16 USD: 6/6; 0.24 USD: 6/6. Mức thấp nhất đạt ít nhất 5/6 trên hiệu chỉnh. Mean best CV theo mức tiền: 0.12: 0.85126; 0.16: 0.88160; 0.24: 0.88264. Xác nhận độc lập: 3/3; usage đã ghi nhận trung bình 0.05422 USD, lớn nhất 0.05450 USD.

Các số được chọn trong lưới 0,12/0,16/0,24 USD đã khảo sát; không khẳng định
đó là mức tối thiểu trên mọi giá trị USD liên tục.

Tiêu chí gốc: chọn mức thấp nhất đạt ≥80% case hiệu chỉnh (5/6), rồi kiểm tra
trên ba case mới (cần 3/3). Nhóm không có mức đạt gate dùng quy tắc best effort
đã ghi trước validation, chỉ từ training. Không chọn lại trần từ kết quả
validation, không thay tiêu chí để làm đẹp bảng.

[Toàn bộ bảng theo case và link log](../artifacts/week7/request_policy_v2/GROUP_EVIDENCE.md) ·
[JSON xác nhận 18 case](../artifacts/week7/request_policy_v2/operating_policy.json) ·
[Kiểm chứng độc lập](../artifacts/week7/request_policy_v2/operating_verification.json).

## 3. Vì sao là sáu nhóm, tham khảo từ đâu?

- **Mục tiêu:** COCO phân biệt đánh giá theo ngân sách cố định và theo điểm đích.
  Ta tách đạt ngưỡng và tìm best trong trần, khảo sát thêm hai mức yêu cầu cải thiện.
  [Hansen và cộng sự, COCO Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/).
- **Dữ liệu:** meta-learning sử dụng số feature, tỷ lệ categorical, missing và
  phân bố lớp để mô tả task. Ta dùng các tín hiệu biết trước để chia A/B.
  [Vanschoren, §3.1/Table 1](https://arxiv.org/html/1810.03548#S3.SS1).
- **Hiệu chỉnh rồi áp dụng:** Auto-sklearn 2.0 đánh giá chính sách offline và
  dùng metadata chọn chính sách cho dataset mới. Ta dùng bảng luật 3×2 nhỏ,
  không triển khai lại selector của họ. [Feurer và cộng sự, JMLR 2022](https://jmlr.org/papers/v23/21-0992.html).

**Không nguồn nào trong số này quy định đúng sáu nhóm hay số USD của ta.**
Cách kết hợp 3×2 và các ngưỡng là thiết kế project; tiền được chọn từ log thực.
[Bản giải thích chi tiết, giới hạn và nguồn](REQUEST_GROUPING_RATIONALE.md).

## 4. Bằng chứng và chi phí của đợt hiệu chỉnh

- Hoàn tất 36 case hiệu chỉnh và đánh giá 18 case xác nhận (gồm 2 case
  timeout được giữ trong mẫu số), sáu họ dữ liệu tổng hợp.
  Seed hiệu chỉnh 301/302; xác nhận 901 với số dòng, nhiễu/missing/tỷ lệ lớp
  thay đổi. Không trộn dataset; không dùng test của benchmark chính.
- Audit 57 phiên đóng: 1170 lượt ML
  thành công và 4364 claim số liệu đã đối chiếu. Đây không
  thay thế chấm rubric định tính. Bộ tham chiếu tám model gồm 168 lượt ML riêng.
- Tổng API quy đổi usage của đợt request-policy v1+v2: **4.343428 USD**;
  tổng bảo thủ gồm dự phòng chưa rõ: **4.801320 USD**, dưới 5 USD đã duyệt.
  Chi phí này gồm gate cũ và phiên bị ngắt, không cộng đợt khảo sát cũ 0,5466 USD.
- Giữ 4 reservation lỗi chưa rõ tổng 0.432 USD và toàn bộ phí đã biết.
  Hai phiên đầu được thay thế; 2 phiên validation gián đoạn tiếp theo
  giữ trong mẫu số. Không gọi usage đã biết của chúng là tổng hóa đơn đầy đủ.

Riêng nhóm có case timeout, thống kê usage là phần đã ghi nhận, chưa gồm phí
request không rõ; tổng bảo thủ vẫn giữ đủ reservation.

Giá quy đổi Standard: input 0,25; cached input 0,025; output 2 USD/triệu token,
đối chiếu 31/10/2026 tại [OpenAI pricing](https://developers.openai.com/api/docs/pricing).
Không phải hóa đơn của dịch vụ cung cấp API. Client dự phòng tối đa 0,108 USD
trước mỗi call; vì vậy trần 0,16 cho phép khoảng 0,052 USD đã chi trước khi
không còn đủ dự phòng call kế tiếp. Call cuối có thể đưa thực chi vượt 0,052
nhưng vẫn nằm trong trần 0,16. Không diễn giải dự phòng là tiền task phải tiêu.

**Điều chỉnh thực thi khi xác nhận:** các target còn lại dừng ngay khi đã đạt
ngưỡng sau ít nhất hai ML thành công; tăng timeout transport lên 180 giây,
SDK vẫn không retry. Không đổi prompt, cap hoặc định nghĩa đạt mục tiêu.
Các phiên trước sửa giữ nguyên. Vì vậy không dùng thống kê phí này làm so sánh
thời gian/chi phí có kiểm soát giữa hai chế độ dừng. Hai timeout giữ lại là
thất bại quan sát của hệ thống, không quy hoàn toàn cho model hoặc ngân sách.
[Manifest thay đổi](../artifacts/week7/request_policy_v2/validation_execution_protocol.json).

## 5. Cách áp dụng và giới hạn

[Cấu hình policy](../configs/request_budget_policy.json) và
[hàm `assign_operating_budget`](../scripts/apply_request_budget.py) nhận yêu cầu
+ metadata, trả nhóm, trần, model và trạng thái chất lượng; không chạy thử
Agent để tìm ngân sách. [18 ví dụ định tuyến](../artifacts/week7/request_policy_v2/routing_examples.json).

Phạm vi đo: binary tabular classification, macro-F1, development 800–960 dòng,
2–80 feature, lớp thiểu số khoảng 10,6–50%, missing tối đa khoảng 12,2%.
Các khoảng này chỉ là miền quan sát, không chứng minh mọi tổ hợp trong miền.
Ba case xác nhận/nhóm là bằng chứng pilot, không bảo đảm tỷ lệ thành công trên
mọi dataset. p chỉ được thử tại 0,10 và 0,40; nội suy trong nhóm là giả thuyết.
Yêu cầu ngoài miền, p>0,40, thiếu baseline hoặc ràng buộc chưa hỗ trợ bị từ chối
định tuyến; không tự áp cap. Đổi model/prompt/guard cần đánh giá lại.

Maximize được kiểm tra với best của tám cấu hình tham chiếu −0,01 F1;
không khẳng định đạt optimum. Benchmark chọn model tiếp theo chưa chạy.

[Giao thức đầy đủ](REQUEST_BUDGET_STUDY.md) ·
[Lịch sử quyết định trước khi chốt](BUDGET_POLICY_20261027_HISTORY.md).
