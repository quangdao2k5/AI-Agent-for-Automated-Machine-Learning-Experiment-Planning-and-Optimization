# Báo cáo tuần 4–6: kết quả và minh chứng

Tài liệu trình bày trực tiếp qua Teams. Các kết quả cần nói đã có ngay bên dưới; bấm vào liên kết nếu cần xem dữ liệu gốc. Số liệu lấy từ pilot đã chạy, cập nhật tài liệu ngày 24/10/2026.

## 1. Kết quả đã hoàn thành trong tuần 4–6

| Tuần | Công việc đã hoàn thành | Kết quả thực tế | Mở bằng chứng |
| --- | --- | --- | --- |
| 4 | Tích hợp OpenAI; gửi lịch sử cho Agent, nhận cấu hình, kiểm tra và chạy ML, trả kết quả cho lượt sau | 10/10 ML thành công, chín phản hồi API; best CV macro-F1 0,973763 | [Kết quả phiên](../artifacts/week4/pilot_20261011_live/pilot_results.json) · [Đồ thị](../artifacts/week4/pilot_20261011_live/best_so_far.png) |
| 5 | Chuẩn hóa context thành memory có cấu trúc; kiểm chứng số liệu viện dẫn; tiếp tục phiên bị ngắt | 20/20 ML thành công, 51 claim số liệu được kiểm tra; dừng ở lượt 8 rồi tiếp tục đến 20, tám kết quả đầu giữ nguyên | [Kết quả và kiểm chứng resume](../artifacts/week5/verification.json) · [Memory đã lưu](../artifacts/week5/pilot_20261016/sessions/breast_cancer/llm_agent/seed_42/week5_20261016/memory.json) |
| 6 | Hoàn thiện năm phương pháp so sánh; chọn bằng CV → refit development → test, lưu model; đóng băng phiên bản | 30/30 ML thành công; 5/5 refit/test; năm phiên giữ nguyên kết quả trước resume | [Bảng tổng hợp](../artifacts/week6/pilot_v1/summary.csv) · [Kiểm chứng pilot](../artifacts/week6/verification.json) · [Manifest phiên bản](../artifacts/week6/freeze_v1/manifest.json) |

**Kết quả pilot tuần 6 — Breast Cancer, seed 42, sáu lượt mỗi phương pháp:**

| Phương pháp | ML thành công | Best CV macro-F1 | Test macro-F1 |
| --- | --- | --- | --- |
| Random Search | 6/6 | 0,973763 | 1,000000 |
| Optuna TPE | 6/6 | 0,973763 | 1,000000 |
| Baseline theo luật | 6/6 | 0,973763 | 1,000000 |
| LLM có feedback | 6/6 | 0,973763 | 1,000000 |
| LLM không feedback | 6/6 | 0,973763 | 1,000000 |

Cả năm chọn LR khởi tạo. Kết quả xác nhận quy trình hoạt động; chưa chứng minh Agent tìm kiếm tốt hơn baseline. Test F1=1,0 thuộc split pilot này. [File refit/test của Agent](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/final_evaluation.json) ghi rõ 455 mẫu development, 114 mẫu test, chọn theo CV (`selection_uses_test=false`) và checksum model.

Kiểm thử tại mốc tuần 4/5/6 lần lượt **143/164/196 test đạt**: [log tuần 4](../artifacts/week4/tests.log), [log tuần 5](../artifacts/week5/tests.log), [log tuần 6](../artifacts/week6/tests.log).

### Minh chứng trọng tâm: Agent lập kế hoạch và điều chỉnh qua feedback

**Đã có chuỗi quyết định chạy thật để trình bày. Chưa chứng minh reasoning tốt một cách ổn định hoặc feedback giúp tìm kiếm hiệu quả hơn.** Đối tượng đánh giá là lập luận và hành động được ghi lại, không phải suy nghĩ nội bộ của LLM. Điểm CV là kết quả để kiểm tra giả thuyết; không đặt điều kiện đề tài phải thắng AutoML.

**Ca trình bày: các lượt 2 → 3 → 4, Breast Cancer, seed 42, pilot tuần 6.** Chọn chuỗi liên tiếp quanh lượt 3 đã dùng trong demo, giữ cả đề xuất bị từ chối; đây là minh họa cơ chế, không phải mẫu đại diện để kết luận chất lượng toàn hệ thống. Nội dung tiếng Việt dưới đây là tóm lược log thật.

