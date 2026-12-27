# AI Agent tối ưu thực nghiệm Machine Learning

ML Studio giúp người dùng chọn mô hình phân loại cho dữ liệu bảng và xem vì sao hệ thống thử cấu hình tiếp theo. Người dùng tải CSV, chọn chỉ số và yêu cầu tìm điểm cao nhất hoặc đạt một ngưỡng. Với CSV mới, Studio chọn cấu hình và ngưỡng bằng kiểm định chéo (CV) trên toàn bộ dữ liệu. Mô hình tải về được huấn luyện lại trên 100% số mẫu. Trang kết quả hiển thị điểm CV và nhật ký từng quyết định.

[Slide PDF](docs/defense/bao-ve/ML-Studio-Bao-cao-18-slide.pdf) · [PowerPoint](docs/defense/bao-ve/ML-Studio-Bao-cao-18-slide.pptx) · [Báo cáo Project III](output/pdf/Project3_DKTQuang_20235202_DoiChung.pdf) · [Lời trình bày](docs/defense/bao-ve/Loi-trinh-bay-18-slide.pdf) · [Demo trực tiếp](docs/defense/bao-ve/Kich-ban-demo.pdf) · [Bộ tài liệu bảo vệ](output/ML-Studio-Bao-ve-18-slide.zip) · [Benchmark và năm phương pháp](reports/102-targets-and-five-methods.md) · [Video bản 079](docs/defense/ML-Studio-demo.mp4)

