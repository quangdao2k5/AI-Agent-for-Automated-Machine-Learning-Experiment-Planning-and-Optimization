# Memory, kiểm chứng bằng chứng và tiếp tục phiên

**Cập nhật:** 16/10/2026. Triển khai tuần 5; lịch sử tuần 4 vẫn được giữ nguyên trong artifact riêng.

## Agent nhớ những gì?

`memory.json` là bản tổng hợp do Python tạo từ kết quả thật và nhật ký quyết định, không phải bản tóm tắt tự do do LLM viết:

- Cấu hình tốt nhất và chẩn đoán của nó; ba lượt gần nhất, kể cả lỗi/timeout.
- Điểm train/CV, std, từng fold, confusion matrix, thời gian; dữ liệu thống kê chỉ từ phần phát triển.
- Các cấu hình đã thử, các model chưa thử, số lượt còn lại.
- Ba giả thuyết/kỳ vọng/kế hoạch gần nhất kèm outcome, các đề xuất bị từ chối và số cấu hình trùng.
- `latest_review`: lượt cuối tăng điểm so với incumbent trước đó, không tăng, hoặc thất bại. Chênh lệch điểm là quan sát, không chứng minh nguyên nhân.

Memory giới hạn **24.000 ký tự JSON gọn**, toàn bộ nội dung messages giới hạn **40.000 ký tự** trước khi gọi API. Đây là giới hạn ký tự, không phải token; token thực tế được ghi từ API. Khi dài, bỏ các cấu hình cũ nhất rồi giả thuyết cũ nhất trong phần gửi LLM, ghi rõ số mục lược bỏ; giữ nguyên log gốc và chẩn đoán best/latest. Nếu phần cốt lõi vẫn quá dài, từ chối gọi API. Validator luôn kiểm tra trùng trên **toàn bộ** cấu hình đã chạy, kể cả phần không gửi lại LLM.

## Số liệu nào được kiểm tra?

Mỗi quyết định tuần 5 có thêm hai trường bắt buộc:

```json
{
  "evidence": [
    {"experiment_id": "ID_CO_TRONG_MEMORY", "metric": "mean_cv_macro_f1", "value": 0.9738}
  ],
  "reflection": {
    "last_experiment_id": "ID_LUOT_CUOI",
    "result_vs_incumbent": "not_improved",
    "plan_update": "Giải thích phản hồi làm thay đổi kế hoạch tiếp theo thế nào."
  }
}
```

Ví dụ trên chỉ minh họa định dạng. Schema `week5-v2` được ràng buộc lại cho từng request: ID và metric chỉ được chọn từ catalogue của memory hiện tại, số claim 1–6, ID lượt cuối và kết quả so sánh bị giới hạn đúng giá trị thật. Schema cụ thể và SHA-256 được lưu cùng quyết định; `response_schema.json` ở cấp session là template. Validator tiếp tục đối chiếu giá trị vì đúng schema không đồng nghĩa đúng số liệu.

`evidence_ids` phải khớp tập experiment được viện dẫn trong 1–6 claim, thuộc chẩn đoán LLM thực sự nhận. Tên metric phải khớp catalogue; giá trị được đối chiếu với số liệu gốc, sai số tối đa 0,000051 cho giá trị thập phân để chấp nhận làm tròn bốn chữ số. Confusion counts phải khớp tuyệt đối. Không nhận boolean, NaN, metric/fold không có thật. Không chấp nhận điểm bịa dù experiment ID hợp lệ.

Catalogue gồm các giá trị tổng hợp, `train_cv_gap`, `cv_scores.macro_f1.fold_1`, `train_scores.macro_f1.fold_1` (và metric/fold khác thực sự có), `confusion.fold_1.tn/fp/fn/tp`. Ma trận có hàng là nhãn thật `[0,1]`, cột là nhãn dự đoán `[0,1]`; FN là thật 1, dự đoán 0. Không suy diễn ý nghĩa lâm sàng từ số 0/1.

`reflection` phải chỉ đúng lượt cuối và đúng so sánh với best trước lượt đó. Agent phải viết cách cập nhật kế hoạch, nhưng Python **không tự chứng minh tính đúng của giả thuyết hoặc toàn bộ văn xuôi**. Quan sát định tính, diễn giải nguyên nhân và kỳ vọng tiếp theo vẫn cần phân tích. Điểm không tăng không đồng nghĩa chắc chắn giả thuyết khoa học sai.