| Bước | Điều đã diễn ra | Chứng minh được gì? |
| --- | --- | --- |
| Nhận kết quả lượt 2 | Decision Tree có train-F1 **0,988211**, CV-F1 **0,923812**, gap **0,064399**; LR trước đó có CV-F1 **0,973763**. | Có chẩn đoán thực nghiệm để làm căn cứ cho quyết định tiếp theo. |
| Đề xuất đầu cho lượt 3 | Agent nhận ra cây kém LR và đề nghị quay lại LR. Cấu hình trùng LR đã chạy nên Python từ chối. | Feedback được nhắc trong quyết định; hệ thống phát hiện hành động lặp. Đây cũng là lỗi lập kế hoạch của Agent, không phải điểm tốt của reasoning. |
| Sửa đề xuất, chạy lượt 3 | Agent nghi cây overfit, chọn Random Forest với `max_depth=10`, `min_samples_leaf=5`, kỳ vọng CV-F1 có thể **>0,95**. Hai claim CV viện dẫn được kiểm tra khớp. | Có giả thuyết, hành động cụ thể và kỳ vọng ghi **trước khi chạy**. |
| Kết quả lượt 3 | RF đạt CV-F1 **0,933702**, train-F1 **0,977634**, gap **0,043933**. Tốt hơn cây nhưng chưa đạt 0,95 và chưa vượt LR. | Có thể đối chiếu kỳ vọng với kết quả thật, không chỉ đọc lời giải thích của LLM. |
| Phản hồi và hành động lượt 4 | Agent nhận CV **0,9337**, gap **0,0439**, nghi RF còn overfit. Sau một đề xuất LR trùng bị chặn, Agent giảm `max_depth` **10 → 5**, tăng `min_samples_leaf` **5 → 10**. | Lập luận có nhắc feedback cụ thể; cấu hình thực thi phù hợp với ý định giảm độ phức tạp. |
| Kết quả lượt 4 | CV-F1 **0,931590**, train-F1 **0,964655**, gap **0,033065**. Gap giảm nhưng CV cũng giảm; incumbent vẫn là LR. | Hành động không đạt kỳ vọng tăng CV. Giảm gap không đồng nghĩa mô hình tốt hơn. |

**Bấm mở bằng chứng:** [input → quyết định → kết quả lượt 3](../artifacts/demo_week456/week6_turn03_evidence.json); [log quyết định gốc](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/decisions.jsonl) — dòng 3: lượt 2, dòng 4–5: từ chối/sửa lượt 3, dòng 6–7: từ chối/sửa lượt 4; [kết quả ML](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/results.jsonl) — dòng 2–4 tương ứng; [hai đề xuất trùng](../artifacts/demo_week456/week6_rejected_proposals.json).

**Đọc chất lượng reasoning của chính ca này:** hành động giảm độ sâu/tăng số mẫu ở lá phù hợp với giả thuyết giảm overfitting. Tuy nhiên, kế hoạch lượt 3 nói nếu không được sẽ khám phá Extra Trees/HistGradientBoosting, lượt 4 lại tuning RF mà chưa giải thích rõ vì sao đổi kế hoạch. LLM cũng tiếp tục kỳ vọng >0,95 mà chưa nêu căn cứ đủ mạnh. Đây là nhận xét định tính sau khi xem log/outcome, chưa phải điểm chấm benchmark. Việc `reflection.result_vs_incumbent` đúng không tự chứng minh reasoning: giá trị này đã được Python/schema ràng buộc.

| Mức cần chứng minh | Hiện có đến đâu? |
| --- | --- |
| Chuỗi quan sát → giả thuyết → hành động → kết quả → cập nhật hoạt động | **Có bằng chứng chạy thật** ở chuỗi trên; context, quyết định và outcome truy vết được. |
| Quyết định có chất lượng nhất quán | **Chưa kết luận.** Đã có [rubric năm tiêu chí](REASONING_RUBRIC.md); ca trên có cả hành động hợp lý lẫn lỗi lặp/thiếu nhất quán. Cần chấm mẫu theo quy tắc đã chốt. |
| Feedback tạo lợi ích thực nghiệm | **Chưa chứng minh.** Đã chạy phiên có/không feedback, nhưng pilot đều giữ LR tốt nhất. Cần đối chứng nhiều phiên và phân tích chất lượng quyết định, trùng lặp, điểm CV và chi phí. |

