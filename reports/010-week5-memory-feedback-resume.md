# 010 — Hoàn thành memory, feedback và tiếp tục phiên tuần 5

**Ngày:** 2026-10-16  
**Liên quan roadmap:** tuần 5 — memory, kiểm chứng căn cứ, phục hồi phiên và pilot 20 lượt  
**Trạng thái:** hoàn thành phạm vi tuần 5; chưa triển khai baseline theo luật/ablation và benchmark của tuần 6–7.

## Kết quả chính

Bản hiện hành `week5-v2` chạy **20/20 thực nghiệm ML thành công trên phần phát triển Breast Cancer, seed 42**. Chủ động dừng ở lượt 8, mở process mới và chạy tiếp đến 20; tám kết quả đầu được giữ nguyên từng byte, không khởi tạo lại LR hoặc reset ngân sách. **164 kiểm thử đạt**; 51 claim số liệu trong các quyết định đã thực thi khớp log gốc.

Best CV macro-F1 **0,97376294** vẫn thuộc LR khởi tạo. Hệ thống đã vận hành và truy vết được; pilot này **chưa cho thấy hiệu quả tối ưu tốt hơn cấu hình ban đầu**. Không dùng test score hoặc dataset benchmark để chỉnh prompt. Bản ngắn nộp giảng viên: [báo cáo tuần 5](weekly/WEEK_05.md).

## Công việc và quyết định

### 1. Memory có cấu trúc, không gửi lại toàn bộ lịch sử vô hạn

[Memory builder](../src/llm/memory.py) tổng hợp dữ liệu xác định từ log: best, ba experiment gần nhất, điểm train/CV, độ dao động, điểm từng fold, confusion matrix, thời gian, lỗi, cấu hình đã thử, model chưa thử và ngân sách. Ba giả thuyết/kỳ vọng/kế hoạch gần nhất được ghép với outcome thực tế. Python tạo `latest_review` để phân biệt lượt vừa rồi cải thiện best trước đó, không cải thiện hoặc thất bại.

Giới hạn memory là **24.000 ký tự JSON gọn**, toàn bộ messages tối đa **40.000 ký tự**, không phải số token. Khi dài, lược các cấu hình cũ và giả thuyết cũ khỏi phần gửi LLM, ghi rõ số mục lược; giữ nguyên log đầy đủ. Chống trùng vẫn kiểm tra mọi cấu hình đã thực thi. Nếu phần cốt lõi vẫn quá dài, dừng trước khi gọi API. Không đưa thống kê holdout hoặc các dòng dữ liệu thô vào memory.

### 2. Kiểm tra số liệu và buộc đối chiếu feedback

Mỗi đề xuất có `evidence`: experiment ID, tên metric và giá trị; `reflection`: ID lượt cuối, so sánh với incumbent trước đó và cách cập nhật kế hoạch. Mỗi ID được viện dẫn phải có claim được kiểm tra. Giá trị thập phân chấp nhận sai số 0,000051 để cho phép làm tròn bốn chữ số; confusion counts phải khớp tuyệt đối. Không nhận boolean/NaN, metric hoặc fold không có thật.

Schema được ràng buộc **theo từng request**: ID/metric chỉ lấy từ catalogue memory đang gửi, số claim 1–6, phần đối chiếu lượt cuối chỉ được chọn đúng ID và trạng thái thật. Schema cụ thể cùng SHA-256 được lưu trong decision; `response_schema.json` cấp session là template. Registry/validator tiếp tục kiểm tra cấu hình đủ 8 model, miền giá trị, tương thích và trùng trước khi chạy. Không thay search space của baseline.

