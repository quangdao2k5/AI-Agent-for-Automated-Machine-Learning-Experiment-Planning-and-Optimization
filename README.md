# AI Agent tối ưu thực nghiệm Machine Learning

ML Studio giúp người dùng chọn mô hình phân loại cho dữ liệu bảng và xem vì sao hệ thống thử cấu hình tiếp theo. Người dùng tải CSV, chọn chỉ số và yêu cầu tìm điểm cao nhất hoặc đạt một ngưỡng. Trang kết quả cho xem cấu hình đã chạy, số đo mà GPT được xem, đề xuất của GPT, quyết định do Python thực hiện và điểm trên tập kiểm tra giữ riêng.

[Báo cáo tổng kết](reports/088-project-handoff.md) · [Slide](docs/defense/ML-Studio.pptx) · [Video demo 60 giây](docs/defense/ML-Studio-demo.mp4) · [Kịch bản và hỏi đáp](docs/defense/DEMO.md)

## Chạy ML Studio trên máy

**Cập nhật 12/12/2026.** Studio dùng thuật toán 079 với GPT‑5.4 nano low cho phiên mới sau khi [OpenAI ngừng phục vụ GPT‑5 mini](https://developers.openai.com/api/docs/deprecations). Bản nghiên cứu stacking có feedback đạt macro-F1 trung bình 0,95074 trên 12 bài toán, so với 0,94808 khi ẩn feedback và 0,95016 với 079. Chênh lệch chưa đủ để thay thuật toán mặc định. [Đối chứng và ví dụ thay kế hoạch sau lượt 16](reports/085-feedback-and-stacking.md)

Dùng Python 3.11 và uv trên macOS hoặc Linux. Chạy hai lệnh sau tại thư mục gốc.

```sh
uv sync --project web/studio --frozen
web/studio/.venv/bin/python -m scripts.studio_web
```

Mở [phiên mẫu 24 lượt](http://127.0.0.1:8765/#demo) để xem ngay, không cần API key. Để tạo phiên mới, mở [ML Studio](http://127.0.0.1:8765/#new). Điền `OPENAI_API_KEY` vào `.env` trên máy để dùng GPT. Studio lấy model từ cấu hình của dự án. Thư viện tiktoken dùng để tính ngân sách trước mỗi request và cần tải bộ từ vựng ở lần dùng đầu. Phiên chạy và tệp tải lên được lưu trong `results/studio/`. [Cấu hình môi trường](.env.example) · [Hướng dẫn và hai phiên đã kiểm tra](reports/073-interactive-ml-studio.md)

CSV cần có một cột nhãn hai lớp và các đặc trưng số, tối đa 12 MiB. Người dùng chọn lớp dương, một trong bốn chỉ số Macro-F1, Recall, Precision, Accuracy và có thể thêm điều kiện cho chỉ số thứ hai. Mỗi phiên thử tối đa 24 cấu hình, tính cả Logistic Regression ban đầu. Ở phiên đủ lượt, GPT đề xuất hướng sau lượt 8, sau lượt 16 và chọn ngưỡng phân loại ở cuối phiên. Bản mẫu Breast Cancer dùng đúng cách chọn của 079. [Bản xem lại Maternal](artifacts/session_replay/maternal_42.html) thuộc nghiên cứu cũ.

**Tải mô hình và dùng lại.** Từ phiên mới hoàn tất, tải ZIP và giải nén. Gói gồm pipeline, lớp dương và âm, ngưỡng, tên cột, phiên bản thư viện và `predict.py`. Sau khi cài thư viện theo README.txt của gói, chạy `python predict.py du_lieu_moi.csv du_doan.csv`. Giữ gói riêng tư, chỉ chạy gói do bạn tự tạo và tin cậy. [Hướng dẫn chi tiết](docs/RELEASE.md) · [Đối chiếu trên 114 hàng test](reports/087-studio-release.md)

Trong **Diễn biến thực nghiệm**, mở một nhóm lượt để xem số đo của từng cấu hình. Quyết định GPT nằm ngay sau nhóm đã cung cấp bằng chứng. **Lịch sử phiên** hiển thị mục tiêu và điểm test, mở từng phiên để tải bản ghi JSON. [Nghiệm thu giao diện và luồng chạy](reports/084-studio-product-review.md)

## Kết quả nghiên cứu

**Kiểm tra cách sử dụng phản hồi.** Trong 36 phiên 079 chạy với GPT‑5.4 nano, 25 quyết định ở lượt 16 giải thích rõ lý do giữ hoặc đổi hướng. Cả 36 phiên chọn cùng lịch, mô hình và ngưỡng với phương pháp theo luật. [Rubric và hồ sơ đánh giá](reports/086-review-studio-079.md)

**Kết quả về tác dụng của feedback.** Phiên bản nghiên cứu 082 cho Agent đề cử một cấu hình trước khi chạy. Trên ba bộ UCI mới, macro-F1 test trung bình đạt **0,79565 có feedback** và **0,79043 ẩn feedback**, chênh lệch **+0,00522**. Hai trong ba bộ có lợi. Bản đang phục vụ trong Studio vẫn dùng cách chọn của 079, với chênh lệch −0,00535 trên phép thử dùng GPT‑5 mini của phiên bản đó. [Kết quả và phạm vi 082](reports/082-feedback-nominated-finalist.md) · [Phiên bản Studio 079](reports/079-five-methods-studio-holdout.md)

**Quyết định giữ 079 trong Studio.** Khi cả hai bản đều có feedback và dùng cùng chín tập test, 079 đạt 0,81854 macro-F1, 082 đạt 0,79565. [Đối chứng trực tiếp](reports/083-studio-079-vs-082.md)


## Kết quả nào trả lời câu hỏi nào?

| Câu hỏi | Bằng chứng nên mở |
| --- | --- |
| Một phiên được dùng tối đa bao nhiêu tiền? | Sáu trần cho từng loại yêu cầu, từ 0,011 đến 0,066 USD/phiên. Web dùng chung các trần này cho bốn chỉ số. [Hiệu chỉnh và kiểm chứng trên macro-F1](reports/058-six-group-cap-validation-results.md) |
| Vì sao Studio dùng GPT‑5.4 nano? | GPT‑5 mini ngừng phục vụ ngày 11/12. Hai model từng hơn nhau 0,000047 macro-F1 trên Raisin. [Đối chứng Raisin](reports/061-llm-selection-holdout-raisin.md) · [Phiên bản đang dùng](reports/085-feedback-and-stacking.md) |
| Feedback giúp ở bước nào? | Ở nghiên cứu 070, hai nhánh chạy 24 cấu hình trên ba bộ dữ liệu. Chênh lệch macro-F1 test là +0,0784. Khi dùng cùng quy tắc chọn ngưỡng, chênh lệch còn +0,0026. [Đối chứng hai nhánh](reports/070-feedback-full-session-validation.md) |
| So với Random Search, Optuna TPE và luật thì sao? | Trên ba bộ mới, khi cùng chọn ngưỡng bằng CV, Agent có feedback đạt 0,7912, bằng luật, hơn Random (0,7870), thấp hơn TPE (0,7923) và nhánh ẩn (0,7965). [Bảng năm phương pháp và nguyên nhân](reports/079-five-methods-studio-holdout.md) |
| GPT dùng feedback có đúng không? | Hai ca từng đọc sai thứ hạng đã được kiểm tra lại sau bản sửa. Trên ba bộ mới, cả 18 quyết định đều hợp lệ, nhưng GPT luôn chọn cấu hình dẫn đầu. [Hai ca sửa lỗi](reports/078-studio-verified-feedback.md) · [Kết quả độc lập](reports/079-five-methods-studio-holdout.md) |

## Tìm mã và tài liệu

- **Luồng web** gồm [giao diện](web/studio), [máy chủ nhận CSV và quản lý phiên](scripts/studio_web.py), [bộ chọn cấu hình, ngưỡng và ghi kết quả](scripts/studio_engine.py).
- **Lõi ML** gồm [không gian 8 mô hình](configs/experiment_space.json), [kiểm tra cấu hình](src/validator.py), [chia dữ liệu](src/data_manager.py) và [xây pipeline](src/pipeline_builder.py). [Thiết kế Agent](docs/AGENT_DESIGN.md)
- **Thực nghiệm** có mã chạy theo từng đợt trong `scripts/`, cấu hình trong `configs/` và bằng chứng đã công bố trong `artifacts/`. Một số dữ liệu, cấu hình phân nhóm và log ở đây được mã hiện hành đọc trực tiếp. Mỗi báo cáo đầu việc liên kết đúng phiên bản đã dùng. [Danh mục báo cáo](reports/README.md) · [Roadmap](ROADMAP.md)
- **Nền tảng đề tài** gồm [đề xuất](docs/PROPOSAL.md), [các hướng nghiên cứu liên quan](docs/RELATED_WORK.md), [dữ liệu](docs/DATASETS.md) và [tiêu chí chấm cách Agent dùng feedback](docs/REASONING_RUBRIC_079.md).

## Kiểm tra

Sau khi cài Studio, có thể chạy các lệnh sau từ thư mục gốc, không gọi GPT.

```sh
web/studio/.venv/bin/python -m unittest discover -s tests -p 'test_studio*.py' -q
web/studio/.venv/bin/python -m scripts.check_studio_baseline
web/studio/.venv/bin/python -m scripts.review_studio_079
web/studio/.venv/bin/python -m scripts.feedback_study_summary
```

Bản Git có đủ tệp để chạy Studio, xem lại phiên, kiểm tra baseline, tính lại bảng 079 và 085 từ log. Bộ kiểm thử lịch sử đầy đủ cần thêm kho lưu nghiên cứu và dữ liệu cục bộ. [Cách tái tạo kết quả và phạm vi đóng gói](docs/RELEASE.md) · [Giao thức năm phương pháp](docs/STUDIO_FIVE_METHODS.md)