**Câu trình bày với thầy:** “Em đã xây dựng được vòng lặp lập kế hoạch dựa trên kết quả thực nghiệm và lưu bằng chứng từng quyết định. Ví dụ này cho thấy Agent đọc gap train–CV, đề xuất giảm độ phức tạp rồi nhận kết quả mới. Hiện Agent còn đề xuất trùng và cập nhật kế hoạch chưa nhất quán; phần tiếp theo sẽ đánh giá các điểm này theo rubric và đối chứng bỏ feedback, thay vì chỉ xét có thắng baseline về F1 hay không.”

## 2. Những hướng đã có, điểm khác của ta và minh chứng

**Trọng tâm của đề tài là kiểm tra chất lượng quyết định trong quá trình thực nghiệm:** Agent dựa vào đâu, chọn bước tiếp theo có hợp lý không và cập nhật kế hoạch thế nào khi nhận kết quả.

| Những hướng đã có | Điểm khác ta tập trung | Kết quả thực tế để trình bày |
| --- | --- | --- |
| **HPO/AutoML — Optuna, auto-sklearn, FLAML:** tìm cấu hình/model/pipeline theo metric và ngân sách. | Ngoài cấu hình tốt nhất, ta lưu và đánh giá **căn cứ → giả thuyết → hành động → kỳ vọng → kết quả → cập nhật kế hoạch**. | Chuỗi lượt 2–4 ở trên cho thấy Agent nghi overfitting, thay đổi cấu hình rồi đối chiếu kết quả. [Mở quyết định và kết quả thật](../artifacts/demo_week456/week6_turn03_evidence.json). |
| **LLM hỗ trợ tối ưu — LLAMBO:** dùng LLM và lịch sử đánh giá trong các thành phần Bayesian optimization. | LLM của ta **lập kế hoạch experiment trực tiếp từ chẩn đoán ML**, kèm kỳ vọng và kế hoạch có điều kiện để xem lại sau khi chạy. | RF lượt 3 có CV-F1 **0,9337**, gap **0,0439**; lượt 4 Agent giảm depth **10 → 5**, tăng min_samples_leaf **5 → 10**. [Log quyết định, dòng 5–7](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/decisions.jsonl). |
| **Agent có reasoning — ReAct, MLAgentBench:** đã có kế hoạch, phản hồi và lưu quá trình; MLAgentBench còn phân tích lỗi lập kế hoạch. | Ta chuyên biệt hóa trong **registry tám model**, kiểm chứng **claim số liệu bằng Python** và kiểm tra cấu hình trước thực thi. Đây là khác biệt triển khai, không nhận việc show reasoning là mới. | **13 claim** của quyết định thực thi được kiểm tra; **hai đề xuất trùng** bị chặn. [Audit](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/audit.json) · [Rejection thật](../artifacts/demo_week456/week6_rejected_proposals.json). |

**Đã chứng minh được:** vòng lặp có chạy thật, quyết định và kết quả truy vết được, có kiểm chứng số liệu/cấu hình. **Chưa chứng minh được:** reasoning luôn hợp lý hoặc feedback làm tìm kiếm tốt hơn. Ca demo cho thấy cả lỗi lặp và kế hoạch chưa nhất quán; đây là những gì cần đánh giá bằng [rubric](REASONING_RUBRIC.md), bên cạnh F1 và chi phí.

[Tổng hợp literature review và nguồn nghiên cứu](RELATED_WORK.md): trình bày theo ba hướng tiếp cận trên; nguồn bài báo nằm ở cuối tài liệu.

## 3. Context gửi cho LLM gồm những gì?

**Memory ở đây là trạng thái thực nghiệm do Python tổng hợp để đưa vào context mỗi lần gọi LLM.** Tuần 4 đã gửi lịch sử và quyết định gần đây. Tuần 5 tổ chức context có cấu trúc, chọn thông tin cần giữ, kiểm tra claim số liệu và hỗ trợ tiếp tục phiên. Chưa có phép đo riêng chứng minh cách tổ chức này làm reasoning tốt hơn tuần 4.

**Input có cấu trúc thống nhất do Python xây dựng:** system prompt quy định nhiệm vụ/hành động; user message chứa `dataset` và `memory`; nếu đề xuất trước bị từ chối thì thêm thông báo sửa lỗi. Tên trường được quy định trong mã, giá trị cập nhật sau mỗi lượt. Đây là cấu trúc đầu vào do chương trình tạo, không phải cơ chế API bảo đảm LLM hiểu đúng dữ liệu.