[Mã nguồn dùng trong báo cáo](https://github.com/quangdao2k5/AI-Agent-for-Automated-Machine-Learning-Experiment-Planning-and-Optimization/tree/d19febd749d0c5b8f604b39602e7a5325b8a1ac6) · [LaTeX và số liệu](output/pdf/Project3_DKTQuang_20235202_DoiChung_LaTeX.zip) · [Kiểm tra bản bàn giao ngày 27/12/2026](reports/107-studio-release.md)

## Chạy ML Studio trên máy

**Demo bảo vệ Project III** · [Sonar](docs/defense/bao-ve/du-lieu-demo/01-Sonar.csv) · [Churn](docs/defense/bao-ve/du-lieu-demo/02-Churn.csv) · [Thao tác và lời trình bày](docs/defense/bao-ve/DEMO.md) · [Xem lại 48 lượt ngoại tuyến](docs/defense/bao-ve/Xem-lai-demo.html) · [Chọn dữ liệu](reports/104-live-demo-datasets.md) · [Kiểm tra trực tiếp 26/12](reports/105-live-demo-check.md)

[Xem lượt 18 trên web](http://127.0.0.1:8765/#demo-steps/18) · [Ảnh chụp](reports/evidence/096-turn18.png) · [Kiểm tra 64 lượt](reports/096-studio-cutoff-and-error-checks.md). Studio cho xem các giá trị đã thử từ cùng cấu hình gốc và đánh dấu khi điểm chính tăng nhưng báo nhầm hoặc bỏ sót tăng.

**Từ 17/12/2026**, cả hai chế độ dùng toàn bộ CSV mới cho CV và huấn luyện lại. Điểm CV phục vụ lựa chọn. Điểm kiểm tra độc lập thuộc các phiên nghiên cứu và bản ghi cũ có tập kiểm tra riêng. [Quy trình xuất mô hình và kiểm chứng](reports/103-studio-full-data-training.md)

**Từ 15/12/2026, Studio mặc định kiểm chứng từng lượt với GPT‑5.4 nano.** Sau tám cấu hình đầu, mỗi kết quả mới được gửi lại cho Agent trước khi chọn bước tiếp theo. Bản 079 vẫn chọn được trong mục **Cách lập kế hoạch**. [Thay đổi trên web](reports/094-studio-default.md) · [Kết quả trên ba bộ dữ liệu](reports/093-studio-three-datasets.md)

Dùng Python 3.11 và uv trên macOS hoặc Linux. Chạy hai lệnh sau tại thư mục gốc.

```sh
uv sync --project web/studio --frozen
web/studio/.venv/bin/python -m scripts.studio_web
```

Mở [phiên mẫu Taiwanese Bankruptcy](http://127.0.0.1:8765/#demo-steps/18) để xem ngay, không cần API key. Để tạo phiên mới, mở [ML Studio](http://127.0.0.1:8765/#new). Điền `OPENAI_API_KEY` vào `.env` trên máy để dùng GPT. Studio lấy model từ cấu hình của dự án. Thư viện tiktoken dùng để tính ngân sách trước mỗi request và cần tải bộ từ vựng ở lần dùng đầu. Phiên chạy và tệp tải lên được lưu trong `results/studio/`. [Cấu hình môi trường](.env.example) · [Hướng dẫn và hai phiên đã kiểm tra](reports/073-interactive-ml-studio.md)

CSV cần có một cột nhãn hai lớp và các đặc trưng số, tối đa 12 MiB. Người dùng chọn lớp dương, một trong bốn chỉ số Macro-F1, Recall, Precision, Accuracy và có thể thêm điều kiện cho chỉ số thứ hai. Mỗi phiên thử tối đa 24 cấu hình, tính cả Logistic Regression ban đầu. Chọn **Cách lập kế hoạch** trong phần cấu hình phiên.

- **Kiểm chứng từng lượt** là mặc định. Từ lượt 9, GPT xem kết quả trước, chọn thay đổi một tham số và dự báo chỉ số sẽ tăng. Studio giữ ngưỡng của cấu hình gốc để kiểm tra dự báo, rồi chọn ngưỡng cho cấu hình mới để xếp hạng. Tối đa 16 lần gọi trong trần của phiên. [Cách đọc từng dự báo](reports/092-studio-hypotheses.md)
- **Theo nhóm · Bản 079** dùng tối đa ba lần gọi. GPT đề xuất hướng sau lượt 8 và 16, rồi chọn trong các ngưỡng đồng hạng tốt nhất ở cuối phiên mới. [Phiên mẫu Breast Cancer](http://127.0.0.1:8765/#demo) dùng cách này. [Bản xem lại Maternal](artifacts/session_replay/maternal_42.html) thuộc nghiên cứu cũ.

**Tải mô hình và dùng lại.** Khi phiên hoàn tất hoặc dừng theo trần và đã kiểm tra thành công gói mô hình, tải ZIP và giải nén. Gói gồm pipeline, lớp dương và âm, ngưỡng, tên cột, phiên bản thư viện và `predict.py`. Sau khi cài thư viện theo README.txt của gói, chạy `python predict.py du_lieu_moi.csv du_doan.csv`. Giữ gói riêng tư, chỉ chạy gói do bạn tự tạo và tin cậy. [Hướng dẫn chi tiết](docs/RELEASE.md) · [Đối chiếu trên 114 hàng test](reports/087-studio-release.md)

Trong biểu đồ, chọn một chấm hoặc dùng nút **Trước** và **Sau** để xem căn cứ, thay đổi cấu hình và kết quả từng lượt. Phần dưới biểu đồ có nút mở đề xuất gốc tại mốc tương ứng. Tám lượt đầu chạy theo lịch cố định. Mục ngân sách cho biết đặc điểm dữ liệu và trần API của cả phiên. [Cách đọc phiên mẫu 079](reports/091-studio-trial-explanations.md)

## Kết quả nghiên cứu

**So sánh chế độ mới với 079.** Trên Pumpkin Seeds, PC4 và Taiwanese Bankruptcy, Macro-F1 test trung bình đạt 0,82732 so với 0,81760 của 079. Cả ba phiên mới đều trong trần. Mỗi bộ chỉ có một cách chia dữ liệu. Số ca bỏ sót tăng trên PC4 và Taiwanese Bankruptcy. [Điểm từng bộ, chi phí và sai số](reports/093-studio-three-datasets.md)

**Kiểm tra cách sử dụng phản hồi.** Trong 36 phiên 079 chạy với GPT‑5.4 nano, 25 quyết định ở lượt 16 giải thích rõ lý do giữ hoặc đổi hướng. Cả 36 phiên chọn cùng lịch, mô hình và ngưỡng với phương pháp theo luật. [Rubric và hồ sơ đánh giá](reports/086-review-studio-079.md)

**Kết quả về tác dụng của feedback.** Phiên bản nghiên cứu 082 cho Agent đề cử một cấu hình trước khi chạy. Trên ba bộ UCI mới, macro-F1 test trung bình đạt **0,79565 có feedback** và **0,79043 ẩn feedback**, chênh lệch **+0,00522**. Hai trong ba bộ có lợi. Trong thử nghiệm 079 với GPT‑5 mini, chênh lệch là −0,00535. [Kết quả và phạm vi 082](reports/082-feedback-nominated-finalist.md) · [Phiên bản Studio 079](reports/079-five-methods-studio-holdout.md)

**Đối chiếu 079 và 082 trước đây.** Khi cả hai bản đều có feedback và dùng cùng chín tập test, 079 đạt 0,81854 macro-F1, 082 đạt 0,79565. [Đối chứng trực tiếp](reports/083-studio-079-vs-082.md)


## Kết quả nào trả lời câu hỏi nào?

| Câu hỏi | Bằng chứng nên mở |
| --- | --- |
| Một phiên được dùng tối đa bao nhiêu tiền? | Sáu trần cho từng loại yêu cầu, từ 0,011 đến 0,066 USD/phiên. Web dùng chung các trần này cho bốn chỉ số. [Hiệu chỉnh và kiểm chứng trên macro-F1](reports/058-six-group-cap-validation-results.md) |
| Vì sao Studio dùng GPT‑5.4 nano? | GPT‑5 mini ngừng phục vụ ngày 11/12. Hai model từng hơn nhau 0,000047 macro-F1 trên Raisin. [Đối chứng Raisin](reports/061-llm-selection-holdout-raisin.md) · [Phiên bản đang dùng](reports/085-feedback-and-stacking.md) |
| Feedback giúp ở bước nào? | Ở nghiên cứu 070, hai nhánh chạy 24 cấu hình trên ba bộ dữ liệu. Chênh lệch macro-F1 test là +0,0784. Khi dùng cùng quy tắc chọn ngưỡng, chênh lệch còn +0,0026. [Đối chứng hai nhánh](reports/070-feedback-full-session-validation.md) |
| Bản 079 so với Random Search, Optuna TPE và luật thế nào? | Trên ba bộ mới, khi cùng chọn ngưỡng bằng CV, Agent có feedback đạt 0,7912, bằng luật, hơn Random (0,7870), thấp hơn TPE (0,7923) và nhánh ẩn (0,7965). [Bảng năm phương pháp và nguyên nhân](reports/079-five-methods-studio-holdout.md) |
| Bản 079 dùng feedback có đúng không? | Hai ca từng đọc sai thứ hạng đã được kiểm tra lại sau bản sửa. Trên ba bộ mới, cả 18 quyết định đều hợp lệ, nhưng GPT luôn chọn cấu hình dẫn đầu. [Hai ca sửa lỗi](reports/078-studio-verified-feedback.md) · [Kết quả độc lập](reports/079-five-methods-studio-holdout.md) |

## Tìm mã và tài liệu

- **Luồng web** gồm [giao diện](web/studio), [máy chủ nhận CSV và quản lý phiên](scripts/studio_web.py), [Agent kiểm chứng từng lượt](scripts/studio_hypothesis.py), [hàm đo CV và bộ chạy 079](scripts/studio_engine.py).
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