## Cách dừng và chạy tiếp

Chạy phiên mới với ngân sách tổng 20, chủ động dừng ở lượt 8:

```bash
.venv/bin/python scripts/run_agent_pilot.py --dataset breast_cancer --seed 42 --budget 20 --run-id demo_week5 --output-dir artifacts/week5/demo_week5 --pause-after 8
```

Mở process mới, giữ nguyên thiết lập và đường dẫn, bỏ `--pause-after`:

```bash
.venv/bin/python scripts/run_agent_pilot.py --dataset breast_cancer --seed 42 --budget 20 --run-id demo_week5 --output-dir artifacts/week5/demo_week5 --resume
```

Budget 20 là tổng toàn phiên, không phải thêm 20 lượt sau resume. Không khởi tạo lại LR, không chạy lại kết quả đã commit, không xóa lượt lỗi hoặc reset số lần sửa đề xuất. API usage và quyết định được nạp tiếp từ log.

Hệ thống so sánh dataset/split/registry/source hash, phiên bản thư viện/Python, prompt/schema/model/API settings, seed, timeout và budget trước khi tiếp tục. Đổi thiết kế sau feedback của thầy thì tạo phiên mới; không nối kết quả khác phiên bản thành một benchmark. Phiên đã hoàn tất bị từ chối resume.

`checkpoint.json` lưu lượt đang làm, số đề xuất đã thử và cấu hình đã chấp nhận trước khi chạy ML. `results.jsonl` lưu bằng atomic replacement để tránh một dòng JSON bị ghi dở. Resume đối chiếu kết quả đã lưu với audit và phục hồi bước observe bị ngắt. Session dùng file lock để chặn hai process cùng ghi; triển khai lock dùng `fcntl`, phù hợp macOS/Linux.

Sau rà soát trước tuần 6, resume kiểm tra cấu hình checkpoint/kết quả với cả `proposed_config` và JSON quyết định gốc, có bổ sung registry defaults, trước khi ghi lại audit. Lượt đầu phải đúng cấu hình khởi tạo chung; các lượt ML tiếp theo phải có quyết định LLM tương ứng. Nếu ghi kết quả xuống đĩa thất bại, lượt đó chưa được tính là đã commit. Thay đổi mã lần này làm đổi source hash: phiên dở của mã cũ cần đúng phiên bản cũ để resume, không bỏ qua kiểm tra hash.

Sau hard kill, một worker chưa commit có thể phải chạy lại **cùng experiment ID**; không bảo đảm chỉ fit đúng một lần. Request API đang bay có thể đã bị tính phí mà chưa kịp lưu response: ghi trạng thái usage không biết, không coi token đã ghi là hóa đơn đầy đủ. Có thể tiếp tục các trạng thái `paused`, `interrupted`, hoặc `running` khi process cũ đã kết thúc và lock đã được nhả. Từ tuần 6, `run_benchmark.py` dùng `ReplayProposer` để phục hồi Random Search/Optuna/rule-based bằng journal JSON và replay RNG/ask/tell. Script baseline cũ gọi trực tiếp proposer vẫn từ chối resume; không âm thầm reset. Xem [thiết kế tuần 6](WEEK6_DESIGN.md).

## Kiểm tra lại phiên offline

```bash
.venv/bin/python scripts/audit_agent_session.py --session-dir artifacts/week5/demo_week5/sessions/breast_cancer/llm_agent/seed_42/demo_week5 --output artifacts/week5/demo_week5/audit.json
```

Script gọi module `src/audit.py`, đối chiếu claim và memory với `results.jsonl`, kiểm tra cấu hình, ID, chống trùng, budget, token và trạng thái memory cuối. Best ID và so sánh với incumbent được tính lại từ lịch sử trước lượt đó; kiểm tra vẫn hoạt động với `python -O`. Đây là kiểm tra tính nhất quán giữa các log, không phải xác thực log chống sửa đồng bộ hay chứng minh đúng toàn bộ diễn giải tự do. Lệnh không gọi API. Artifact cũ tuần 4 dùng schema khác; giữ để truy vết, không áp dụng audit tuần 5 hoặc resume bằng prompt mới vào phiên cũ.