Context của Agent có feedback trong pilot tuần 5–6 gồm:

| Phần gửi | Nội dung cụ thể | Trường tương ứng |
| --- | --- | --- |
| Nhiệm vụ và quy tắc | Quan sát kết quả, nêu giả thuyết, chọn một experiment, kỳ vọng và kế hoạch có điều kiện; không tự viết mã hoặc thêm model | System prompt |
| Không gian hành động | Tám model được phép; tên/miền siêu tham số; imputation mean/median, scaling none/standard/robust và class weight hợp lệ | System prompt + response schema |
| Tóm tắt dataset | Thống kê phần development: số mẫu/cột, tên cột numeric/categorical, phân bố lớp, số ô thiếu; scope, seed và định danh dữ liệu | `dataset` |
| Ngân sách | Số lượt đã chạy, số lượt còn lại | `completed_slots`, `budget_remaining` |
| Cấu hình tốt nhất — incumbent | ID cấu hình có CV macro-F1 cao nhất đến thời điểm đó | `best_experiment_id` |
| Chẩn đoán | Incumbent và tối đa ba kết quả gần nhất, bỏ ID trùng; mỗi kết quả có cấu hình, trạng thái, metric và lỗi nếu có | `diagnostics` |
| Metric được cung cấp | Mean train/CV macro-F1, độ lệch chuẩn CV, balanced accuracy, gap train–CV, thời gian; điểm train/CV từng fold và các ô TN/FP/FN/TP từng fold nếu có | `diagnostics[].metrics` |
| Đánh giá lượt vừa chạy | ID lượt cuối, có cải thiện incumbent trước đó không, ID incumbent trước và chênh lệch CV | `latest_review` |
| Các cấu hình đã thử | ID, model, siêu tham số, preprocessing, class weight; phục vụ tránh trùng | `tried_configs` |
| Giả thuyết và kế hoạch trước | Tối đa ba quyết định đã thực thi gần nhất: hypothesis, expected outcome, conditional plan và outcome | `recent_hypotheses` |
| Lỗi và đề xuất bị từ chối | Tối đa ba lỗi ML gần nhất; ba rejection gần nhất, tổng số đề xuất trùng | `recent_errors`, `proposal_rejections`, `duplicate_proposals` |
| Model chưa thử và quy ước | Danh sách model chưa thử; quy ước đọc confusion matrix; số mục lịch sử đã lược bỏ | `untried_models`, `confusion_matrix_convention`, `omitted_*` |

Nếu lượt trước không hợp lệ, bổ sung thông báo yêu cầu sửa. Memory có ngưỡng 24.000 ký tự; khi quá dài, lược cấu hình cũ/giả thuyết cũ và ghi số mục bị lược, giữ chẩn đoán cốt lõi. Chỉ gửi metric thực sự có; metric thiếu không được tự điền bằng 0.

**Ngoài prompt, API nhận JSON schema** để ràng buộc cấu trúc phản hồi, model/siêu tham số và ID/metric bằng chứng theo context. Python kiểm tra tiếp trước khi chạy. Dữ liệu từng dòng và kết quả tập test giữ riêng không được gửi làm context.

**Ví dụ context thật trước lượt 3 pilot tuần 6:**

| Thông tin | Giá trị trong request |
| --- | --- |
| Dataset development | 455 mẫu, 30 cột numeric, không có cột categorical; lớp 0: 285, lớp 1: 170; không có ô thiếu |
| Ngân sách | Đã chạy hai lượt, còn bốn lượt |
| Incumbent | LR, ID `4900a9dc4a1d`, CV-F1 0,973763 |
| Kết quả vừa chạy | Decision Tree, ID `f1cd73867447`, CV-F1 0,923812; train-F1 0,988211; gap ≈ 0,0644 |
| Đánh giá kết quả mới | `not_improved`, CV giảm khoảng 0,04995 so với incumbent trước |
| Kế hoạch trước đó | Nếu cây không đạt kỳ vọng thì quay về LR và tuning |

[Mở context, schema và quyết định thật đã trình bày lại cho dễ đọc](../artifacts/demo_week456/week6_turn03_evidence.json): xem `system_prompt`, `user_context`, `response_schema`. Đây là dữ liệu trích từ **dòng 5** của [decisions.jsonl gốc tuần 6](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/decisions.jsonl), parse JSON để dễ xem; không sinh bằng LLM mới. `memory.json` cuối phiên là trạng thái sau khi chạy xong; context chính xác trước mỗi quyết định nằm trong `messages` của bản ghi đó.

