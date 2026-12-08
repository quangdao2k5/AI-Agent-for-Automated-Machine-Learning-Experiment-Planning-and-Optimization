# 009 — Hoàn thành Agent phiên bản đầu tuần 4

**Ngày:** 2026-10-11  
**Liên quan roadmap:** tuần 4 — tích hợp LLM và vòng lặp 10 experiment  
**Trạng thái:** hoàn thành phạm vi tuần 4; memory/resume và kiểm tra số liệu trong reasoning tiếp tục ở tuần 5.

## Kết quả chính

Agent đã chạy **10/10 thực nghiệm thành công trên phần phát triển Breast Cancer, seed 42**, không sửa cấu hình hoặc mã thủ công giữa phiên. Lượt đầu là Logistic Regression cố định dùng chung với baseline; **9 lượt tiếp theo do OpenAI đề xuất**. Model yêu cầu `gpt-4o-mini`, model trả về `gpt-4o-mini-2024-07-18`.

CV macro-F1 tốt nhất **0,97376294** vẫn thuộc cấu hình LR ban đầu; không đề xuất nào trong pilot cải thiện điểm này. Đây là nghiệm thu khả năng vận hành và truy vết, chưa chứng minh chất lượng lập kế hoạch hoặc ưu thế so với baseline. Không tính test score. Báo cáo ngắn gửi giảng viên: [tuần 4](weekly/WEEK_04.md).

## Công việc và quyết định

