# AI Agent tối ưu thực nghiệm Machine Learning

ML Studio giúp người dùng chọn mô hình phân loại cho dữ liệu bảng và xem vì sao hệ thống thử cấu hình tiếp theo. Người dùng tải CSV, chọn chỉ số và yêu cầu tìm điểm cao nhất hoặc đạt một ngưỡng. Trang kết quả cho xem cấu hình đã chạy, số đo mà GPT được xem, đề xuất của GPT, quyết định do Python thực hiện và điểm trên tập kiểm tra giữ riêng.

## Chạy ML Studio trên máy

Dùng Python 3.11 và uv. Chạy hai lệnh sau tại thư mục gốc.

```sh
uv sync --project web/studio --frozen
web/studio/.venv/bin/python -m scripts.studio_web
```

Mở [ML Studio](http://127.0.0.1:8765). Điền `OPENAI_API_KEY` vào `.env` trên máy để dùng GPT. Studio lấy model từ cấu hình của dự án. Thư viện tiktoken dùng để tính ngân sách trước mỗi request và cần tải bộ từ vựng ở lần dùng đầu. Phiên chạy và tệp tải lên được lưu trong `results/studio/`. [Cấu hình môi trường](.env.example) · [Hướng dẫn và hai phiên đã kiểm tra](reports/073-interactive-ml-studio.md)

CSV cần có một cột nhãn hai lớp và các đặc trưng số, tối đa 12 MiB. Người dùng chọn lớp dương, một trong bốn chỉ số Macro-F1, Recall, Precision, Accuracy và có thể thêm điều kiện cho chỉ số thứ hai. Mỗi phiên thử tối đa 24 cấu hình, tính cả Logistic Regression ban đầu. Ở phiên đủ lượt, GPT đề xuất hướng sau lượt 8, sau lượt 16 và chọn ngưỡng phân loại ở cuối phiên. Để xem một phiên đã chạy, mở [bản xem lại Maternal](artifacts/session_replay/maternal_42.html).

**Trạng thái mục tiêu chính.** Studio chạy được và lưu được bằng chứng cho từng quyết định. Phiên bản đang dùng **chưa đạt yêu cầu cải thiện điểm test bằng feedback**. Trong phép so sánh chung quy tắc chọn ngưỡng, chênh lệch có feedback trừ ẩn feedback là −0,00535 macro-F1. Chỉ cập nhật kết luận này khi một phiên bản đã khóa vượt tiêu chí trên dữ liệu xác nhận độc lập. [Bảng test 079](reports/079-five-methods-studio-holdout.md) · [Thử chọn cấu hình trực tiếp](reports/080-direct-feedback-development.md) · [Thử sửa tám lượt cuối và kết quả](reports/081-matched-feedback-plan-revision.md)

## Kết quả nào trả lời câu hỏi nào?

| Câu hỏi | Bằng chứng nên mở |
| --- | --- |
| Một phiên được dùng tối đa bao nhiêu tiền? | Sáu trần cho từng loại yêu cầu, từ 0,011 đến 0,066 USD/phiên. Web dùng chung các trần này cho bốn chỉ số. [Hiệu chỉnh và kiểm chứng trên macro-F1](reports/058-six-group-cap-validation-results.md) |
| Vì sao dùng GPT-5 mini? | Ba LLM được chấm trên cùng bộ phát triển. Hai model đứng đầu được kiểm tra trên Raisin, mỗi model dẫn đầu ở một seed. [Tiêu chí và bảng điểm](docs/LLM_SELECTION_BENCHMARK.md) · [Quyết định chọn model](reports/061-llm-selection-holdout-raisin.md) |
| Feedback giúp ở bước nào? | Ở nghiên cứu 070, hai nhánh chạy 24 cấu hình trên ba bộ dữ liệu. Chênh lệch macro-F1 test là +0,0784. Khi dùng cùng quy tắc chọn ngưỡng, chênh lệch còn +0,0026. [Đối chứng hai nhánh](reports/070-feedback-full-session-validation.md) |
| So với Random Search, Optuna TPE và luật thì sao? | Trên ba bộ mới, khi cùng chọn ngưỡng bằng CV, Agent có feedback đạt 0,7912, bằng luật, hơn Random (0,7870), thấp hơn TPE (0,7923) và nhánh ẩn (0,7965). [Bảng năm phương pháp và nguyên nhân](reports/079-five-methods-studio-holdout.md) |
| GPT dùng feedback có đúng không? | Hai ca từng đọc sai thứ hạng đã được kiểm tra lại sau bản sửa. Trên ba bộ mới, cả 18 quyết định đều hợp lệ, nhưng GPT luôn chọn cấu hình dẫn đầu. [Hai ca sửa lỗi](reports/078-studio-verified-feedback.md) · [Kết quả độc lập](reports/079-five-methods-studio-holdout.md) |

## Tìm mã và tài liệu

- **Luồng web** gồm [giao diện](web/studio), [máy chủ nhận CSV và quản lý phiên](scripts/studio_web.py), [bộ chọn cấu hình, ngưỡng và ghi kết quả](scripts/studio_engine.py).
- **Lõi ML** gồm [không gian 8 mô hình](configs/experiment_space.json), [kiểm tra cấu hình](src/validator.py), [chia dữ liệu](src/data_manager.py) và [xây pipeline](src/pipeline_builder.py). [Thiết kế Agent](docs/AGENT_DESIGN.md)
- **Thực nghiệm** có mã chạy theo từng đợt trong `scripts/`, cấu hình trong `configs/` và bằng chứng đã công bố trong `artifacts/`. Một số dữ liệu, cấu hình phân nhóm và log ở đây được mã hiện hành đọc trực tiếp. Mỗi báo cáo đầu việc liên kết đúng phiên bản đã dùng. [Danh mục báo cáo](reports/README.md) · [Roadmap](ROADMAP.md)
- **Nền tảng đề tài** gồm [đề xuất](docs/PROPOSAL.md), [các hướng nghiên cứu liên quan](docs/RELATED_WORK.md), [dữ liệu](docs/DATASETS.md) và [tiêu chí chấm cách Agent dùng feedback](docs/REASONING_RUBRIC_V2.md).

## Kiểm tra

Chạy `web/studio/.venv/bin/python -m unittest discover -s tests -p 'test_studio_engine.py'` để kiểm tra riêng Studio, hoặc bỏ phần `-p 'test_studio_engine.py'` để chạy toàn repo. Bộ test lịch sử đọc cả artifact nghiên cứu, bốn bộ UCI đã chuẩn bị và từ vựng tiktoken. Cách phục hồi bằng chứng, kết quả 437 test và ba phiên kiểm tra qua HTTP có trong báo cáo 076. [Hướng dẫn chuẩn bị dữ liệu](docs/DATASETS.md) · [Báo cáo 076](reports/076-studio-reliability-and-recovery.md)

Các lệnh pilot cũ, cách tiếp tục phiên và bản mã đóng băng dùng để tái lập theo đúng mốc của từng nghiên cứu. [Pilot tuần 2–3](reports/007-week2-week3-code-review.md) · [Memory và resume](docs/MEMORY_AND_RESUME.md) · [Bộ chạy tuần 6](docs/WEEK6_DESIGN.md)