## 4. Quy trình chạy một phiên

```text
Dataset → chia development/test → tạo các fold CV trên development
    ↓
Chạy Logistic Regression khởi tạo chung, tính là lượt 1
    ↓
Bộ đề xuất chọn cấu hình tiếp theo
    ↓
Kiểm tra đề xuất → chạy ML bằng 3-fold CV
    ↓
Lưu kết quả → cập nhật lịch sử và incumbent → đề xuất lượt tiếp theo
    ↓
Hết ngân sách → chọn cấu hình có CV tốt nhất
    ↓
Refit trên toàn bộ development → đánh giá test giữ riêng → lưu model/kết quả
```

Incumbent là cấu hình có CV tốt nhất đã tìm thấy. Một bước thử kém hơn vẫn được lưu, nhưng không thay incumbent. Mỗi thí nghiệm gồm một cấu hình được đánh giá qua cả ba fold; preprocessing chỉ fit trên phần train của từng fold.

**Bằng chứng hoàn tất luồng:** [final_evaluation.json tuần 6](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/final_evaluation.json) ghi cấu hình được chọn bằng CV, 455 mẫu development, 114 mẫu test và checksum model. Pilot tuần 4–5 chỉ đánh giá CV; bước refit/test hoàn thiện ở tuần 6. [Mã vòng lặp](../src/session.py) · [Refit/test](../src/final_evaluation.py).

## 5. Output LLM theo schema nào?

**Có JSON Schema bắt buộc qua Structured Outputs.** Khung trường cố định theo phiên bản; ràng buộc ID/metric bằng chứng thay đổi theo context từng lượt.

| Trường output Agent có feedback | Ý nghĩa |
| --- | --- |
| `observation` | Nhận xét về kết quả đang có |
| `hypothesis` | Giả thuyết cần kiểm tra |
| `action_type`, `rationale` | Loại hành động và lý do lựa chọn |
| `config` | Model, siêu tham số, preprocessing và class weight đề xuất |
| `expected_outcome` | Kết quả kỳ vọng trước khi chạy |
| `conditional_plan` | Dự định bước tiếp theo nếu kết quả ủng hộ/không ủng hộ giả thuyết |
| `evidence_ids`, `evidence` | ID thí nghiệm và các claim gồm tên metric, giá trị đo |
| `reflection` | ID lượt vừa chạy, đánh giá so với incumbent trước và cập nhật kế hoạch |

Từ tuần 5, Agent có feedback được kiểm tra cả `evidence` và `reflection`; tuần 4 đã có các trường quyết định và ID viện dẫn nhưng chưa có hai trường này. Biến thể không feedback tuần 6 bỏ `evidence_ids`, `evidence`, `reflection` vì không được nhận kết quả ML để viện dẫn.

**Ví dụ thật:** [schema và output ở lượt 3](../artifacts/demo_week456/week6_turn03_evidence.json), xem `response_schema` và `LLM_decision`. [Mã tạo schema/parser](../src/llm/parsing.py).

## 6. Kiểm tra gì trước khi chạy và công bố kết quả?

| Thời điểm | Kiểm tra thực hiện | Minh chứng/mã liên quan |
| --- | --- | --- |
| Nhận API response | Có phản hồi đầy đủ; xử lý refusal, output bị cắt hoặc rỗng | [API client](../src/llm/client.py) |
| Parse output | JSON đọc được; đúng trường/kiểu dữ liệu, action hợp lệ | [Parser](../src/llm/parsing.py) |
| Kiểm chứng bằng chứng | ID có trong context; metric tồn tại; giá trị khớp số đo trong sai số cho phép; reflection khớp lượt trước | [Lượt 3 kiểm tra hai claim](../artifacts/demo_week456/week6_turn03_evidence.json), `evidence_validation` · [Hàm kiểm tra](../src/llm/memory.py) |
| Trước chạy ML | Model thuộc registry; tham số đúng miền/tổ hợp; dataset/seed đúng; cấu hình không trùng, kể cả defaults | [Hai đề xuất trùng bị chặn](../artifacts/demo_week456/week6_rejected_proposals.json) · [Validator](../src/validator.py) |
| Sau chạy ML | Lưu metric do Python tính, trạng thái thành công/lỗi/timeout; cập nhật incumbent | [Kết quả ML thật](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/results.jsonl) |
| Audit phiên LLM | Đối chiếu quyết định–cấu hình–outcome, claim, usage; kiểm tra ablation không nhận feedback ngoài quy định | [Audit Agent](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/audit.json) · [Audit ablation](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_no_feedback/seed_42/audit.json) |
| Trước refit/test | Phiên đã kết thúc; source, dữ liệu và split khớp; chọn theo CV. Khi dùng lại final đã lưu, kiểm tra định danh và checksum model | [Final evaluator](../src/final_evaluation.py) |