- Hoàn thiện [API client](../src/llm/client.py): cấu hình từ môi trường/.env, timeout, retry hữu hạn, xử lý từ chối/đầu ra bị cắt, ghi token/model/độ trễ. Không lưu key, header hoặc nội dung exception API. SDK không tự retry để tránh nhân số lần gọi ngoài kiểm soát.
- Xây [schema/parser](../src/llm/parsing.py) và [prompt](../src/llm/prompts.py): quan sát, giả thuyết, hành động, lý do, kỳ vọng, kế hoạch có điều kiện và ID bằng chứng. Schema cấu hình được sinh từ registry đủ 8 model; dataset, seed và experiment ID do hệ thống gắn.
- Nối [LLMAgentProposer](../src/proposers/llm_agent.py) với [session runner chung](../src/session.py). Mỗi bước nhận feedback thật rồi mới chọn bước kế tiếp; đầu vào chứa thống kê development-only, cấu hình/metrics đã chạy, chẩn đoán gần nhất và ba quyết định đã thực thi gần nhất kèm outcome.
- Parser kiểm tra trường bắt buộc và ID bằng chứng tồn tại; validator kiểm tra miền/tổ hợp tham số. Kiểm tra trùng cấu hình trước khi chạy. Sai đầu ra/cấu hình được phản hồi tối đa 3 đề xuất cho mỗi lượt; hết hạn tiêu thụ một slot lỗi theo quy tắc session hiện hành.
- Lỗi API tạm thời thử tối đa 3 lần mỗi đề xuất, backoff 1 rồi 2 giây; lỗi xác thực/hết quota hoặc hết retry làm phiên dừng và giữ audit. Không tự thay bằng baseline để che lỗi.
- Giữ Chat Completions + Structured Outputs và model đã cấu hình trong repo. Theo [tài liệu Structured Outputs chính thức](https://developers.openai.com/api/docs/guides/structured-outputs), JSON schema giúp kiểm soát cấu trúc; vẫn cần xử lý refusal và kiểm tra ngữ nghĩa phía ứng dụng. [Trang model](https://developers.openai.com/api/docs/models/gpt-4o-mini) xác nhận hỗ trợ Structured Outputs. Không nâng cấp model ngoài phạm vi nghiệm thu.

## Đầu ra

- CLI: [run_agent_pilot.py](../scripts/run_agent_pilot.py), cấu hình mẫu [.env.example](../.env.example), hướng dẫn [README](../README.md).
- [Tổng hợp pilot thật](../artifacts/week4/pilot_20261011_live/pilot_results.json), [đồ thị best-so-far](../artifacts/week4/pilot_20261011_live/best_so_far.png).
- Phiên chính: [`session.json`](../artifacts/week4/pilot_20261011_live/sessions/breast_cancer/llm_agent/seed_42/week4_20261011_live/session.json), [`results.jsonl`](../artifacts/week4/pilot_20261011_live/sessions/breast_cancer/llm_agent/seed_42/week4_20261011_live/results.jsonl), [`decisions.jsonl`](../artifacts/week4/pilot_20261011_live/sessions/breast_cancer/llm_agent/seed_42/week4_20261011_live/decisions.jsonl).
- Audit API: [`api_calls.jsonl`](../artifacts/week4/pilot_20261011_live/sessions/breast_cancer/llm_agent/seed_42/week4_20261011_live/api_calls.jsonl), [`api_usage.json`](../artifacts/week4/pilot_20261011_live/sessions/breast_cancer/llm_agent/seed_42/week4_20261011_live/api_usage.json). Cùng thư mục có prompt, schema và thống kê đầu vào.
- [Bằng chứng nghiệm thu](../artifacts/week4/verification.json), [log kiểm thử](../artifacts/week4/tests.log), [kiểm thử hồi quy tuần 4](../tests/test_week4_agent.py).

## Kiểm tra và bằng chứng

### Kiểm thử mã nguồn

```bash
.venv/bin/python -m unittest discover -s tests -v
```

**143 tests đạt trong 21,424 giây**. Trong đó có luồng runner thật dùng LLM giả lập để chủ động kiểm tra JSON lỗi, cấu hình trùng và sửa đề xuất; kiểm tra SDK transport giả lập cho timeout/retry, refusal, truncation, xác thực/quota và tránh lộ key trong lỗi. Các test giả lập không thay thế pilot API thật bên dưới.

### Pilot API thật

```bash
.venv/bin/python scripts/run_agent_pilot.py --dataset breast_cancer --seed 42 --budget 10 --run-id week4_20261011_live --output-dir artifacts/week4/pilot_20261011_live
```

Để chạy lại, đổi run ID/output directory sang đường dẫn mới. API có thể cho chuỗi đề xuất khác dù cùng seed ML; manifest lưu model, temperature, prompt/schema hash, source/data/split hash và phiên bản thư viện để truy vết.

| Chỉ số đo thực tế | Giá trị |
| --- | --- |
| Dữ liệu gửi thống kê cho Agent | 455 dòng phát triển, 30 feature; không gửi thống kê holdout |
| Phân loại thành công | 10/10 experiment, 3-fold CV |
| Cấu hình đầu cố định / LLM chọn | 1 / 9 |
| API response / lỗi API trong phiên chính | 9 / 0 |
| Token input / output | 40.554 / 3.401 |
| Token input được cache | 17.408, nằm trong tổng input |
| Tổng token | 43.955 |
| Tổng độ trễ API | 33,602 giây |
| Thời gian toàn phiên | 47,738 giây |
| Model được chọn thực tế | Logistic Regression và Random Forest; action space vẫn đủ 8 model |
| Best CV macro-F1 | 0,97376294, LR ở lượt 1 |

Đã đối chiếu 10 cặp decision–outcome theo experiment ID, 9 tập ID bằng chứng với lịch sử trước đó, tổng token với từng API response và prompt hash với manifest. Đây là kiểm tra liên kết và cấu trúc, chưa tự kiểm chứng toàn bộ con số viết trong lời giải thích. Đã quét key/token cấu hình local trên mã, báo cáo và artifact dạng văn bản, không phát hiện giá trị bí mật.

Lần thử đầu trong sandbox dừng sau LR vì `APIConnectionError`; giữ [manifest phiên gián đoạn](../artifacts/week4/pilot_20261011/sessions/breast_cancer/llm_agent/seed_42/week4_20261011/session.json). Chạy lại với quyền mạng đã được cho phép tạo phiên mới hoàn chỉnh; không gộp hai phiên hoặc xem lần bị ngắt là pilot thành công.

### Đọc một chuỗi quyết định thực tế

1. Lượt 1: LR `C=1`, không class weight, CV-F1 **0,973763**. Agent quan sát false negatives và đề xuất `class_weight=balanced`, kỳ vọng tăng recall lớp thiểu số.
2. Lượt 2: cấu hình đó đạt **0,955486**, thấp hơn ban đầu. Agent chuyển sang chỉnh `C`; lượt 3 `C=0.1` đạt **0,964005**, vẫn chưa vượt lượt 1. Đồng thời bỏ class weight, nên không thể quy toàn bộ thay đổi điểm cho riêng `C`.
3. Lượt 5: đổi sang Random Forest đạt **0,942855**. Những lượt sau tiếp tục chỉnh độ phức tạp RF; lượt 10 đạt **0,926357**. Agent có nhận outcome nhưng chuỗi này chưa cho thấy sử dụng feedback hiệu quả để vượt cấu hình tốt nhất.

Các kỳ vọng về giảm false negatives/tăng F1 là giả thuyết của LLM, không phải kết luận hệ thống đã xác nhận. Pilot không ép thử cả 8 model; số model được chọn ít là điều cần phân tích về khám phá/khai thác, không phải lỗi registry.

## Hạn chế và việc chưa làm

- Chỉ một dataset phát triển và một seed; chưa chạy benchmark chính, final test, ablation hoặc so sánh thống kê với baseline.
- Kiểm tra ID bằng chứng đã có; kiểm tra mọi con số reasoning khớp log và đánh giá độ hợp lý của giả thuyết cần tiếp tục. Structured Outputs không bảo đảm reasoning đúng hoặc điểm số tăng.
- Đã có lịch sử và nhật ký bền vững cho phiên đang chạy; chưa hỗ trợ resume sau khởi động lại hoặc tổng hợp memory dài hạn. Đây là phạm vi tuần 5.
- Đã ghi token, cached input, model và latency để tính chi phí; `cost_usd=null`, chưa áp giá theo ngày hoặc xem như hóa đơn thực tế. Số đo thời gian chỉ mô tả pilot này.
- Nhánh sai cấu trúc/trùng cấu hình được kiểm tra bằng fixture chủ động; trong phiên API thật này không phát sinh đề xuất bị từ chối. Không trình bày lỗi giả lập như sự cố LLM thật.

## Bước tiếp theo

1. Tổng hợp memory có cấu trúc: cấu hình tốt nhất, giả thuyết đã thử, outcome, lỗi và ngân sách; hỗ trợ tiếp tục phiên.
2. Đối chiếu metric trong căn cứ với log, làm rõ thay đổi nhiều thành phần và yêu cầu Agent cập nhật giả thuyết khi kết quả phản bác kỳ vọng.
3. Chạy phiên development 20 lượt, kiểm tra resume và phân tích ví dụ kế hoạch được cập nhật; giữ benchmark chính theo roadmap tuần 7.