Quy tắc schema dựa trên [OpenAI Docs về Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs#supported-schemas): dùng object bắt buộc đủ trường, nested `anyOf`, enum và giới hạn array. Kiểm tra giá trị vẫn nằm ở Python; đúng schema không bảo đảm đúng số liệu hoặc đúng giả thuyết.

### 3. Tiếp tục phiên với cùng hợp đồng thực nghiệm

[Session runner](../src/session.py) thêm `resume`, checkpoint trước lời gọi bên ngoài và trước khi chạy ML, file lock chống hai process cùng ghi. [Storage](../src/storage.py) lưu kết quả bằng atomic replacement để tránh một dòng JSONL bị ghi dở. Resume nạp log, kết quả và token; khôi phục bước observe nếu kết quả đã commit nhưng audit chưa cập nhật. Số lần thử đề xuất của lượt đang dở được giữ, không quay lại ba lần mới vô hạn.

Chỉ tiếp tục khi code/data/split/registry hash, dependency/Python, prompt/schema/model/API settings, seed, budget và timeout khớp. Phiên đã hoàn tất hoặc khác hợp đồng bị từ chối. Khi sửa thiết kế theo feedback của thầy, tạo phiên mới để giữ kết quả cũ có ý nghĩa. Resume cho Random Search/Optuna chưa được mở vì cần phục hồi trạng thái riêng; hệ thống từ chối thay vì âm thầm reset.

### 4. Lỗi thực tế dẫn đến sửa thiết kế

Pilot đầu `week5-v1` kết thúc đủ 20 slot nhưng chỉ **17 lượt chạy ML thành công**, ba slot hết retry ở giai đoạn đề xuất. Có 15 đầu ra bằng chứng không hợp lệ và một cấu hình trùng. Ví dụ LLM gửi metric `confusion_matrix` kèm một số, trong khi catalogue chỉ có từng phần tử `confusion.fold_1.fn`, ...; các lần khác vượt giới hạn claim hoặc chỉ sai ID lượt cuối. Runtime chặn được, nhưng schema ban đầu chưa diễn đạt hết các giới hạn đó.

Sau sửa sang schema động `week5-v2`, chạy **phiên mới**, giữ nguyên pilot đầu để truy vết. Bản sau sửa không có đầu ra sai cấu trúc bằng chứng trong phiên đo; có một cấu hình trùng bị chặn và sửa thành công. Không nối hai phiên khác phiên bản thành một benchmark hoặc chỉ giữ phiên có điểm cao hơn.

## Đầu ra

- [Hướng dẫn memory/resume](../docs/MEMORY_AND_RESUME.md), [thiết kế hiện hành](../docs/AGENT_DESIGN.md), [CLI Agent](../scripts/run_agent_pilot.py).
- [Memory và kiểm chứng claim](../src/llm/memory.py), [schema/parser](../src/llm/parsing.py), [Agent proposer](../src/proposers/llm_agent.py).
- [Tổng hợp pilot chính](../artifacts/week5/pilot_20261016/pilot_results.json), [đồ thị best-so-far](../artifacts/week5/pilot_20261016/best_so_far.png).
- Phiên chính: [manifest](../artifacts/week5/pilot_20261016/sessions/breast_cancer/llm_agent/seed_42/week5_20261016/session.json), [kết quả](../artifacts/week5/pilot_20261016/sessions/breast_cancer/llm_agent/seed_42/week5_20261016/results.jsonl), [quyết định](../artifacts/week5/pilot_20261016/sessions/breast_cancer/llm_agent/seed_42/week5_20261016/decisions.jsonl), [memory cuối](../artifacts/week5/pilot_20261016/sessions/breast_cancer/llm_agent/seed_42/week5_20261016/memory.json).
- [Audit phiên chính](../artifacts/week5/final_pilot_audit.json), [audit tại lượt 8](../artifacts/week5/v2_paused_audit.json), [snapshot trước resume](../artifacts/week5/v2_resume_snapshot.json), [nghiệm thu tổng hợp](../artifacts/week5/verification.json).
- [Audit pilot đầu](../artifacts/week5/initial_pilot_audit.json), [nhận xét reasoning](../artifacts/week5/reasoning_review.json), [log 164 test](../artifacts/week5/tests.log), [test memory/resume](../tests/test_week5_memory_resume.py).
- [Script audit offline](../scripts/audit_agent_session.py) đối chiếu memory/claim với result gốc, không gọi thêm API.

## Kiểm tra và bằng chứng

### Kiểm thử

```bash
.venv/bin/python -m unittest discover -s tests -v
```

**164/164 tests đạt trong 23,645 giây**, gồm các nhánh sai số liệu, metric/fold không có thật, confusion matrix, reflection sai, đầu vào quá dài, schema động, khóa phiên, thay đổi hợp đồng, log hỏng và resume. Các ca ngắt chủ động kiểm tra: request API đang dở; cấu hình đã chấp nhận nhưng ML chưa chạy; kết quả đã lưu nhưng observe chưa chạy; không reset retry hoặc token. LLM giả lập dùng cho kiểm thử lỗi, không được trình bày như API thật.

### Chạy API thật và kiểm tra resume

Hai lệnh tương ứng hai process riêng; khi tái lập, đổi run ID/output directory sang tên mới:

```bash
.venv/bin/python scripts/run_agent_pilot.py --dataset breast_cancer --seed 42 --budget 20 --run-id demo_week5 --output-dir artifacts/week5/demo_week5 --pause-after 8
.venv/bin/python scripts/run_agent_pilot.py --dataset breast_cancer --seed 42 --budget 20 --run-id demo_week5 --output-dir artifacts/week5/demo_week5 --resume
```

Đã đối chiếu hash của đúng byte prefix tám kết quả trước resume với file cuối, các ID, tổng token, memory cuối và source hash hiện hành. Budget 20 là tổng toàn phiên; lượt đầu LR cố định tính một slot, 19 slot tiếp theo do LLM chọn.

| Chỉ số thực tế | Pilot chính `week5-v2` |
| --- | --- |
| Dữ liệu/folds | Development 455 dòng × 30 feature, 3-fold CV, seed 42 |
| ML thành công / budget | 20/20 |
| Model yêu cầu / trả về | `gpt-4o-mini` / `gpt-4o-mini-2024-07-18` |
| API responses | 20: 19 đề xuất thực thi + 1 cấu hình trùng bị từ chối |
| Claim trong quyết định thực thi được đối chiếu | 51 |
| API lỗi / slot hết retry | 0 / 0 |
| Model được chọn thực tế / cho phép | 7 / 8; không bắt buộc thử đủ mọi model |
| Token input / output | 148.693 / 9.488 |
| Cached input | 20.864, đã nằm trong token input |
| Tổng token | 158.181 |
| Tổng độ trễ API / thời gian chạy hai đoạn | 95,158 / 124,575 giây |
| Best CV macro-F1 | 0,97376294, LR khởi tạo |

Thời gian hai đoạn là thời gian chạy cộng dồn, không tính khoảng dừng giữa hai process. Không suy ra hiệu năng phần cứng hoặc so sánh tốc độ từ số này.

Pilot đầu dùng 32 API responses, 216.200 token, best CV **0,97646982** từ SVC nhưng ba slot đề xuất lỗi. Lần khởi động pilot đầu gặp ba lỗi kết nối sandbox; sau cấp quyền mạng, resume được và giữ lịch sử. Tổng **hai pilot phát triển có 52 responses, 374.381 token được trả usage**, cộng ba lần lỗi kết nối không có usage trả về. `cost_usd=null`; đây không phải hóa đơn đầy đủ hoặc phép so sánh hai chiến lược đã đóng băng.

### Ví dụ để đọc hiểu quá trình quyết định

- **Chỉnh tham số và nhận phản hồi:** lượt 2 đổi LR từ `C=1` sang `C=0.1`, CV giảm từ **0,973763 xuống 0,964005**. Ở lượt 3, reflection nhận `not_improved` và đổi sang `C=10`; kết quả **0,960168**, tiếp tục thấp hơn incumbent. Có cập nhật sau outcome nhưng không vì thế kết luận chiến lược tốt.
- **Đổi họ model:** sau LR chưa cải thiện, lượt 11 chuyển Decision Tree (**0,923812**); lượt 12 nhận kết quả không đạt kỳ vọng và chuyển Random Forest (**0,940760**); lượt 13 chuyển Extra Trees (**0,945022**). Các hướng đổi model là giả thuyết để thử, không phải cải thiện đã được bảo đảm. Các lượt sau còn thử HistGradientBoosting, SVC và KNN.
- **Giới hạn reasoning có thật:** trước lượt 3, LLM diễn giải `C=0.1` là regularization yếu hơn và có thể gây overfit. Đối chiếu docstring `LogisticRegression` của scikit-learn đang cài: `C` là nghịch đảo cường độ regularization, nên giảm `C` làm regularization mạnh hơn. Các claim điểm số đã đúng nhưng diễn giải này sai; số liệu về gap cũng không đủ chứng minh nguyên nhân. Ghi riêng trong [reasoning review](../artifacts/week5/reasoning_review.json).

## Hạn chế và việc chưa làm

- Chỉ một dataset phát triển, một seed; chưa có benchmark chính, ablation hoặc final test. Không lấy điểm tốt của pilot đầu thay cho kết quả bản hiện hành; không kết luận bản sửa làm reasoning tốt hơn từ hai chuỗi API không tất định.
- Validator xác nhận claim có cấu trúc và so sánh score của lượt cuối; chưa tự xác nhận toàn bộ văn xuôi, kiến thức ML hoặc quy kết nguyên nhân. Việc LLM điền đúng reflection chưa chứng minh nó cập nhật giả thuyết một cách hữu ích.
- Agent vẫn dành nhiều lượt tinh chỉnh LR gần nhau và có giải thích sai về regularization. Tính đúng của căn cứ, khả năng khám phá/khai thác và cách phản ứng khi kỳ vọng thất bại phải được chấm riêng bằng rubric.
- Hard kill trước commit có thể cần chạy lại ML với cùng experiment ID. Request API đang dở có usage không biết; ghi rõ thay vì suy ra không mất phí. Không cam kết thực thi bên ngoài đúng một lần. File lock dùng `fcntl` trên macOS/Linux.
- Resume yêu cầu cùng hợp đồng và hiện dành cho LLM Agent. Chưa có resume trạng thái Random Search/Optuna, giao diện hoặc benchmark automation của tuần 6–9.

## Bước tiếp theo

1. Đối chiếu góp ý của giảng viên với các ví dụ cụ thể; sửa prompt/tri thức hành động nếu cần, lưu phiên bản mới, không sửa lịch sử kết quả cũ.
2. Tuần 6: làm baseline theo luật và ablation không feedback; chốt rubric về bằng chứng, kiến thức ML, cập nhật giả thuyết, hành động và quy kết nguyên nhân.
3. Chạy kiểm tra công bằng chung, hoàn thiện script benchmark rồi đóng băng code/prompt/search space/giao thức trước benchmark chính.