Đề xuất không hợp lệ được yêu cầu sửa, **tối đa ba lần đề xuất cho một lượt**. Hết lần sửa vẫn sai thì ghi lượt lỗi, không chạy ML cấu hình sai. Lỗi/timeout khi chạy ML cũng được lưu và tính vào ngân sách. Giới hạn API có thể kết thúc phiên sớm và giữ incumbent.

**Kết quả cuối do Python tính từ dự đoán của model ML, không lấy điểm do LLM viết.** Chọn bằng CV trước khi xem test; lỗi refit/test được ghi lại, không chọn model khác dựa vào điểm test. Audit được chạy trong luồng benchmark tuần 6 và có thể chạy độc lập; không phải mọi lệnh in kết quả đều tự audit toàn bộ phiên.

Các kiểm tra xác nhận cấu hình và số liệu. Chất lượng giả thuyết/lời giải thích được đánh giá riêng bằng [rubric reasoning](REASONING_RUBRIC.md); số liệu đúng không tự bảo đảm suy luận đúng.

## 7. Năm phương pháp chạy như thế nào?

**Năm phương pháp là năm chiến lược chọn cấu hình; tám model ML là các lựa chọn mà mỗi chiến lược được quyền thử.** Mỗi phương pháp chạy một phiên độc lập với lịch sử và incumbent riêng.

| Phương pháp | Cách đề xuất bước tiếp theo | Dùng kết quả trước? | Gọi LLM? |
| --- | --- | --- | --- |
| Random Search | Lấy mẫu model, tham số và preprocessing trong registry theo seed | Không dùng điểm để định hướng lấy mẫu; cấu hình trùng vẫn bị chặn | Không |
| Optuna TPE | Thư viện Optuna đề xuất từ lịch sử cấu hình–điểm CV; cấu hình hiện hành có năm trial khởi tạo, gồm LR đầu | Dùng CV macro-F1 làm objective, ghi trial lỗi khi thất bại | Không |
| Baseline theo luật | Luật Python dựa trên gap train/CV, recall hai lớp, lỗi và đình trệ để điều chỉnh/đổi model | Có, theo luật cố định | Không |
| LLM có feedback | Nhận context đầy đủ và đề xuất cấu hình cùng giả thuyết/kế hoạch | Có score, chẩn đoán và kết quả các giả thuyết trước | Có |
| LLM không feedback | Nhận đặc điểm dataset, ngân sách và cấu hình đã thử | Không nhận score/chẩn đoán/outcome ML | Có |

Cả năm cùng LR khởi tạo, registry, dữ liệu/split/folds, runner, metric, timeout và ngân sách tương ứng. Chúng không chia sẻ kết quả tìm kiếm cho nhau. Ba phương pháp đầu tạo cấu hình trực tiếp bằng Python; hai phương pháp LLM phải qua thêm lớp parse và kiểm chứng phản hồi API. Tất cả cấu hình đều qua validator chung.

- **Đã chạy tuần 6:** một dataset × một seed × năm phương pháp × sáu lượt = **30 lượt ML**. [Bảng kết quả](../artifacts/week6/pilot_v1/summary.csv).
- **Benchmark chính dự kiến:** ba dataset × ba seed × năm phương pháp × 20 lượt = **900 lượt ngân sách**; lỗi có thể làm số ML thực sự chạy ít hơn. [Cấu hình benchmark](../configs/benchmark.json).

## 8. Kết luận tiến độ

Đã hoàn thiện và chạy kiểm chứng các thành phần tuần 4–6: vòng lặp Agent, quản lý context, kiểm chứng bằng chứng, resume, năm phương pháp và refit/test. Hệ thống lưu đủ đầu vào, quyết định và kết quả để đánh giá. Bước tiếp theo là hoàn tất kiểm tra tối ưu chi phí, chốt phiên bản rồi benchmark trên Adult, Credit Default, Spambase với ba seed; sau đó phân tích hiệu năng và chất lượng kế hoạch.
