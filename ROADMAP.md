# Roadmap 10 tuần

**28/12/2026** · [Kiểm tra chéo báo cáo tổng Project III](reports/108-project-iii-cross-check.md). Đã kiểm tra tám góp ý về phương pháp, dựng lại các phần chia của ba bộ dữ liệu, bổ sung ví dụ PC4 và đồng bộ [PDF](output/pdf/Project3_DKTQuang_20235202_DoiChung.pdf) với [LaTeX](output/pdf/Project3_DKTQuang_20235202_DoiChung_LaTeX.zip). Giữ nguyên số liệu thực nghiệm.

**27/12/2026** · [Bàn giao mã ML Studio và báo cáo Project III](reports/107-studio-release.md). Đã xác nhận phiên bản `d19febd7` trên GitHub và kiểm tra 44 bài kiểm thử Studio cùng 8 tình huống HTTP từ bản sao sạch. Phụ lục B.1 có liên kết tải đúng phiên bản.

**27/12/2026** · [Rà soát báo cáo tổng Project III](reports/106-project-iii-final-review.md). Đã phát lại 216 lượt từ chín phiên, chạy lại hai đối chứng CPU trên ba bộ dữ liệu, đối chiếu 15 kết quả và kiểm tra bản PDF biên dịch từ gói LaTeX. [Báo cáo 27 trang](output/pdf/Project3_DKTQuang_20235202_DoiChung.pdf) · [Nguồn và số liệu](output/pdf/Project3_DKTQuang_20235202_DoiChung_LaTeX.zip).

**26/12/2026** · [Kiểm tra trực tiếp Sonar và Churn](reports/105-live-demo-check.md). Hai phiên hoàn tất 48 lượt, đã đo lại điểm, kiểm tra mô hình tải về và đối chiếu giao diện trên Chromium và WebKit. [Kịch bản 5 phút](docs/defense/bao-ve/Kich-ban-demo.pdf) · [Bằng chứng](reports/evidence/105-live-demo.json)

**24/12/2026** · [Demo Sonar và Churn](reports/104-live-demo-datasets.md). Đã tải hai CSV qua web, chạy 48 lượt, kiểm tra mô hình và bản xem lại ngoại tuyến. [Tệp để tải lên](docs/defense/bao-ve/du-lieu-demo/) · [Kịch bản 5 phút và 3 phút](docs/defense/bao-ve/Kich-ban-demo.pdf)

**17/12/2026** · [Huấn luyện mô hình trên toàn bộ CSV mới](reports/103-studio-full-data-training.md). Đã cập nhật hai chế độ web, gói tải về, slide và báo cáo. Các phiên nghiên cứu giữ nguyên cách chia và kết quả.

**Bảo vệ Project III · 17/12/2026.** [18 slide báo cáo](docs/defense/bao-ve/ML-Studio-Bao-cao-18-slide.pptx) · [Lời trình bày](docs/defense/bao-ve/Loi-trinh-bay-18-slide.pdf) · [Kịch bản demo trực tiếp](docs/defense/bao-ve/Kich-ban-demo.pdf) · [Tải trọn bộ](output/ML-Studio-Bao-ve-18-slide.zip) · [Báo cáo 102](reports/102-targets-and-five-methods.md)

**Cập nhật 16/12/2026.** [Thử thay đổi cách dùng feedback](reports/095-studio-adaptive-feedback.md) cho Macro-F1 test trung bình 0,81560 so với 0,82732 của v1 trên ba bộ. Giữ v1 và cách chọn ngưỡng cũ. [Đã kiểm tra 64 lượt và bổ sung số lỗi trên web](reports/096-studio-cutoff-and-error-checks.md). Còn cần dữ liệu độc lập để đánh giá riêng đóng góp của feedback.

**Cập nhật 15/12/2026.** [Studio mặc định kiểm chứng từng lượt](reports/094-studio-default.md). Cách chạy theo nhóm 079 vẫn có trong cấu hình phiên.

**Bản bàn giao 12/12/2026.** Đã chốt Studio 079 với GPT‑5.4 nano. [Tổng kết và tài liệu trình bày](reports/088-project-handoff.md) · [Cài đặt](docs/RELEASE.md). Các mốc cũ bên dưới ghi lịch sử thay đổi giao thức.

**Đề tài:** AI Agent for Automated Machine Learning Experiment Planning and Optimization  
**Ngày lập kế hoạch:** 26/09/2026  
**Điều kiện:** làm cá nhân, project sinh viên năm cuối, MacBook M2 Pro, có API OpenAI.  
**Khối lượng dự kiến:** 15–20 giờ/tuần, chưa tính thời gian máy tự chạy benchmark. Đây là giả định lập kế hoạch, có thể điều chỉnh.  
**Ngày bắt đầu:** chưa chốt; tuần được tính tương đối từ khi bắt đầu thực hiện.

**Tiến độ cập nhật 16/10/2026:** hoàn thành phạm vi tuần 1–5. Tuần 5 có memory/kiểm chứng claim/resume, 164 test đạt và pilot bản hiện hành 20/20 lượt thành công, mở lại sau lượt 8. Best CV 0,973763 vẫn thuộc LR khởi tạo; không kết luận ưu thế so với baseline. Xem [báo cáo 010](reports/010-week5-memory-feedback-resume.md). Tuần là mốc công việc; triển khai trước để dành thời gian sửa theo feedback giảng viên, chưa gán khoảng ngày lịch.

**Cập nhật benchmark hệ thống 16/11/2026:** hoàn tất đối chiếu v2: 45 kết quả, 42 test dùng lại/3 refit, 8 response mới. Tổng nghiên cứu 4,28960485/5 USD. [Báo cáo 038](reports/038-main-benchmark-under-budget-v2.md).

**Cập nhật chọn LLM 16/11/2026:** đã hoàn tất đối chiếu 18 cặp dưới trần v2, GPT-5 mini đứng đầu 76,19/100; chỉ thêm 4 response. Tổng nghiên cứu 4,24144285/5 USD. [Báo cáo 037](reports/037-llm-selection-under-budget-v2.md).

**Cập nhật 16/11/2026:** hoàn tất xác định lại trần trong phạm vi pilot, lưu policy v2; Maximize đạt 4/4 case mới. Tổng nghiên cứu 4,22478405/5 USD. [Báo cáo 036](reports/036-expanded-budget-confirmation.md). Benchmark cũ giữ nguyên v1.

**Cập nhật 15/11/2026:** hoàn tất ma trận benchmark tuần 7 và phần phân tích chính tuần 8: 45 test, 64 mẫu reasoning, tổng bảo thủ đợt nghiên cứu 3,59981980/5 USD. Ba phiên hạ tầng được đóng và giữ kết quả; TPE dùng đồng nhất bản v3 sửa cache trước test. Agent chưa chứng minh hơn TPE trên test. [Báo cáo 030](reports/030-main-benchmark-results.md), [bản trình bày](docs/MAIN_BENCHMARK_RESULTS.md). Các cập nhật có ngày trước đó là lịch sử.

**Báo cáo tổng hợp 15/11/2026:** [phân nhóm → chứng minh target → chốt trần → chọn LLM → benchmark](reports/031-end-to-end-budget-and-benchmark.md), có đối chiếu phần tham khảo và phần dự án tự thiết kế. Không phát sinh thực nghiệm mới.

**Bổ sung 15/11/2026:** [benchmark chọn LLM](docs/LLM_SELECTION_BENCHMARK.md) tách khỏi đánh giá hệ thống sau lựa chọn. Còn thiếu chấm reasoning đồng đều ba ứng viên; không dùng 64 mẫu của riêng model đã chọn để kết luận thứ hạng reasoning. [Báo cáo 032](reports/032-llm-benchmark-criteria-and-evidence.md).

**Rà soát ngân sách 15/11/2026:** [báo cáo 033](reports/033-budget-margin-research-and-diagnostic.md) tách chọn trần theo chất lượng khỏi guard trước call; đã phân tích 18 case offline. V1 là lịch sử đã thực nghiệm, chưa có v2 xác nhận.

## Cách sử dụng

- Đánh dấu `[x]` khi công việc thực sự hoàn thành và có đầu ra để kiểm tra.
- Dùng bảng tổng quan để theo dõi tiến độ; xem checklist bên dưới để biết việc cụ thể.
- Mỗi cuối tuần ghi ngắn gọn kết quả, đường dẫn đầu ra, vướng mắc và việc chuyển tiếp theo mẫu cuối tài liệu.
- Báo cáo hàng tuần dùng [mẫu ba mục cố định](reports/weekly/TEMPLATE.md): Đã làm những gì, kết quả; Những vấn đề; Kế hoạch tuần sau.
- Sau mỗi đầu việc lớn hoàn thành, tạo báo cáo riêng theo [mẫu báo cáo](reports/TEMPLATE.md), cập nhật [danh mục báo cáo](reports/README.md) và gửi đường dẫn cho người dùng; không cần chờ hết tuần.
- Dành khoảng 2 giờ/tuần cập nhật báo cáo và nhật ký, không để toàn bộ việc viết đến tuần 9.
- Nếu thay đổi phạm vi hoặc giao thức đánh giá, ghi ngày và lý do trong nhật ký.

## 1. Mục tiêu và giới hạn

### Câu hỏi nghiên cứu

**Định hướng cập nhật 17/11/2026:** chất lượng tối ưu là yêu cầu chính: cần chứng minh giá trị so với LR cố định, Random Search và baseline theo luật trên phạm vi đánh giá đã khóa. Không bắt buộc thắng TPE; vẫn phải báo khoảng cách. Feedback phải có tác dụng đo được qua ablation và chất lượng cập nhật quyết định; giải thích rõ không thay thế hiệu năng. Xem [tiêu chí hiện hành 041](reports/041-quality-feedback-success-criteria.md). Đây là mục tiêu, chưa phải kết luận đã đạt.

Trong một không gian hành động được giới hạn và ngân sách thực nghiệm nhỏ, LLM Agent có thể sử dụng chẩn đoán và lịch sử thực nghiệm để đưa ra chuỗi quyết định có căn cứ — quan sát bằng chứng, lập giả thuyết, chọn hành động và cập nhật kế hoạch — ở mức nào? So sánh với Random Search và Optuna TPE đặt kết quả thực tế của các quyết định đó vào bối cảnh các phương pháp đã có. Feedback đóng góp gì vào chất lượng quyết định, với chi phí thời gian và API như thế nào?

Không đặt điều kiện thành công là bắt buộc thắng Optuna. Kết quả cần cho thấy hệ thống hoạt động đáng tin cậy, so sánh công bằng và phân tích được khi nào Agent ra quyết định hợp lý hoặc thất bại.

### Phạm vi chính

| Thành phần | Phạm vi cần hoàn thành |
| --- | --- |
| Bài toán | Binary tabular classification |
| Model | 8 model: Logistic Regression, Decision Tree, Random Forest, Extra Trees, HistGradientBoosting, SVC, KNN, GaussianNB; xem [registry dự kiến](docs/AGENT_DESIGN.md) |
| Preprocessing | Imputation, encoding biến phân loại và scaling tùy cấu hình |
| Mất cân bằng lớp | `class_weight` ở model hỗ trợ |
| Agent | Một LLM Agent phân tích bằng chứng, lập giả thuyết và kế hoạch có điều kiện; Python kiểm tra cấu hình qua registry/schema, chạy một bước rồi phản hồi kết quả |
| Memory | JSONL hoặc SQLite; lưu cấu hình, metrics, lỗi, giả thuyết và ngân sách |
| Thực thi | Pipeline dựng từ danh sách thành phần hợp lệ, chạy CPU trên máy local |
| Giao diện | CLI trước; dashboard tối giản ở tuần 9 |
| Đánh giá | Random Search, Optuna, Agent theo luật, LLM Agent và một ablation |

**Chỉ mở rộng nếu còn thời gian trước khi đóng băng tuần 6:** một phương pháp feature selection, resampling hoặc model ngoài danh mục 8 model. Mọi lựa chọn mới phải được mở tương ứng cho các baseline.

Trọng tâm là hiệu quả reasoning và lập kế hoạch bước tiếp theo, không phải cấu hình máy. ML chạy CPU, LLM gọi API, không yêu cầu GPU. Danh mục đủ đa dạng để Agent có lựa chọn; schema và validator giới hạn hành động thực thi nhưng không bảo đảm mọi giả thuyết của LLM đều đúng. Chi tiết: [thiết kế Agent](docs/AGENT_DESIGN.md).

**Ngoài phạm vi chính:** deep learning, multi-agent, tự sinh và chạy mã tùy ý, tự đọc paper, RAG/vector database, fine-tune LLM, distributed training và web app hoàn chỉnh.

### Thứ tự phụ thuộc

```text
Chốt dữ liệu và giao thức đánh giá
  → Data loader + pipeline builder
  → Experiment runner + lưu kết quả
  → Random Search + Optuna
  → LLM Agent chạy từ đầu đến cuối
  → Feedback + memory + xử lý lỗi
  → Baseline theo luật + ablation
  → Đóng băng hệ thống
  → Benchmark + phân tích
  → Demo + báo cáo + bàn giao
```

Tất cả phương pháp sử dụng chung experiment runner. Bộ đề xuất cấu hình là phần thay thế được để tránh khác biệt ngoài ý muốn khi so sánh.

## 2. Tổng quan tiến độ

| Tuần | Trọng tâm | Mốc đầu ra | Trạng thái |
| --- | --- | --- | --- |
| [1](#tuan-1) | Chốt đề tài và thiết kế | Đề cương, dataset, giao thức đánh giá | Hoàn thành — [báo cáo tuần 1](reports/weekly/WEEK_01.md) |
| [2](#tuan-2) | Bộ chạy thực nghiệm | Chạy và lưu được một experiment đáng tin cậy | Hoàn thành — [báo cáo tuần 2](reports/weekly/WEEK_02.md), [kỹ thuật 005](reports/005-experiment-runner.md) |
| [3](#tuan-3) | Baseline và không gian tìm kiếm | Random Search, Optuna dùng toàn bộ registry | Hoàn thành — [báo cáo tuần 3](reports/weekly/WEEK_03.md), [review 007](reports/007-week2-week3-code-review.md) |
| [4](#tuan-4) | Agent phiên bản đầu | Tự chạy được phiên 10 experiment | Hoàn thành — [báo cáo tuần 4](reports/weekly/WEEK_04.md), [kỹ thuật 009](reports/009-week4-llm-agent.md) |
| [5](#tuan-5) | Feedback và memory | Phiên 20 lượt, lịch sử quyết định, tiếp tục phiên | Hoàn thành — [báo cáo tuần 5](reports/weekly/WEEK_05.md), [kỹ thuật 010](reports/010-week5-memory-feedback-resume.md) |
| [6](#tuan-6) | Hoàn thiện và đóng băng | 5 phương pháp, resume/refit/test, archive/checksum và rubric | Hoàn thành; pilot 30/30, 196 test đạt |
| [7](#tuan-7) | Benchmark chính | Ma trận thực nghiệm và log | Hoàn thành ma trận v2 — [báo cáo 038](reports/038-main-benchmark-under-budget-v2.md) |
| [8](#tuan-8) | Phân tích | Đồ thị, ablation, test score và kết luận | Đã có kết quả test/ablation v2; chưa chấm lại toàn bộ rubric v2 |
| [9](#tuan-9) | Demo và báo cáo | Dashboard tối giản, bản nháp báo cáo đầy đủ | Chưa bắt đầu |
| [10](#tuan-10) | Bàn giao và bảo vệ | Repo tái lập được, báo cáo, slide, video | Chưa bắt đầu |

## 3. Checklist từng tuần

<a id="tuan-1"></a>
### Tuần 1 — Chốt đề tài và thiết kế

**Mục tiêu:** biết rõ sẽ xây gì và đánh giá như thế nào trước khi triển khai Agent.

Danh sách và kết quả kiểm tra nằm trong [docs/DATASETS.md](docs/DATASETS.md); bằng chứng nghiệm thu nằm trong [báo cáo 004](reports/004-week1-foundation-and-data.md).

- [x] Đọc tổng quan tài liệu nền về hyperparameter optimization, AutoML và LLM Agent; ghi nguồn và nhận xét trong [RELATED_WORK.md](docs/RELATED_WORK.md).
- [x] Sửa [đề cương](docs/PROPOSAL.md): nhấn mạnh chẩn đoán, lịch sử và kiểm chứng hiệu quả; không mô tả Optuna như phương pháp chỉ chỉnh tham số của một model cố định.
- [x] Chọn và tải một dataset phát triển cùng ba dataset đánh giá; ghi nguồn, checksum, target, kích thước, loại feature và tỷ lệ lớp trong [data audit](artifacts/week1/data_audit.json).
- [x] Kiểm tra cách chia dữ liệu: phát hiện feature trùng nên điều chỉnh sang stratified group split, giữ các dòng X giống hệt trong cùng nhóm; xác nhận khả thi cho 4 dataset × 3 seed.
- [x] Chốt đặc tả ban đầu của 8 model, preprocessing, miền hyperparameter và tổ hợp hợp lệ; kiểm tra constructor/tên tham số/defaults với scikit-learn 1.9.1 qua [catalog check](artifacts/week1/catalog_check.json). Validator runtime thuộc tuần 2.
- [x] Định nghĩa quan sát, giả thuyết, hành động, kỳ vọng và kế hoạch có điều kiện trong [thiết kế Agent](docs/AGENT_DESIGN.md).
- [x] Viết [giao thức đánh giá ban đầu](docs/EVALUATION_PROTOCOL.md): metric, split/fold, seed, budget và quy tắc xử lý lỗi.
- [x] Dựng môi trường có lockfile và cơ chế cấu hình API qua [.env.example](.env.example)/loader biến môi trường; chưa có key/model trong môi trường, chưa gọi API thật (tích hợp tuần 4).
- [x] Nạp Breast Cancer và chạy một cấu hình Logistic Regression cơ sở với 3-fold CV; kiểm tra chạy lại và fit preprocessing trong fold. Xem [kết quả](artifacts/week1/smoke_results.json).

**Đầu ra:** đề cương cập nhật, mô tả dataset, sơ đồ hệ thống và giao thức đánh giá dự thảo.

**Hoàn thành khi:** có thể mô tả rõ đầu vào, đầu ra, hành động hợp lệ của Agent và cách so sánh với baseline; chạy được model thử nghiệm đầu tiên.

**Kết quả nghiệm thu:** CV macro-F1 0,973763 ± 0,009182 trên phần phát triển Breast Cancer; chưa tính test score. Đây là smoke test, không phải kết quả của Agent. Tại mốc nghiệm thu tuần 1, tuần 2–10 chưa được đánh dấu hoàn thành.

<a id="tuan-2"></a>
### Tuần 2 — Xây bộ chạy thực nghiệm

**Mục tiêu:** một cấu hình đầu vào tạo ra một kết quả có thể kiểm tra và chạy lại.

Bằng chứng ban đầu: [báo cáo 005](reports/005-experiment-runner.md). Kết quả sau sửa lỗi và kiểm tra lại: [báo cáo 007](reports/007-week2-week3-code-review.md).

- [x] Làm data loader, xác định target và kiểu feature; lưu định danh dataset. Xem [src/data_manager.py](src/data_manager.py).
- [x] Tạo và lưu test split cùng các fold dùng trong tìm kiếm. Splits cache tại `data/splits/`.
- [x] Định nghĩa schema cấu hình experiment và schema kết quả. Xem [src/schemas.py](src/schemas.py).
- [x] Xây pipeline builder với 2–3 model để kiểm tra tích hợp, sau đó mở đủ 8 model cùng các preprocessing đã chọn. Đã kiểm tra 8/8 model. Xem [src/pipeline_builder.py](src/pipeline_builder.py).
- [x] Kiểm tra registry từ chối model ID lạ, tham số sai model, ngoài miền và tổ hợp không tương thích. Xem [src/validator.py](src/validator.py) và [tests/test_validator.py](tests/test_validator.py).
- [x] Làm runner: train, đánh giá, đo thời gian và ghi trạng thái thành công/thất bại. Xem [src/runner.py](src/runner.py).
- [x] Lưu cấu hình, seed, metrics, lỗi và đường dẫn artifact cho từng experiment. Xem [src/storage.py](src/storage.py).
- [x] Kiểm tra việc fit preprocessing chỉ dùng dữ liệu train của từng fold. Có test đối chiếu imputer và encoder với dữ liệu train của từng fold.
- [x] Kiểm tra cấu hình không hợp lệ và chạy lại cùng cấu hình/seed. Sau rà soát: 108 tests pass; LR kết quả khớp smoke test tuần 1.

**Đầu ra:** lệnh CLI `scripts/run_experiment.py` chạy một experiment và log JSONL có cấu trúc.

**Hoàn thành khi:** đủ 8 model chạy được qua cùng một runner; cấu hình không hợp lệ bị từ chối; kết quả có thể truy ngược về cấu hình và dữ liệu; chưa cần LLM để vận hành.

**Kết quả nghiệm thu:** 8/8 model chạy thành công trên Breast Cancer (seed 42); LR CV macro-F1 = 0,973763 khớp tuần 1. Adult (categorical + missing) chạy đúng. Bộ test sau rà soát: 108 pass. Bỏ khai báo tường minh SVC `probability` param do deprecated trong sklearn 1.9.

<a id="tuan-3"></a>
### Tuần 3 — Baseline và không gian tìm kiếm

**Mục tiêu:** có đối chứng hoạt động trên cùng không gian lựa chọn đa dạng để đánh giá việc lập kế hoạch của Agent.

Bằng chứng ban đầu: [báo cáo 006](reports/006-baseline-and-pilot.md). Pilot hiện hành sau sửa lỗi: [báo cáo 007](reports/007-week2-week3-code-review.md).

- [x] Tách giao diện đề xuất cấu hình khỏi experiment runner. Xem [src/proposer.py](src/proposer.py).
- [x] Làm Random Search trên action space đã chốt. Xem [src/proposers/random_search.py](src/proposers/random_search.py).
- [x] Tích hợp Optuna với TPE trên cùng các lựa chọn và miền hyperparameter. Xem [src/proposers/optuna_search.py](src/proposers/optuna_search.py).
- [x] Công bố số lượt khởi tạo của TPE, bảo đảm phù hợp ngân sách thử nghiệm nhỏ. n_startup_trials=5 trên budget 20; tính các trial thành công, lỗi được ghi FAIL.
- [x] Chạy thử mỗi baseline khoảng 10–20 experiment trên dataset phát triển. Pilot sau sửa: 20 lượt/phương pháp trên Breast Cancer; pilot Adult trước sửa giữ làm lịch sử.
- [x] Đo thời gian mỗi experiment và tổng thời gian; giới hạn CV/model n_jobs=1 và BLAS/OpenMP một luồng. Số đo pilot review phục vụ kiểm tra vận hành, không so sánh tốc độ.
- [x] Chốt timeout 120 giây từ số liệu pilot; giữ đủ 8 model, không thu hẹp. Xem [EVALUATION_PROTOCOL](docs/EVALUATION_PROTOCOL.md).
- [x] Tạo script đọc log và vẽ đường cong validation tốt nhất. Xem [scripts/plot_best_so_far.py](scripts/plot_best_so_far.py).

**Đầu ra:** hai baseline trên toàn bộ registry, đồ thị best-so-far, bảng thời gian pilot.

**Hoàn thành khi:** hai phương pháp dùng chung runner và chạy đủ một phiên; quy mô thực nghiệm đã được kiểm tra tính khả thi trên MacBook.

**Kết quả nghiệm thu sau rà soát:** Random Search và Optuna TPE chạy thành công 20/20 lượt trên Breast Cancer, best CV macro-F1 = 0,973763 (LR lượt đầu). 108 test đạt; timeout bằng worker process được kiểm tra bằng fixture chặn. Phiên chạy tách log và có manifest. Adult đã được xem performance trong pilot cũ; số liệu cũ không dùng thay baseline đã sửa.

<a id="tuan-4"></a>
### Tuần 4 — Agent phiên bản đầu

**Mục tiêu:** hoàn thành vòng lặp tự động từ đề xuất đến nhận kết quả.

- [x] Định nghĩa trạng thái gửi cho LLM: thông tin dữ liệu train, kết quả hiện có, hành động hợp lệ và ngân sách.
- [x] Định nghĩa đầu ra gồm quan sát có tham chiếu log, giả thuyết, lựa chọn hành động/cấu hình, kỳ vọng và kế hoạch có điều kiện sau kết quả.
- [x] Viết prompt đầu tiên và tích hợp API; lưu model identifier cùng thiết lập gọi model.
- [x] Kiểm tra cấu hình do LLM đề xuất trước khi xây pipeline.
- [x] Nối vòng lặp đề xuất → thực thi → ghi kết quả → cập nhật trạng thái.
- [x] Thêm giới hạn retry cho lỗi API/đầu ra không hợp lệ và cách dừng có kiểm soát.
- [x] Ghi số lần gọi, token, thời gian quyết định và thông tin cần để tính chi phí API.
- [x] Chạy phiên 10 experiment trên dataset phát triển, sửa lỗi tích hợp.

**Đầu ra:** Agent phiên bản đầu và log một phiên hoàn chỉnh.

**Hoàn thành khi:** phiên 10 lượt kết thúc mà không phải sửa cấu hình hoặc mã thủ công giữa chừng; mọi đề xuất và kết quả được lưu.

**Kết quả nghiệm thu 11/10/2026:** API OpenAI thật (`gpt-4o-mini-2024-07-18`), 1 LR cố định + 9 lượt do LLM chọn, 10/10 thành công; 43.955 token, toàn phiên 47,738 giây. Log quyết định/kết quả/API liên kết bằng ID; 143 test đạt. Best CV macro-F1 = 0,973763 từ LR ban đầu, chưa cải thiện; không tính test score. Xem [báo cáo 009](reports/009-week4-llm-agent.md) và [bằng chứng](artifacts/week4/verification.json). Memory/resume và kiểm tra số liệu reasoning tiếp tục tuần 5.

<a id="tuan-5"></a>
### Tuần 5 — Feedback, memory và tiếp tục phiên

**Mục tiêu:** Agent sử dụng được lịch sử và các tín hiệu chẩn đoán có thể kiểm tra.

- [x] Bổ sung điểm train/validation, độ dao động giữa fold, confusion matrix và thời gian chạy vào feedback.
- [x] Tổng hợp lịch sử gồm cấu hình tốt nhất, các lần gần nhất, lỗi và ngân sách còn lại; giới hạn độ dài đầu vào.
- [x] Lưu giả thuyết trước khi chạy, đối chiếu kết quả và cập nhật kế hoạch; không thực thi mù toàn bộ chuỗi được đề xuất từ đầu.
- [x] Kiểm tra tham chiếu experiment/metric trong căn cứ có cấu trúc của Agent; phân biệt số liệu có thật với suy đoán về nguyên nhân.
- [x] Nhận diện đề xuất trùng, quy định cách xử lý và ghi nhận số lần trùng.
- [x] Lưu trạng thái để có thể tiếp tục phiên bị ngắt mà không mất lịch sử.
- [x] Chạy phiên 20 lượt trên dataset phát triển và kiểm tra tiếp tục phiên.
- [x] Ghi lại một vài ví dụ Agent đổi model, chỉnh tham số hoặc xử lý mất cân bằng lớp; phân biệt căn cứ có số liệu với nhận định chưa kiểm chứng.

**Đầu ra:** memory có cấu trúc, phiên 20 lượt và các ví dụ quyết định để phân tích.

**Hoàn thành khi:** truy vết được mỗi quyết định về kết quả đã quan sát; phiên có thể tiếp tục từ trạng thái đã lưu; Agent không được nhận dữ liệu test.

**Kết quả nghiệm thu 16/10/2026:** prompt `week5-v2`, 20/20 ML experiment thành công; dừng ở lượt 8 rồi resume bằng process mới, giữ nguyên tám kết quả cũ. Đối chiếu 51 claim, chặn/sửa một cấu hình trùng; 164 test đạt. Pilot đầu 17/20 thành công được giữ riêng và đã dẫn đến siết schema. Best CV bản hiện hành 0,973763 từ LR ban đầu; phát hiện diễn giải sai về `C`, chưa chứng minh reasoning đúng hoặc vượt baseline. [Bằng chứng](artifacts/week5/verification.json), [hướng dẫn](docs/MEMORY_AND_RESUME.md), [báo cáo 010](reports/010-week5-memory-feedback-resume.md).

<a id="tuan-6"></a>
### Tuần 6 — Hoàn thiện và đóng băng hệ thống

**Mục tiêu:** chuẩn bị hệ thống cố định để benchmark không bị ảnh hưởng bởi việc sửa chiến lược giữa chừng.

- [x] Làm baseline theo luật đơn giản trên cùng action space và ghi rõ các luật.
- [x] Làm ablation LLM không nhận điểm số/chẩn đoán của experiment trước; vẫn nhận thông tin dữ liệu, ngân sách và cấu hình đã thử.
- [x] Kiểm thử không lộ feedback qua memory, schema động hoặc retry của ablation theo [giao thức](docs/EVALUATION_PROTOCOL.md#điều-kiện-cần-kiểm-chứng-trước-benchmark-tuần-6).
- [x] Kiểm tra mọi phương pháp dùng cùng runner, folds, giới hạn tài nguyên và ngân sách.
- [x] Chốt cách khởi tạo, tính experiment lỗi/timeout, xử lý đề xuất trùng và giới hạn retry.
- [x] Chốt giữ nguyên preprocessing, không thêm feature selection trong bản benchmark này.
- [x] Chạy thử quy trình benchmark đầy đủ với ngân sách nhỏ trên dataset phát triển.
- [x] Hoàn thiện script chạy theo dataset/phương pháp/seed, tiếp tục run và tổng hợp log.
- [x] Chốt code, prompt, model snapshot, dependencies, search space, metric, folds và seed; lưu archive phiên bản cùng manifest SHA-256.
- [x] Chốt rubric phân tích chuỗi quyết định: tính đúng của bằng chứng, cập nhật giả thuyết, khám phá/khai thác và phản ứng khi experiment thất bại.
- [x] Tách điểm hợp lệ/schema khỏi đánh giá lập luận; chốt cách chọn ca, giới hạn API/token và kiểm thử chọn incumbent/refit/test trước benchmark.

**Đầu ra:** phiên bản đóng băng, giao thức đánh giá chính thức và script benchmark.

**Hoàn thành khi:** có thể bắt đầu benchmark mà không còn phải quyết định các quy tắc đánh giá cốt lõi. Sau mốc này không thêm tính năng vào đợt đánh giá chính.

**Nghiệm thu:** 196 test đạt; pilot Breast Cancer 5 phương pháp × 6 lượt, resume 3→6, 30/30 ML và 5/5 refit/test thành công. [Báo cáo tuần 6](reports/weekly/WEEK_06.md), [báo cáo kỹ thuật 012](reports/012-week6-benchmark-freeze.md).

<a id="tuan-7"></a>
### Tuần 7 — Chạy benchmark chính

**Điều chỉnh 03/11/2026 — target phải có lời giải:** đã có ba target Spambase từ cấu hình công khai hợp lệ, 12 kết quả ML và gate kiểm chứng; [báo cáo 022](reports/022-attainable-target-evidence.md). Tạm ngừng áp policy cũ cho task mới vì các target tổng hợp trước chưa được chứng minh khả thi. Cần thêm dataset, tách hiệu chỉnh/xác nhận và đo lại ngân sách trước benchmark. Không coi ba split là ba dataset; không điều chỉnh prompt từ reference CV Spambase.

- [x] Có bước kiểm tra target bằng cấu hình trong registry, cùng dữ liệu/fold/metric; bằng chứng ban đầu trên Spambase.
- [x] Mở rộng nguồn và đo witness trên 11 dataset: 78/78 ML thành công, 28 target có lời giải và 33 maximize; phân vai trò dự kiến 5 dataset hiệu chỉnh / 6 xác nhận trước đo local. [Báo cáo 023](reports/023-grounded-task-suite.md), cập nhật 04/11/2026.
- [x] Khóa phân nhóm và bộ case mức pilot: 31 target có witness + 33 maximize, đủ sáu nhóm ở hiệu chỉnh/xác nhận; ranh giới tính trên hiệu chỉnh, không loại p > 0,40. [Báo cáo 024](reports/024-grounded-case-groups.md), 05/11/2026. Một số nhóm chỉ có một dataset; chưa xác nhận Agent/ngân sách hoặc độ phủ tổng quát.
- [x] Tích hợp runner mới: kiểm tra offline 64 case, 30 test đạt; probe MAGIC đạt target với 1 API call, 0,00312575 USD theo usage; resume không gọi lại/train lại. [Báo cáo 025](reports/025-grounded-runner-and-cost-control.md), 05/11/2026.
- [x] Làm rõ context khởi tạo bằng runtime v2/schema `initial_baseline`; 35 test đạt, sáu quyết định đầu thực tế không còn lỗi gán tiền nhiệm cho LR đầu tiên. Giữ nguyên nguồn phiên v1. [Báo cáo 026](reports/026-grounded-budget-stage-one.md).
- [x] Chạy giai đoạn chẩn đoán sáu nhóm / năm dataset hiệu chỉnh: 29/29 ML mới thành công, 29 API call, 0,098651 USD; 3/4 target đạt, hai maximize cải thiện. Đợt mới được duyệt riêng 5 USD ngày 05/11, tổng gồm probe 0,10177675 USD.
- [x] Runner hiệu chỉnh v4 thêm protocol cố định, typed conditional plan, latest-test binding và diff cấu hình do Python tính; 48 test và audit 69 quyết định/261 claim. Giữ giới hạn kiểm tra văn bản tự do, ghi lỗi validator v3 và chi phí đầy đủ. [Báo cáo 027](reports/027-protocol-repair-and-grounded-trajectories.md).
- [x] Sáu quỹ đạo v4: 4/4 target đạt, hai maximize hoàn tất 24 kết quả/phiên; 68/68 ML mới thành công, 0,28429445 USD theo usage. Tổng bảo thủ đợt mới 0,72979175 USD, còn 4,27020825 USD. Mới một case/nhóm, chưa xác nhận trần.
- [x] Chốt sáu trần vận hành cho bộ task có witness: 18 case hiệu chỉnh (một gián đoạn), 13 xác nhận trên dataset riêng; chất lượng và giới hạn báo riêng. [Báo cáo 028](reports/028-grounded-budget-ceilings.md), 13/11/2026. Chưa chạy benchmark chính.
- [x] Chọn LLM trong sáu trần: GPT-5 mini low đứng đầu ba cấu hình/sáu case theo tiêu chí đã khóa; 12 phiên mới, 120/120 ML thành công, 0,345004 USD usage. Tổng bảo thủ đợt 2,343092/5 USD. [Báo cáo 029](reports/029-llm-selection-under-caps.md), 14/11/2026. Đây là sàng lọc, chưa chạy benchmark chính.
- [ ] Hoàn tất benchmark chính `main-benchmark-v1`: 45 phiên KC2/Blood Transfusion/QSAR × ba seed × năm phương pháp, refit/test sau khi mọi search hoàn tất, audit và rubric. [Giao thức đã khóa](docs/MAIN_BENCHMARK_PROTOCOL.md), 14/11/2026; đang chạy, chưa ghi nhận hoàn thành.

**Báo cáo tiến độ gửi giảng viên:** [Tuần 7 — hiệu chỉnh ngân sách trước benchmark](reports/weekly/WEEK_07.md), ngày 01/11/2026. Đây là tiến độ theo điều chỉnh thực tế; chưa đánh dấu hoàn thành benchmark chính.

**Chốt hiệu chỉnh 01/11/2026:** hoàn tất 36 case hiệu chỉnh + đánh giá 18 case xác nhận (2 gián đoạn được giữ trong mẫu số); có trần vận hành cho sáu nhóm và trạng thái chất lượng riêng. Tổng usage 4.343428 USD, trong giới hạn 5 USD. [Bảng trần](docs/BUDGET_POLICY.md), [báo cáo 021](reports/021-six-group-budget-ceilings.md). Benchmark chính chưa chạy.

**Điều chỉnh sau feedback 27/10/2026:** xây dựng lại chính sách trần theo mục tiêu/metadata đầu vào, một LLM hiệu chỉnh, ưu tiên chất lượng và cho phép đổi model có kiểm chứng. Ngân sách đợt mới tối đa 5 USD; tách bộ hiệu chỉnh và xác nhận. Tại thời điểm đó chưa chốt trần hoặc chạy benchmark chính; kết quả chốt lịch sử ở mục 01/11 phía trên, đã tạm ngừng áp dụng theo cập nhật 03/11. [Giao thức](docs/REQUEST_BUDGET_STUDY.md), [báo cáo tiến trình 020](reports/020-request-policy-quality-first.md).

**Cập nhật 27/10/2026:** đã đi qua 48 phiên calibration (47 hoàn tất, một gián đoạn) và bốn phiên xác nhận 20 lượt, tổng bảo vệ dưới 1 USD. Đã có khuyến nghị trần tạm thời theo phạm vi yêu cầu; chưa chạy benchmark chính. [Báo cáo 019](reports/019-diverse-budget-calibration.md) ghi số liệu và giới hạn kết luận; không đánh dấu hoàn thành tuần 7 từ phép thử này.

**Điều chỉnh 25/10/2026:** ưu tiên ngân sách theo yêu cầu tối ưu của cả phiên → lựa chọn LLM → chốt benchmark. [Khảo sát nguồn bên ngoài](docs/BUDGET_POLICY.md) đề xuất các mức để kiểm chứng, chưa gán USD theo độ khó hoặc phê duyệt chi. Tạm dừng triển khai benchmark theo cấu hình cũ; chưa hoàn thành tuần 7. [Báo cáo 018](reports/018-budget-policy-research.md).

**Cập nhật 23/10/2026:** đã chạy hai phiên đo chi phí trên Breast Cancer theo yêu cầu người dùng; tổng API ước tính 0,0381282 USD. Chưa chạy ma trận chính, chờ quyết định ngân sách; [báo cáo 013](reports/013-week7-cost-probe.md).

**Rà soát sau phép đo:** đã phân tích offline 44 request, xác định phần lặp trong memory/schema và phí đề xuất trùng. Ưu tiên kiểm tra phiên bản request gọn hơn trước khi chốt ngân sách benchmark; chưa thay bản đóng băng hoặc gọi thêm LLM. [Báo cáo 014](reports/014-llm-cost-architecture-review.md).

**Mục tiêu:** thu thập dữ liệu thực nghiệm đầy đủ và nhất quán.

- [x] Chạy các phương pháp trên ba dataset đánh giá theo ma trận đã chốt.
- [x] Thực hiện ba lần lặp với seed/split tương ứng giữa các phương pháp.
- [x] Lưu log, cấu hình tốt nhất, metrics, trạng thái lỗi, thời gian và API usage.
- [x] Theo dõi các run thiếu hoặc gián đoạn; phân biệt lỗi hạ tầng với lỗi của phương pháp.
- [x] Không chỉnh prompt/chiến lược dựa trên kết quả benchmark đang xuất hiện.
- [x] Nếu phát hiện lỗi triển khai, ghi rõ thay đổi và chạy lại các kết quả bị ảnh hưởng dưới cùng phiên bản sửa.
- [x] Tổng hợp bảng kết quả tự động; lưu bản sao các artifact quan trọng.

**Đầu ra:** phần lớn hoặc toàn bộ ma trận benchmark, bảng tiến độ run và dữ liệu thô.

**Hoàn thành khi:** mỗi run có định danh và trạng thái rõ ràng; các run còn thiếu có danh sách và lý do cụ thể để hoàn tất ở tuần 8.

<a id="tuan-8"></a>
### Tuần 8 — Phân tích kết quả và kiểm tra kết luận

**Mục tiêu:** trả lời câu hỏi nghiên cứu bằng số liệu và các trường hợp cụ thể.

Đã có [báo cáo kết quả](reports/030-main-benchmark-results.md). Run gián đoạn được đóng có lý do, không tự gọi lại API; rubric là AI hỗ trợ đọc, chưa có chấm độc lập. Đã có đường cong theo lượt và thời gian thành phần trong CSV; chưa đánh dấu đồ thị thời gian thực tế hoàn tất.

- [x] Hoàn tất những run còn thiếu hoặc phải chạy lại do lỗi đã xác nhận.
- [ ] So sánh best validation score tại mốc 5, 10 và 20 experiment.
- [ ] Vẽ đường cong best-so-far theo số experiment và thời gian thực tế.
- [x] Báo cáo trung bình, độ dao động và kết quả từng dataset; không chỉ chọn run tốt nhất.
- [x] So sánh Agent đầy đủ với baseline theo luật và ablation không feedback.
- [x] Phân tích cách Agent sử dụng bằng chứng và thay đổi kế hoạch qua các bước; không dùng độ dài lời giải thích hoặc số model đã thử làm bằng chứng chất lượng reasoning.
- [x] Với mỗi run, chọn cấu hình bằng validation, fit lại trên phần dữ liệu phát triển và đánh giá trên test đã giữ riêng.
- [ ] Phân tích thời gian train, thời gian quyết định, chi phí API, lỗi và đề xuất trùng.
- [x] Phân tích ít nhất một trường hợp Agent hữu ích và một trường hợp thất bại hoặc không cải thiện nếu có trong dữ liệu thực nghiệm.
- [x] Viết kết luận và giới hạn; không khẳng định ưu thế tổng quát từ ba dataset và ba lần lặp.

**Đầu ra:** bảng, đồ thị, test score, phân tích ablation và phần kết quả/thảo luận của báo cáo.

**Hoàn thành khi:** mỗi kết luận chính có số liệu hoặc trường hợp minh họa hỗ trợ; nêu rõ chi phí và giới hạn của kết quả.

<a id="tuan-9"></a>
### Tuần 9 — Demo và báo cáo

**Mục tiêu:** trình bày hệ thống và kết quả để người khác hiểu và kiểm tra được.

- [x] Làm dashboard tối giản hiển thị cấu hình, metrics, quyết định, ngân sách và đồ thị tiến độ.
- [x] Chuẩn bị demo ngắn trên dataset phát triển; cho phép xem lại phiên đã lưu.
- [x] Hoàn thiện bản nháp báo cáo: bài toán, tài liệu liên quan, phương pháp, thực nghiệm, kết quả, giới hạn và hướng phát triển.
- [x] Mô tả rõ đóng góp của project và những thành phần sử dụng từ thư viện/API.
- [x] Viết hướng dẫn cài đặt, cấu hình môi trường, chạy Agent, chạy baseline và tái tạo bảng/đồ thị.
- [x] Rà soát các artifact cần bàn giao và cách truy cập dữ liệu.

**Đầu ra:** dashboard, kịch bản demo, bản nháp báo cáo đầy đủ và hướng dẫn sử dụng.

**Hoàn thành khi:** người đọc có thể hiểu một phiên Agent và đối chiếu các kết luận trong báo cáo với log/kết quả.

<a id="tuan-10"></a>
### Tuần 10 — Kiểm tra bàn giao và bảo vệ

**Mục tiêu:** sản phẩm ổn định, có thể tái lập và trình bày trong thời gian cho phép.

- [x] Cài đặt và chạy Studio từ môi trường Python sạch, kiểm tra qua HTTP. [Báo cáo 076](reports/076-studio-reliability-and-recovery.md)
- [x] Chạy một phiên ngắn của Agent và baseline; tái tạo bảng/đồ thị từ kết quả đã lưu.
- [x] Kiểm tra dependency, đường dẫn, biến môi trường và thông báo lỗi cần thiết.
- [x] Đối chiếu số liệu giữa báo cáo, slide, dashboard và artifact.
- [x] Hoàn thiện báo cáo, trích dẫn, slide và danh sách giới hạn của nghiên cứu.
- [x] Quay video demo dự phòng, giữ một phiên kết quả có thể xem offline.
- [x] Chọn và chạy thử hai CSV cho buổi bảo vệ. Đã kiểm tra cả hai gói mô hình và [48 lượt xem lại](docs/defense/bao-ve/Xem-lai-demo.html). [Báo cáo 104](reports/104-live-demo-datasets.md)
- [ ] Tập trả lời trực tiếp với giảng viên theo [kịch bản và hỏi đáp](docs/defense/bao-ve/DEMO.md), gồm các câu hỏi tại sao dùng Agent, so sánh có công bằng không, feedback giúp gì, vì sao Agent có thể thua Optuna và chi phí API có đáng không.
- [x] Rà soát repo trước bàn giao; giữ API key và dữ liệu không được phép công khai ngoài repo.

**Đầu ra:** repo, báo cáo, slide, video và demo sẵn sàng bàn giao.

**Hoàn thành khi:** có thể chạy demo và kiểm tra kết quả theo tài liệu; không còn lỗi quan trọng cản trở bàn giao. Không thêm tính năng mới trong tuần này.

## 4. Giao thức đánh giá dự kiến

Rà soát ngân sách và không gian lựa chọn ở tuần 3, đóng băng giao thức ở tuần 6. Đo thời gian phục vụ báo cáo chi phí và lịch chạy; lựa chọn ngân sách phải gắn với câu hỏi về hiệu quả lập kế hoạch.

### Dữ liệu và ngân sách

- Danh sách và nguồn hiện hành: [docs/DATASETS.md](docs/DATASETS.md). Ưu tiên độ phù hợp và khả năng tái lập, không giới hạn ở Kaggle.
- Một dataset phát triển để debug, sửa prompt và kiểm tra quy trình.
- Ba dataset đánh giá có đặc điểm khác nhau về loại feature, số chiều và tỷ lệ lớp; không dùng kết quả của chúng để tiếp tục chỉnh prompt.
- Giữ riêng khoảng 20% làm test; tìm kiếm bằng 3-fold CV trên phần còn lại. Sau kiểm tra tuần 1, dùng StratifiedGroupKFold để giữ các dòng X giống hệt trong cùng nhóm; seed 42/137/2026. Chi tiết ở [giao thức](docs/EVALUATION_PROTOCOL.md).
- Preprocessing được fit bên trong từng fold; test không tham gia lựa chọn cấu hình hay cung cấp feedback cho Agent.
- Một experiment là một cấu hình pipeline được đánh giá qua toàn bộ các fold, không phải một lần fit riêng lẻ.
- Ngân sách dự kiến 20 experiment/phiên; đọc kết quả trung gian ở mốc 5 và 10 từ cùng phiên.
- Không ép Agent thử hết 8 model trước khi tuning. Ngân sách nhỏ là điều kiện nghiên cứu, chưa phải bằng chứng đánh giá toàn diện; nếu bổ sung mốc 30/40 lượt, chốt trước benchmark và áp dụng cho mọi phương pháp.
- Ba lần lặp; dùng seed và split tương ứng cho các phương pháp trong mỗi lần lặp.
- Quy mô dự kiến: **3 dataset × 3 lần lặp × 5 phương pháp × 20 experiment = 900 experiment**, tương đương khoảng **2.700 lần fit** với 3-fold CV, chưa gồm chạy thử và fit cấu hình cuối.
- Nếu cần điều chỉnh lịch hoặc quy mô chạy, ghi tác động lên thiết kế đánh giá; giữ độ đa dạng model và các lần lặp, không âm thầm thay search space cho riêng Agent hoặc baseline.

### Các phương pháp

| Phương pháp | Vai trò |
| --- | --- |
| Random Search | Đối chứng thử cấu hình ngẫu nhiên |
| Optuna TPE | Đối chứng tìm kiếm thích nghi |
| Agent theo luật | Kiểm tra các quy tắc ML đơn giản có đủ hay không |
| LLM Agent đầy đủ | Phương pháp chính có feedback và lịch sử |
| LLM không feedback kết quả | Ablation đo đóng góp của điểm số và chẩn đoán trước đó |

Các phương pháp cùng có quyền chọn model/preprocessing/hyperparameter trong action space. Khác biệt về thông tin mà bộ đề xuất sử dụng phải được mô tả rõ, đặc biệt giữa scalar objective của Optuna và chẩn đoán bổ sung của Agent.

### Chỉ số

| Nhóm | Chỉ số |
| --- | --- |
| Chất lượng tìm kiếm | Macro-F1 validation làm chính; balanced accuracy làm phụ |
| Hiệu quả ngân sách | Best-so-far tại 5/10/20 lượt và đường cong theo số experiment |
| Tổng quát hóa | Test score của cấu hình cuối chọn bằng validation |
| Chi phí | Training time, tổng thời gian, thời gian quyết định, token và phí API |
| Độ tin cậy | Số/tỷ lệ đề xuất không hợp lệ, lỗi, timeout, trùng và retry |
| Giá trị feedback | Chênh lệch giữa Agent đầy đủ và ablation |
| Phân tích kế hoạch | Căn cứ đúng log, giả thuyết được đối chiếu kết quả, cập nhật quyết định, khám phá/khai thác; dùng rubric đã chốt, không coi lời giải thích là chứng minh reasoning đúng |

Số experiment để đạt ngưỡng hiệu năng là chỉ số phụ tùy chọn. Nếu sử dụng, chốt ngưỡng từng dataset trước benchmark và ghi rõ những run không đạt; không chọn ngưỡng sau khi xem kết quả.

### Quy tắc công bằng và tái lập

- Dùng chung runner, folds, metric, search space, giới hạn luồng CPU và timeout.
- Nếu dùng cấu hình khởi đầu chung, áp dụng cho mọi phương pháp và tính trong ngân sách.
- Experiment đã thực thi nhưng lỗi/timeout vẫn tiêu tốn một lượt.
- Giới hạn retry cho đề xuất không hợp lệ; lưu mọi lần gọi và chi phí, không bỏ qua overhead khi báo cáo.
- Chốt quy tắc chống trùng và cách tính ngân sách thống nhất; không dùng cache để vô tình ưu ái một phương pháp.
- Log đủ phiên bản code, dependencies, dữ liệu, seed, prompt, model identifier và thiết lập gọi API.
- Seed của ML giúp kiểm soát các phần tương ứng; không mặc định API LLM sẽ trả kết quả giống hệt giữa các lần gọi. Giữ phản hồi đã dùng để kiểm tra lại lịch sử.
- Không yêu cầu tất cả quyết định đều cải thiện điểm; phân tích cả bước thử thất bại và giá trị thông tin thu được.
- Không coi lời giải thích của LLM là bằng chứng quyết định hiệu quả; đối chiếu với kết quả thực nghiệm và ablation.

## 5. Mốc ưu tiên và xử lý chậm tiến độ

| Mốc bắt buộc | Ý nghĩa |
| --- | --- |
| Cuối tuần 2 | Experiment runner đáng tin cậy |
| Cuối tuần 4 | Agent chạy từ đầu đến cuối |
| Cuối tuần 6 | Đóng băng để đánh giá |
| Cuối tuần 8 | Có đủ kết quả để viết kết luận |
| Cuối tuần 10 | Có thể bàn giao và bảo vệ |

Nếu chậm, cắt giảm theo thứ tự: **giao diện đẹp → feature selection → resampling → model ngoài danh mục 8 model**. Giữ độ đa dạng lựa chọn, baseline, kiểm tra rò rỉ dữ liệu, các lần lặp và thời gian phân tích.

Nếu API lỗi hoặc vượt ngân sách, lưu trạng thái để tiếp tục và dùng các việc độc lập như baseline, phân tích log, báo cáo để tránh đình trệ. Chốt trần chi phí sau khi đo token ở tuần 4; không thay LLM âm thầm giữa các run của cùng đợt benchmark.

## 6. Checklist bàn giao

- [x] Mã nguồn Agent và experiment runner dùng chung.
- [x] Cấu hình benchmark, dependencies và script tái lập.
- [x] Thông tin dataset, splits/folds và seeds.
- [x] Log quyết định, metrics, thời gian, API usage và cấu hình tốt nhất.
- [x] Bảng/đồ thị so sánh cùng kết quả ablation.
- [x] Báo cáo mô tả phương pháp, kết quả, chi phí và giới hạn.
- [x] Demo, slide và video dự phòng.
- [x] README hướng dẫn người khác cài đặt và chạy.

## 7. Nhật ký thực hiện

### Khởi tạo kế hoạch — 26/09/2026

- Hoàn thành roadmap và quy ước báo cáo: [báo cáo 001](reports/001-roadmap-and-reporting.md).
- Hoàn thành lựa chọn danh sách dataset và đối chiếu tài liệu nguồn: [báo cáo 002](reports/002-dataset-selection.md).
- Điều chỉnh thiết kế theo trọng tâm reasoning/planning: registry 8 model, hành động có kiểm soát và kế hoạch cập nhật qua feedback; xem [báo cáo 003](reports/003-agent-planning-and-model-registry.md). Đây là thay đổi thiết kế, chưa triển khai.
- Tại thời điểm lập kế hoạch ban đầu chưa tải dữ liệu; bước này đã hoàn thành trong đợt nghiệm thu tuần 1 bên dưới.

### Nghiệm thu tuần 1 — 26/09/2026

- Hoàn thành đề cương, tài liệu nền, giao thức ban đầu, đặc tả 8 model và môi trường.
- Đã tải/kiểm tra bốn dataset; điều chỉnh chia tập theo group X trùng, không xóa các mẫu có nhãn khác nhau.
- Chạy smoke test Logistic Regression trên Breast Cancer, xác nhận tái lập và fit preprocessing trong train fold; chưa chạy Agent/benchmark chính.
- [Báo cáo tuần 1 theo mẫu người dùng](reports/weekly/WEEK_01.md); [báo cáo kỹ thuật 004](reports/004-week1-foundation-and-data.md).
- Tuần 2: module dữ liệu/split, schema/validator, pipeline builder và runner chung cho 8 model.

### Rà soát tuần 2–3 — 29/09/2026

- Sửa ranh giới dữ liệu, validator/defaults, vòng đời Optuna, timeout và lưu session; giữ đủ 8 model.
- 108 test đạt; pilot mới 40/40 lượt thành công, có raw log và manifest. Xem [báo cáo 007](reports/007-week2-week3-code-review.md).
- Cập nhật README và tài liệu hiện hành; ghi rõ Adult đã khảo sát trong pilot cũ. Bước tiếp theo là Agent tuần 4.

### Biên soạn báo cáo tuần 2–3 — 02/10/2026

- Lưu bản ngắn theo mẫu gửi giảng viên: [tuần 2](reports/weekly/WEEK_02.md), [tuần 3](reports/weekly/WEEK_03.md).
- Lưu bản giải thích để đọc lại: [báo cáo 008](reports/008-week2-week3-explained.md).
- Báo cáo dựa trên bằng chứng đã kiểm chứng ngày 28–29/09/2026; không có thực nghiệm mới trong đầu việc biên soạn này.

### Tổng hợp báo cáo gửi giảng viên — 04/10/2026

- Gộp kết quả tuần 2–3 theo mẫu ba mục trong [báo cáo tổng hợp](reports/weekly/WEEK_02_03.md).
- Bổ sung pilot Adult 10 lượt/phương pháp trước sửa; giữ rõ pilot Breast Cancer là kết quả đã chạy lại sau sửa lỗi.
- Kế hoạch tiếp theo là tuần 4: tích hợp LLM, đầu ra reasoning/planning và phiên Agent 10 lượt.

### Nghiệm thu tuần 4 — 11/10/2026

- Tích hợp API, schema và vòng lặp Agent; pilot thật 10/10, 143 test đạt. [Báo cáo 009](reports/009-week4-llm-agent.md).

### Làm trước và nghiệm thu tuần 5 — 16/10/2026

- Hoàn thiện memory, kiểm chứng số liệu và resume để dành thời gian nhận/sửa feedback của giảng viên.
- Pilot đầu phát hiện lỗi căn cứ; bản sửa `week5-v2` chạy 20/20, resume sau lượt 8, 164 test đạt. Không mở rộng sang triển khai tuần 6.
- [Báo cáo tuần 5](reports/weekly/WEEK_05.md), [báo cáo kỹ thuật 010](reports/010-week5-memory-feedback-resume.md); giữ cả pilot lỗi và pilot sau sửa để truy vết.

### Rà soát trước tuần 6 — 16/10/2026

- Giữ cấu trúc module và hướng reasoning/planning; sửa đối chiếu cấu hình khi audit/resume và cách tính lượt khi ghi đĩa thất bại.
- Làm rõ yêu cầu chống lộ feedback và đánh giá lập luận; chưa triển khai baseline theo luật/ablation hoặc đánh dấu hoàn thành tuần 6.
- [Báo cáo ngắn 011](reports/011-pre-week6-review.md). Repo tại thời điểm rà soát chưa có commit; cần lưu phiên bản mã trước mốc đóng băng.

### Làm trước và nghiệm thu tuần 6 — 16/10/2026

- Hoàn thiện baseline theo luật, ablation không feedback, journal replay cho baseline, refit/test và bộ chạy ma trận.
- 196 test đạt; pilot API/ML thật 30/30 lượt, 5/5 refit/test; cả năm giữ nguyên kết quả đã commit khi resume.
- Chốt rubric, giới hạn API và bản phát hành archive/checksum; chưa chạy benchmark chính. [Báo cáo tuần 6](reports/weekly/WEEK_06.md), [báo cáo 012](reports/012-week6-benchmark-freeze.md).

### Đo chi phí trước benchmark — 23/10/2026

- Theo yêu cầu mới, chỉ chạy Agent có/không feedback, mỗi phiên 20 lượt trên Breast Cancer; 40/40 ML thành công, 44 response API.
- Tổng chi phí quy đổi usage 0,0381282 USD; dự toán 18 phiên LLM khoảng 0,34 USD nếu mức sử dụng tương tự, chưa phải trần chi phí.
- Chưa chạy benchmark chính hoặc đánh dấu tuần 7 hoàn thành. Chờ người dùng quyết định ngân sách trước khi tiếp tục; [báo cáo 013](reports/013-week7-cost-probe.md).

### Rà soát cách chuẩn bị request — 23/10/2026

- Hoàn tất phân tích offline 44 request; input chiếm 75,9% phí Agent có feedback, ba đề xuất trùng chiếm 13,2%.
- Thử đóng gói giữ nguyên dữ liệu: giảm 19,9% token memory và 33,6% token schema JSON đo local của Agent có feedback; 44/44 kiểm tra khôi phục context và 44/44 kiểm tra schema đạt. Chưa đo mức tiết kiệm API hoặc chất lượng reasoning sau thay đổi.
- Giữ nguyên triển khai đóng băng; cần tối ưu, kiểm tra và pilot có ngân sách trước benchmark. [Báo cáo 014](reports/014-llm-cost-architecture-review.md).

### Chuẩn bị báo cáo tuần 4–6 — 24/10/2026

- Đã chuẩn bị [kịch bản Teams](docs/DEMO_WEEKS_04_06.md) và script đọc/kiểm chứng artifact thật, không gọi thêm API.
- Xác minh lại 10/10 ML tuần 4, 20/20 tuần 5, 30/30 và 5/5 refit/test tuần 6; hash resume/model/archive đạt. Đây là trình bày tiến độ hệ thống, chưa phải kết luận hiệu quả benchmark. [Báo cáo 015](reports/015-week4-6-demo-evidence.md).

### Tập trung minh chứng và đối chiếu công cụ — 24/10/2026

- Rút demo tuần 4–6 về một tài liệu và một lệnh; bổ sung ca quyết định thật và hai phép tiêm lỗi kiểm tra validator.
- Rà lại nguồn công cụ có sẵn, sửa các khẳng định quá mức về tính mới/an toàn/giới hạn Optuna và LLAMBO. [Báo cáo 016](reports/016-focused-demo-and-positioning.md).
- Theo yêu cầu trình bày mới, đã đưa toàn bộ context, số liệu và link minh chứng vào Markdown; giữ file khảo sát hiện có và bỏ yêu cầu chạy terminal khi báo cáo.

Sao chép mẫu này mỗi cuối tuần. Liên kết đến file, kết quả hoặc commit tương ứng khi đã có.

```markdown
### Tuần ... — Ngày ... đến ...

- Đã hoàn thành:
- Đầu ra / đường dẫn / commit:
- Kết quả đo hoặc phát hiện đáng chú ý:
- Vướng mắc:
- Điều chỉnh phạm vi hoặc giao thức và lý do:
- Công việc chuyển sang tuần sau:
```

### Bổ sung literature review theo bài báo — 24/10/2026

- Đối chiếu sáu công trình; làm rõ ReAct/MLAgentBench đã có reasoning và kế hoạch. Phạm vi đóng góp hiện hành là kiểm chứng quyết định ML và đánh giá trong không gian hành động đóng, không nhận việc hiển thị quá trình là tính mới.
- [Literature review](docs/RELATED_WORK.md) và [báo cáo 017](reports/017-literature-review-and-differences.md); không thay trạng thái benchmark/chấm rubric.

## 8. Tài liệu tham khảo ban đầu

- [Optuna: Pythonic Search Space](https://optuna.readthedocs.io/en/stable/tutorial/10_key_features/002_configurations.html) — chọn model và không gian tham số có điều kiện.
- [Optuna: Efficient Optimization Algorithms](https://optuna.readthedocs.io/en/stable/tutorial/10_key_features/003_efficient_optimization_algorithms.html) — các thuật toán tìm kiếm.
- [scikit-learn: Common pitfalls and recommended practices](https://scikit-learn.org/stable/common_pitfalls.html) — pipeline, rò rỉ dữ liệu và tính ngẫu nhiên.
- [auto-sklearn: Manual](https://automl.github.io/auto-sklearn/master/manual.html) — phạm vi AutoML và thông tin lịch sử thực nghiệm.

- 24/10/2026: bổ sung [minh chứng reasoning trong demo tuần 4–6](docs/DEMO_WEEKS_04_06.md) bằng chuỗi quyết định liên tiếp lượt 2–4, gồm lỗi đề xuất trùng và cập nhật kế hoạch chưa nhất quán. Xác nhận cơ chế chạy được; chưa đánh dấu hoàn thành đánh giá chất lượng reasoning hoặc lợi ích feedback. Xem [báo cáo 016](reports/016-focused-demo-and-positioning.md).

### Cập nhật 15/11/2026 — ngân sách v2

- [x] Guard theo request cụ thể, hạch toán usage vượt ước lượng, kiểm thử và replay log: [báo cáo 034](reports/034-request-specific-budget-guard.md).
- [x] Hoàn tất MAGIC/QSAR 24/24, kiểm tra prefix và chi phí, đối chiếu sáu cap ứng viên: [báo cáo 035](reports/035-budget-timeout-recovery.md).
- [x] 16/11: hiệu chỉnh mở rộng Maximize, xác nhận bốn case mới đạt 4/4; chốt A/B 0,089/0,104 USD và lưu sáu cap v2. [Báo cáo 036](reports/036-expanded-budget-confirmation.md). Tổng nghiên cứu 4,22478405/5 USD. Benchmark cũ giữ v1; v2 dành cho các lượt chạy tiếp theo.

### Cập nhật 16/11/2026 — chọn LLM theo trần v2

- [x] Tận dụng benchmark cũ, replay đúng guard v2 và bổ sung phần thiếu: đủ 18 cặp; GPT-5 mini vẫn đứng đầu 76,19/100. [Báo cáo 037](reports/037-llm-selection-under-budget-v2.md).
- [x] Lưu `selected_llm_v2.json`, cập nhật bản trình bày chọn model. Chỉ thêm 4 API response; tổng nghiên cứu 4,24144285/5 USD. Benchmark hệ thống cũ giữ v1.

### Cập nhật 16/11/2026 — so sánh 5 phương pháp theo v2

- [x] Đối chiếu prefix, bổ sung QSAR và khóa/refit cấu hình thay đổi: đủ 45 kết quả, không kết luận Agent hơn TPE. [Báo cáo 038](reports/038-main-benchmark-under-budget-v2.md).
- [x] Cập nhật bảng trình bày, giữ lịch sử v1; tổng nghiên cứu 4,28960485/5 USD.

### Chẩn đoán 16/11/2026 — trước sửa Agent

- [x] Đối chiếu quỹ đạo và CV/test, xác định điểm yếu khám phá/giả định/equivalence: [báo cáo 039](reports/039-agent-planning-diagnostic.md). Chưa triển khai hoặc xác nhận hiệu quả policy mới; không phát sinh API.

### 17/11/2026 — thử nghiệm cải thiện Agent v5

- [x] Sửa khám phá/context/chống tương đương và kiểm chứng 5 ca: Blood test 0,557601 → 0,607048, toàn bộ 2 thắng/1 hòa/2 thua. [Báo cáo 040](reports/040-agent-v5-exploration-experiment.md).
- [x] Lưu đủ log, khóa cấu hình trước refit/test; tổng nghiên cứu 4,71180360/5 USD. Chưa thay Agent chính và chưa xác nhận trên dữ liệu độc lập.

### 17/11/2026 — điều chỉnh tiêu chí thành công

- [x] Chốt yêu cầu chất lượng so với baseline cơ bản, tác dụng feedback và giải thích kiểm chứng được: [báo cáo 041](reports/041-quality-feedback-success-criteria.md). Không sửa điểm benchmark cũ; chưa xác nhận hệ thống đạt mục tiêu mới.

### 17/11/2026 — ưu tiên chất lượng chọn cấu hình

- [x] Khóa và chạy kiểm tra shortlist trên development cho 30 phiên, đánh giá test sau khóa lựa chọn: v5 tăng 3/5, hòa 2/5. [Báo cáo 042](reports/042-development-confirmation-and-feedback-controls.md).
- [x] Bộ dựng context/schema cùng prompt cho ablation đã qua kiểm thử rò rỉ metric; chưa tích hợp vòng chạy live hoặc đo tác dụng feedback độc lập. Không phát sinh API.

### 17/11/2026 — kiểm chứng feedback trên dữ liệu mới

- [x] Khóa ma trận 36 phiên LLM và 27 baseline trên 3 dataset mới × 3 seed; 9/9 LR development thành công, 17 kiểm thử. Người dùng xác nhận chạy đúng trần từng case; tổng hạn mức ma trận 3,564 USD, ledger riêng. [Báo cáo 043](reports/043-independent-feedback-study-preparation.md).
- [x] 18/11: hoàn tất 63 phiên theo điều kiện dừng đã khóa, xác nhận shortlist và 72/72 test hợp lệ; 13/18 phiên có feedback dừng sớm do đầu ra bị từ chối. Chi phí usage 1,87795280 USD, mọi phiên trong trần. [Báo cáo 044](reports/044-independent-feedback-benchmark-results.md).
- [ ] Chất lượng chưa đạt: feedback 0,642065, thấp hơn không feedback 0,652790 và Random 0,655086. Bản sửa ID reflection/alias đã qua 3 kiểm thử offline; chưa tích hợp live hoặc chứng minh cải thiện F1.

### 18/11/2026 — sửa lỗi đầu ra và kiểm tra chọn cấu hình

- [x] Pilot v6: 6/6 phiên đủ 24 lượt, 0 đầu ra bị từ chối; usage 0,37128150 USD, mọi phiên trong trần. [Báo cáo 045](reports/045-agent-validation-and-selection-repair.md).
- [x] Áp shortlist 6 cho 21 lịch sử, khóa rồi audit bằng 2 seed CV khác; v6 feedback 0,635981 → 0,643250, bằng không feedback. Không cập nhật điểm test cũ.
- [ ] Chưa đạt lợi ích riêng của feedback; tiếp tục kiểm tra độ ổn định của tín hiệu đánh giá trong lúc tìm kiếm. Chưa chọn v6 làm bản chính.

### 18/11/2026 — feedback từ nhiều lần chia CV

- [x] Pilot v7 + nối tiếp lỗi: 15/15 phiên đủ 24 cấu hình, cùng phép đo 9-fold cho 5 phương pháp, giữ trần từng phiên. [Báo cáo 046](reports/046-repeated-cv-feedback-repair.md).
- [x] Audit sau khóa lựa chọn: feedback 0,647958, không feedback 0,646486; hơn 2/3 dataset nhưng chênh lệch nhỏ. Usage 0,37234545 USD, không dùng test để chọn.
- [x] 19/11: hoàn tất mở rộng 63 phiên và 72 CV kiểm tra; feedback 0,669681, không feedback 0,672038, Random 0,670002. [Báo cáo 047](reports/047-expanded-feedback-quality-results.md).
- [ ] Mục tiêu lợi ích feedback chưa đạt; giữ nguyên kết quả bất lợi, chưa thay bản chính hoặc tuyên bố thắng baseline cơ bản.

### 19/11/2026 — tổng hợp trước hướng cải thiện tiếp theo

- [x] Tổng hợp đầy đủ phân nhóm, witness/target, cách chốt sáu trần v2, benchmark chọn LLM và kết quả năm phương pháp đến báo cáo 047. [Báo cáo 048](reports/048-comprehensive-budget-model-and-system-results.md).
- Không phát sinh API/ML và chưa triển khai hướng sửa tiếp theo; mục tiêu lợi ích feedback vẫn chưa đạt.

### 19/11/2026 — chẩn đoán và thứ tự cải thiện

- [x] Đối chiếu kết quả, quyết định và baseline; đếm mức khám phá model và 36 quan sát cache TPE từ 63 phiên. Phân biệt lỗi đã thấy với giả thuyết về độ ổn định CV. [Báo cáo 049](reports/049-current-problems-and-improvement-direction.md).
- [ ] Kiểm tra đối chứng và sửa cách sử dụng feedback theo phiên bản mới; thử nghiệm ghép cặp trước khi xác nhận trên dữ liệu chưa dùng sửa. Chưa triển khai hoặc phát sinh API/ML cho hướng này.

### 20/11/2026 — kiểm tra đối chứng và thử bản sửa feedback v8

- [x] Replay 27 baseline; 512 cấu hình hợp lệ từ RandomSampler chính thức; chưa thấy lỗi ánh xạ proposal/kết quả. Chưa thực nghiệm độ nhạy startup/cache TPE.
- [x] Tách latest/incumbent, kiểm tra observation và lỗi trùng có ID; 22 unit test đạt. Probe 18 quyết định/21 response, mọi cấu hình ML thành công; usage 0,05870005 USD, trong trần từng case. [Báo cáo 050](reports/050-feedback-facts-repair-and-controlled-probe.md).
- [ ] Chưa đạt điều kiện mở rộng: v8 feedback đạt điểm đề xuất 0,634383 so với v7 0,593985 và không feedback 0,620325, nhưng cả ba nhánh đều 0/6 bước vượt incumbent. Cần kiểm tra thay đổi cấu hình có căn cứ và khả năng cải thiện tại các trạng thái trước khi chạy benchmark mới; không thay bảng kết quả chính.

### 20/11/2026 — kiểm tra action có thể cải thiện trước khi thử LLM tiếp

- [x] Khóa và đo 134 action CPU tại sáu trạng thái; sau lọc alias số còn 133 action hợp lệ, tìm được cải thiện trên CV ở 4/6 trạng thái. 207 khối ba fold đo mới, 114 dùng lại; 0 lời gọi API. [Báo cáo 051](reports/051-attainable-action-neighborhood-results.md).
- [x] Bộ action lưu tham chiếu và diff thực thi; nhận diện v2 thống nhất số nguyên/số thực ở miền liên tục. 6 kiểm thử đạt; replay 134 kết quả gốc; kiểm tra 63 phiên cũ không thấy duplicate bổ sung do lỗi này.
- [x] Tích hợp lựa chọn action có cấu trúc và thử tác dụng feedback với pool không rò rỉ metric sang nhánh mù; kết quả probe v9 ở báo cáo 052, chưa đạt điều kiện thay Agent chính.

### 21/11/2026 — lựa chọn action có cấu trúc và đối chứng metric

- [x] V9 dựng pool từ lịch sử cấu hình độc lập metric, compile action và diff; 18 kiểm thử đạt. Chạy 24 quyết định/24 ML thành công; kiểm tra 6/6 context không rò rỉ metric. [Báo cáo 052](reports/052-structured-action-selection-results.md).
- [x] Feedback chọn được cải thiện 3/12 quyết định; usage toàn probe 0,06588530 USD, trong trần từng case; replay đủ 24 receipt và cấu hình.
- [ ] Chưa đạt lợi ích feedback: mức tăng incumbent trung bình 0,000136 so với nhánh mù 0,000474; feedback tham chiếu incumbent 12/12. Cần kiểm tra cách chọn mốc/hướng thử, chưa mở rộng benchmark cả phiên hoặc thay bản chính.

### 21/11/2026 — chuẩn bị trình bày tiến độ

- [x] Tạo [bản trình bày 053](reports/053-progress-presentation.md): workflow, dữ liệu và target có căn cứ, sáu trần, chọn LLM, kết quả toàn phiên gần nhất và probe v9; đối chiếu số liệu với artifact, kiểm tra liên kết minh chứng.
- Theo yêu cầu người dùng, tạm dừng phát triển/thực nghiệm để báo cáo. Không phát sinh API/ML; mục tiêu chứng minh lợi ích feedback vẫn chưa đạt, bước tiếp theo được ghi trong báo cáo.
- [x] Bổ sung bản 053 theo phản hồi: giải thích phân nhóm/p/trung vị, ví dụ áp trần; công thức và phép chấm T/G/V từng model; vai trò dữ liệu, cách tính/xác nhận trần và giao thức so sánh. Tính lại điểm ba LLM, đối chiếu điểm chia/cap và hai bảng kết quả với artifact; không thay policy hay kết luận thực nghiệm.
- [x] Thu lại phạm vi bản 053 theo yêu cầu mới: chỉ trình bày phân nhóm → trần → chọn LLM → so 5 phương pháp; thêm mạch kết quả ban đầu → vấn đề/cải tiến → kết quả sau sửa → hướng tiếp. Bỏ workflow/giới thiệu toàn dự án; phân biệt phép so trước/sau cùng CV với các bảng khác dataset/giao thức. Tiếp tục tạm dừng thực nghiệm.

### 22/11/2026 — giải thích nguyên nhân trong báo cáo

- [x] Bổ sung mục 4.3–4.4 bản 053 từ log lần benchmark đầu: độ phủ model/class weight, cặp RF tương đương, đảo thứ hạng CV/test và phiên không feedback chỉ có LR; nối từng vấn đề với hướng sửa và kết quả v5. Tách lỗi đã xác nhận khỏi giả thuyết nhân quả, không lấy lỗi đợt sau giải thích ngược.
- [ ] Cần hiệu chỉnh bổ sung để tách ảnh hưởng dataset khỏi mức target; hiện giữ sáu trần pilot. Sau phát triển phải khóa phiên bản và đánh giá trên các dataset chưa dùng sửa. Đã ghi vào hướng tiếp theo, chưa chạy thêm thực nghiệm/API.
### 22/11/2026 — tiếp tục hiệu chỉnh trần và rubric

- [x] Kiểm tra offline 10 cặp target cùng dataset/seed từ witness cũ; chỉ 3 cặp MAGIC đi qua ranh giới thấp/cao, nhóm B chưa có cặp tương ứng. Triển khai bộ tính first-hit/frontier cân bằng dataset và giữ case chưa đạt trong mẫu. [Báo cáo 054](reports/054-budget-pairing-and-feedback-rubric-v2.md).
- [x] Tạo rubric v2 riêng, giữ rubric/điểm v1; xuất 24 quyết định v9, tách outcome; chấm minh họa 2 phiếu và kiểm tra cấu trúc. 12 quyết định có feedback để chấm F, chưa có prior plan để đánh giá nối tiếp kế hoạch.
- [ ] Bổ sung witness và tập hiệu chỉnh ghép cặp nhiều dataset; khóa agent/giao thức/ma trận live rồi xác nhận cap mới. Chưa kích hoạt trần v3, chưa chạy thêm API/ML.
- [ ] Chấm đầy đủ mẫu theo rubric v2 và kiểm chứng độc lập trên dataset chưa dùng phát triển; không gọi probe một bước là đánh giá reasoning cả phiên.

### 25/11/2026 — witness ghép cặp và giao thức 9 fold

- [x] Sàng lọc thêm nguồn OpenML, loại cấu hình trùng hoặc không tương thích trước khi đo; khóa 12 cấu hình trên 6 dataset × 3 seed. Hoàn tất 54 kết quả 9 fold, kiểm chứng 162 khối 3 fold (111 mới/51 dùng lại), 6 unit test. [Báo cáo 055](reports/055-public-witness-screen-and-matched-targets.md).
- [x] Xác định 12 cặp target có witness trên 4 dataset; chỉ MAGIC seed 42/137 và Breast-w seed 42 đi qua ranh giới cũ. Giữ Madelon thiếu cặp và QSAR không có witness cải thiện trong báo cáo, không tạo target giả.
- [ ] Bổ sung coverage profile B, kiểm tra lại phân tầng trên giao thức đã khóa và tách dataset xác nhận mới trước ma trận API. Chưa gọi LLM, chưa xác định sáu trần v3.

### 26/11/2026 — kiểm tra khả năng sửa ranh giới phân nhóm

- [x] Kiểm tra mọi khoảng ngưỡng trên các cặp witness đã đo: ngưỡng chung ghép đủ ba seed cho tối đa 1 dataset A/0 dataset B. Chỉ thay điểm chia không đáp ứng thiết kế đối chiếu hiện tại. [Báo cáo 056](reports/056-budget-partition-feasibility.md).
- [x] Verifier kiểm tra lại 162 khối/54 tổng hợp; replay Breast-w không fit hoặc sửa dữ liệu; 13 unit test đạt. Không phát sinh API/ML mới.
- [ ] Sửa thiết kế phân tầng/bổ sung witness và tách xác nhận trước khi thu chi phí live; chưa cập nhật cap, chưa gộp nhóm hoặc công bố policy v3.

### 27/11/2026 — giữ sáu nhóm, bổ sung kiểm chứng theo yêu cầu

- [x] Bổ sung 63 kết quả tham chiếu, đối soát toàn bộ 117 kết quả 9 fold/351 khối 3 fold; tách 8 dataset hiệu chỉnh và 7 xác nhận, đủ case thuộc sáu nhóm. 26 kiểm thử đạt. [Báo cáo 057](reports/057-six-group-budget-repair.md).
- [x] Khóa giao thức v4: đo target trên cùng quỹ đạo tối ưu, bộ dừng bên ngoài; giữ case không đạt, cân bằng dataset/seed/target, không cộng khoản tiền cố định. Hai phiên Breast-w/Sonar đầu hoàn tất đủ 24 lượt và đối soát thành công; đã mở giai đoạn hiệu chỉnh tiếp.
- [x] Hoàn tất 24 phiên hiệu chỉnh, khóa trần ứng viên rồi chạy 21 phiên xác nhận; chưa thay sáu trần v2, chưa tuyên bố sáu trần mới đều được xác nhận.
- [x] Đã đóng đủ 24 phiên hiệu chỉnh: 21 phiên đủ 24 lượt, ba phiên dừng tại 23 lượt do giới hạn thu thập. 573 lượt ML, 645 request, usage 1,80053430 USD. Năm nhóm có ứng viên theo tiêu chí 80%; giữ nguyên ba phiên thiếu trong mẫu Maximize A.
- [x] Chuẩn bị và kiểm thử nối tiếp phiên: giữ prefix, chỉ bỏ sự kiện kiểm tra ngân sách không phát sinh request; không thay model/prompt/target/giao thức. Tổng 30 test đạt.
- [x] Đã nhận duyệt dùng giới hạn thu thập 0,104 USD cho A (tổng tối đa 4,680 USD), nối tiếp, khóa bộ trần hoàn chỉnh và mở 21 phiên xác nhận. Giữ ghi nhận giới hạn và lịch sử nối tiếp.
- [x] Người dùng đã yêu cầu làm nốt sau đề xuất giới hạn mới. Nối tiếp đúng ba phiên, thêm ba request/0,01120865 USD usage; đủ 576 lượt hiệu chỉnh. Khóa sáu ứng viên 0,009/0,051/0,012/0,027/0,034/0,038 USD trước khi mở xác nhận. Giữ mốc chờ duyệt ở trên để truy vết lịch sử.
- [x] Audit độc lập dựng lại 648 context, kiểm tra 552 action thực thi/1.656 khối CV và prefix của ba phiên nối tiếp; không gọi API hoặc fit ML trong audit.
- [x] Hoàn tất 21 phiên xác nhận: ba nhóm Target cao A/Target thấp B/Target cao B đạt tiêu chí; Target thấp A/Maximize A/Maximize B chưa đạt. Audit đủ 45 phiên/1.215 request/3.105 khối CV, không gọi API khi audit.
- [x] Khóa điều chỉnh nhỏ nhất đạt 80% trên cả hai tập cũ: Target thấp A 0,011; Maximize A 0,036; Maximize B 0,066 USD. Bộ xác nhận cũ trở thành dữ liệu phát triển đối với ba điều chỉnh, không gọi đó là xác nhận độc lập.
- [x] Kiểm tra chín phiên Banknote/Heart/Climate, ba seed mỗi dataset, tối đa thêm 0,936 USD trong tổng 4,680 USD. Khóa dataset và trần trước API, không tăng tiếp trần theo kết quả đợt này. Chưa chạy lại benchmark chọn model hoặc năm phương pháp.

### 28/11/2026 — hoàn tất sáu trần pilot v4

- [x] Hoàn tất cả chín phiên bổ sung × 24 lượt, nối tiếp ba timeout Heart trong trần cũ và giữ đủ 0,02900175 USD chưa rõ usage. Target thấp A 1/1, Maximize A 5/6, Maximize B 3/3; giữ ca Heart seed 42 không đạt. [Báo cáo 058](reports/058-six-group-cap-validation-results.md).
- [x] Xuất policy v4: Target A 0,011/0,051; Target B 0,012/0,027; Maximize A/B 0,036/0,066 USD. Sáu nhóm đạt tiêu chí pilot ở lần kiểm tra riêng tương ứng; Target thấp A chỉ có một target mới, không khẳng định độ tin cậy thống kê hoặc mọi dữ liệu đều đạt.
- [x] Đối soát toàn đợt 54 phiên/1.296 lượt ML/1.461 request; 3,99658670 USD usage đã biết, 4,28956925 USD tính ngân sách dưới trần 4,680 USD. Audit toàn bộ prefix, context, action và 3.726 khối CV; 14 test bổ sung cùng 2 test giữ tiền timeout đạt.
- [x] Đối chiếu khả năng tận dụng benchmark chọn model với v4 trước khi phát sinh API mới; kết quả ở báo cáo 059. Rubric feedback là đầu việc riêng. Chưa đổi runner mặc định hoặc kết quả benchmark lịch sử.

### 28/11/2026 — đối chiếu khả năng dùng lại benchmark chọn LLM

- [x] Tái lập 18/18 cặp v2; audit 200 response/190 action. Nếu chỉ thay cap: giữ 8 tiền tố, cắt 9, mở thêm 1 từ log; GPT-5 mini 62,37, GPT-4.1 mini 48,96, nano 35,21 điểm. Đây là độ nhạy trên Agent/3-fold cũ, không phải bảng chọn model v4. [Báo cáo 059](reports/059-model-selection-reuse-under-v4.md).
- [x] Kiểm tra phiên bản và lập danh mục 24 phiên GPT-5 mini v7/9-fold trên 8 dataset × 3 seed có thể dùng lại. Giữ T50/G30/V20, nguồn dữ liệu/witness/công cụ; chưa gọi API/train mới hoặc đổi model mặc định.
- [x] Khóa ma trận screening và cách cân bằng mục tiêu trước khi chạy đối chứng; tận dụng phiên v7 phù hợp, bổ sung hai model còn lại cùng giao thức/cap. Chỉ kết luận chọn LLM mới sau bảng điểm chung; đánh giá cuối cần dataset chưa dùng phát triển.

### 29/11/2026 — hoàn tất bổ sung chọn LLM v4

- [x] Khóa ma trận 8 dataset × 3 seed, dùng lại 24 phiên GPT-5 mini và hoàn tất 48 đối chứng cùng v7/9-fold dưới trần v4. Giữ T50/G30/V20, cân bằng nhóm, dataset và seed.
- [x] Audit 72 phiên, 1662 response và 3 request chưa rõ usage. Chọn GPT-5.4 nano low với 74.33/100 trên development. Chi phí mới 2.21043105/2.778 USD. [Báo cáo 060](reports/060-matched-llm-selection-v4.md).
- [ ] Khóa hệ thống, đánh giá feedback theo rubric và xác nhận trên dataset chưa dùng phát triển.

### 29/11/2026 — chốt LLM qua kiểm chứng trên Raisin

- [x] Kiểm chứng hai LLM đứng đầu cùng hai seed trên Raisin và chọn GPT‑5 mini low theo test macro-F1 trung bình 0,860781. Chi phí tính vào ngân sách 0,11624575/0,144 USD. [Báo cáo 061](reports/061-llm-selection-holdout-raisin.md).
- [x] Tổng hợp kết quả kiểm chứng trần, chọn LLM và hướng cải thiện cách Agent dùng feedback vào bản gửi giảng viên. [Báo cáo tuần 9](reports/weekly/WEEK_09.md).

### 29/11/2026 — thử điều chỉnh cách chọn hướng sau feedback

- [x] Đối chiếu 133 cấu hình đã đo. Trong 10 cấu hình nâng CV trung bình, 3 cấu hình tăng ở cả ba lần chia. Bổ sung tóm tắt số lần thử và mức cạnh tranh giữa các họ model. [Báo cáo 062](reports/062-feedback-direction-probe.md).
- [x] Hoàn tất sáu cặp quyết định và CV kiểm tra sau khóa cấu hình. Feedback hơn trung bình 0,007291 macro-F1 với hai thắng lợi ở Haberman, bốn cặp hòa. Chi phí tính vào ngân sách 0,04719250 USD.
- [x] Đối chiếu trực tiếp một lượt tinh chỉnh với một lượt thử họ khác trên sáu lịch sử. Đổi họ có lợi ở Haberman sau 19 lượt. So với luôn tinh chỉnh, chọn theo gợi ý tăng trung bình 0,001454 macro-F1 trên CV kiểm tra. Chi phí API 0 USD. [Báo cáo 063](reports/063-feedback-refine-versus-switch.md).
- [ ] Xác nhận quy tắc đổi họ ở báo cáo 063 trên các lịch sử khác trước khi tích hợp vào cả phiên. Kết quả của phép đối chiếu đó tập trung ở Haberman.

### 03/12/2026 — chuyển feedback thành quyết định phân bổ lượt đo

- [x] Kiểm tra hai cách dùng feedback trong đối chứng ghép cặp trên Rice, HTRU2 và Grid. Phân bổ theo họ model tăng trung bình 0,000922 macro-F1 test. Sàng lọc rồi đo kỹ tăng 0,007406, tập trung ở Grid. Chi phí API tính vào ngân sách 0,05584450 USD. [Báo cáo 064](reports/064-feedback-allocation-and-racing.md).
- [x] Kiểm tra cách sàng lọc bằng hai lần lặp CV trên ba bộ UCI khác. Danh sách vào vòng đo kỹ đổi ở 6/6 cặp. Test giảm trung bình 0,004668 macro-F1, với hai seed Wine Quality đảo thứ hạng so với CV. 11/12 lần gọi có phản hồi hợp lệ. [Báo cáo 065](reports/065-feedback-racing-replication.md).
- [x] Đo với phần xác nhận tách khỏi sàng lọc. 12/12 đề xuất hợp lệ, đổi danh sách ở 6/6 cặp. Test chênh −0,000470, bốn cặp cùng cấu hình cuối. [Báo cáo 066](reports/066-feedback-independent-confirmation.md).
- [x] Đưa feedback vào hai mốc 8 và 16 cấu hình, giữ cùng 24 cấu hình mỗi nhánh. Sáu phiên đổi danh sách khi dùng điểm bằng Python. Bank Marketing tăng 0,005897 macro-F1, hai tập khác hòa. Tiêu chí điểm chưa đạt. [Báo cáo 067](reports/067-feedback-adaptive-search.md).
- [x] Chạy lại trên Iranian Churn và Online Shoppers qua ba seed. Đề xuất hợp lệ 24/24. Cả sáu cặp chọn cùng cấu hình cuối. [Báo cáo 068](reports/068-feedback-customer-data-confirmation.md).
- [x] Xác nhận giá trị feedback ở bước chọn ngưỡng phân loại. Dùng chung model và dự đoán, chọn ngưỡng từ điểm CV, khóa trước test. Sáu cặp trên ba nguồn mới tăng trung bình 0,009795 macro-F1, thắng 5, hòa 1. Đạt cả tiêu chí điểm và truy vết đã khóa. [Báo cáo 069](reports/069-feedback-threshold-confirmation.md).

### 04/12/2026 — đối chứng đầu cuối có và không feedback

- [x] Tích hợp chọn ngưỡng sau 24 cấu hình ML và chạy 18 phiên trên ba nguồn UCI mới. Có feedback tăng 0,078373 macro-F1 test, thắng 8/9 cặp và đạt hai tiêu chí đã khóa. Trình bày cả phép đối chiếu chung ngưỡng và ca truy vết. [Báo cáo 070](reports/070-feedback-full-session-validation.md).
- [x] Xác nhận so sánh năm phương pháp theo cùng giao thức chọn ngưỡng. [Kết quả 079](reports/079-five-methods-studio-holdout.md)
- [x] Kiểm chứng quy tắc giữ ngưỡng 0,50 trên ba bộ mới. Sửa được ca AI4I cũ, nhưng mức tăng độc lập 0,000810 thấp hơn tiêu chí 0,002. Giữ chính sách hiện hành, đã thử sinh phần giải thích định lượng từ số đếm CV. [Báo cáo 071](reports/071-threshold-guard-confirmation.md).

### 04/12/2026 — giao diện giải thích quá trình tối ưu

- [x] Dựng và kiểm tra trang xem lại phiên Maternal seed 42 từ log thực nghiệm. [Báo cáo 072](reports/072-session-replay.md).
- [x] Nối dữ liệu CSV, mục tiêu của người dùng và tiến độ phiên mới vào giao diện. Đã kiểm tra ngày 05/12 trong [báo cáo 073](reports/073-interactive-ml-studio.md).

### 05/12/2026 — dùng thử ML Studio

- [x] Nối tải CSV, lớp dương, bốn chỉ số, hai chế độ mục tiêu, điều kiện phụ và sáu trần v4. Hoàn tất hai phiên qua trình duyệt và kiểm tra lịch sử, kết quả CV/test. [Báo cáo 073](reports/073-interactive-ml-studio.md).
- [x] Tổng hợp [báo cáo tuần 10](reports/weekly/WEEK_10.md) và [bản trình bày cho buổi 06/12](reports/074-week-10-presentation.md) từ kết quả đã đo.

### 08/12/2026 — rà soát trước khi phát triển tiếp

- [x] Đối chiếu mã, kết quả nghiên cứu và luồng Studio, chạy toàn bộ kiểm thử, dọn cache Python và cập nhật hướng dẫn hiện hành. [Báo cáo 075](reports/075-repository-and-evidence-review.md)
- [x] Xử lý test phụ thuộc thứ tự, cài mới bộ phụ thuộc Studio và đối chiếu trạng thái qua HTTP trên CSV Iris. 437/437 test đạt. [Báo cáo 076](reports/076-studio-reliability-and-recovery.md)
- [x] Chấm toàn bộ đề xuất tìm kiếm có phản hồi trong log 070. Có 17 phiếu, một lần gọi lỗi trước khi có đề xuất. [Báo cáo 077](reports/077-feedback-decision-review.md)

### 09/12/2026 — kiểm chứng quyết định sau feedback

- [x] Bổ sung xếp hạng CV, dự báo định lượng và đối chiếu theo họ mô hình trong Studio. Phát lại hai ca sai ở lượt 16 bằng GPT-5 mini. Cả hai quyết định nhận diện đúng cấu hình dẫn đầu và kết quả của kỳ vọng trước. [Báo cáo 078](reports/078-studio-verified-feedback.md)
- [x] Khóa dữ liệu, ứng viên, quy tắc ngưỡng và tiêu chí. Hoàn tất 45/45 phiên trên ba bộ mới. Agent có feedback bằng luật ở 9/9 ca và thấp hơn nhánh ẩn trung bình 0,00535 macro-F1 test. [Báo cáo 079](reports/079-five-methods-studio-holdout.md)
- [x] Chứng minh mức tăng trung bình của Agent có feedback so với Agent ẩn feedback trên dữ liệu xác nhận độc lập, cùng điều kiện tìm kiếm và chọn ngưỡng. Bản 079 chưa đạt; phiên bản nghiên cứu 082 đạt tiêu chí trên ba bộ mới. [Bằng chứng 082](reports/082-feedback-nominated-finalist.md)
- [x] Thử chọn tám cấu hình trực tiếp theo feedback và đối chứng luật có thăm dò. Trên phát triển, tăng 0,00043 so với nhánh ẩn và chỉ dương ở 1/3 bộ. Không đạt tiêu chí chuyển sang xác nhận. [Báo cáo 080](reports/080-direct-feedback-development.md)
- [x] Đo thêm 16 cấu hình cho mỗi ca. Duyệt hết 56 ứng viên giúp CV tăng ở 4/9 ca nhưng validation giảm trung bình 0,00204 macro-F1. [Kết quả theo ca](artifacts/direct_feedback_development/registry_screen/results.json)

### 10/12/2026 — đối chiếu việc sửa kế hoạch sau 16 lượt chung

- [x] Khóa và chấm chín cặp trên validation phát triển. Có feedback thay bằng cấu hình tốt hơn ở 10/15 lần đổi, nhưng cấu hình cuối hòa 8 và thua 1. Đối chiếu từng lượt thay và đủ 27 điểm của ba phương án. [Báo cáo 081](reports/081-matched-feedback-plan-revision.md)
- [x] Kiểm tra hai cấu hình có CV cao nhất trên hai nửa dữ liệu để riêng khi tìm kiếm. Có feedback hơn nhánh ẩn 0,00012 trên phát triển, 1 thắng, 7 hòa, 1 thua. [Kết quả](artifacts/feedback_plan_revision/selection_partition/results.json)
- [x] Thử quyền đề cử trước khi biết điểm trên dữ liệu khác. Phiên bản 082 khóa trực tiếp giao thức và ba nguồn UCI mới trước khi chấm, với phần chọn cuối tách khỏi test. [Kết quả](reports/082-feedback-nominated-finalist.md)

### 10/12/2026 — kiểm chứng phiên bản có quyền đề cử trước khi thử

- [x] Kiểm tra đề cử cấu hình trước khi biết điểm, dùng cùng quy tắc và cùng phần chọn cuối cho hai nhánh. Hoàn tất 18/18 phiên trên German Credit, Climate Simulation Crashes và MiniBooNE. [Giao thức](artifacts/feedback_nominated_finalist/protocol.json)
- [x] Phiên bản nghiên cứu 082 vượt tiêu chí trên test mới. Chênh lệch +0,00522 macro-F1, 2/3 bộ dương, 4 thắng, 2 hòa, 3 thua. Đã đối chiếu dự đoán và đo ảnh hưởng của 15 hàng đặc trưng cực đoan ở MiniBooNE. [Báo cáo 082](reports/082-feedback-nominated-finalist.md)
- [x] So trực tiếp hai bản có feedback trên cùng chín cặp dataset/seed. 079 đạt 0,81854 macro-F1, 082 đạt 0,79565. 082 thắng 5/9 ca nhưng giảm trên hai bộ. [Kết quả và chi phí](reports/083-studio-079-vs-082.md)
- [x] Giữ cách chọn của 079 trong Studio cho chế độ maximize macro-F1. 082 chưa đạt tiêu chí thay thế đã khóa.
- [ ] Kiểm tra độ ổn định của quyết định chọn cấu hình khi huấn luyện lại trên dữ liệu phát triển. Đối chứng ứng viên tiếp theo với 079 trên dữ liệu mới trước khi đổi mặc định.

### 11/12/2026 — nghiệm thu sản phẩm ML Studio

- [x] Rà luồng tải CSV, chọn nhãn và mục tiêu, theo dõi quyết định, xem điểm test và xuất bản ghi. Đã kiểm tra phiên 1 và 24 lượt trên Chromium, bốn trạng thái qua HTTP và hai phiên lịch sử cũ. [Báo cáo 084](reports/084-studio-product-review.md)
- [ ] Quan sát người dùng lần đầu tự đọc bằng chứng, quyết định và kết quả ở một mốc của phiên.

## Kiểm tra tác dụng của feedback khi kết hợp mô hình · 12/12/2026

- [x] Thử ba cách kết hợp, sàng lọc stacking trên 78 ca và khóa phương án trước khi mở 12 bài toán khác. [Báo cáo 085](reports/085-feedback-and-stacking.md)
- [x] Hoàn tất 36 ca × 6 nhánh trên cùng phần chia. Stacking có feedback đạt 0,95074 và ẩn feedback đạt 0,94808. Chạy lại với kế hoạch cũ trong 10 ca đổi hướng cho 6 tăng, 1 hòa, 3 giảm khi đổi.
- [x] Chuyển phiên Studio mới sang GPT‑5.4 nano sau khi GPT‑5 mini ngừng phục vụ. Giữ thuật toán 079 và trần v4 hiện hành.
- [ ] Xác nhận độ ổn định trước khi thay 079. Mức tăng hiện tại so với 079 là 0,00057, chưa đạt 0,002 và chỉ tăng trên 7/12 bộ.

### 12/12/2026 · Bàn giao ML Studio

- [x] Chấm 36 mốc có kế hoạch trước và đối chiếu 108 quyết định khóa sẵn. [Báo cáo 086](reports/086-review-studio-079.md)
- [x] Chạy phiên thật bằng GPT‑5.4 nano và baseline trên cùng dữ liệu. Kiểm tra ZIP bằng CSV không có nhãn, đảo cột. Bổ sung đồ thị và xem lại miễn phí. [Báo cáo 087](reports/087-studio-release.md)
- [x] Chạy lại từ bản sao Git sạch, kiểm tra HTTP, trình duyệt, bảng 079, 085 và hồ sơ rubric. Hoàn thành [tổng kết 088](reports/088-project-handoff.md), slide bản Git `d6326663`, [video](docs/defense/ML-Studio-demo.mp4) và [hỏi đáp](https://github.com/quangdao2k5/AI-Agent-for-Automated-Machine-Learning-Experiment-Planning-and-Optimization/blob/d63266630c015e35daa2da7363944365441153e3/docs/defense/DEMO.md).
- [ ] Ghi nhận trải nghiệm từ người dùng lần đầu. Phần tối ưu tiếp để sau theo quyết định giữ 079.

### Tuần 11 · 07–13/12/2026 · Chuẩn bị báo cáo tiến độ sau tuần 10

- [x] Tổng hợp kết quả demo và các lần thử cải thiện feedback, tách đối chứng có và ẩn feedback khỏi quyết định có thay 079 hay không. [Bản trình bày 089](reports/089-week-11-presentation.md) · [Bản ngắn gửi giảng viên](reports/weekly/WEEK_11.md)
- [ ] Rà lại slide và demo sau khi dùng thử, diễn tập trước buổi báo cáo cuối dự kiến tuần sau.

### 14/12/2026 · Báo cáo cuối học phần

- [x] Hoàn tất báo cáo Project III, biên dịch từ gói nguồn XeLaTeX và kiểm tra bản PDF 31 trang. [Biên bản 090 và tệp bàn giao](reports/090-project-iii-latex.md)

### 15/12/2026 · Phản hồi khi dùng thử ML Studio

- [x] Giải thích trần API, cho phép chọn điểm trên biểu đồ và truy lại căn cứ từng lượt. Kiểm tra trên Banknote, Breast Cancer và các phiên cũ. [Báo cáo 091](reports/091-studio-trial-explanations.md)
- [x] Thêm lựa chọn kiểm chứng từng lượt, đo trên Phoneme và phát lại cả 72 lượt của ba nhánh. GPT tìm được cấu hình tốt nhất ở lượt 17, luật ở lượt 23, cùng Macro-F1 test 0,88479. Giữ 079 mặc định. [Báo cáo 092](reports/092-studio-hypotheses.md)
- [x] So sánh thêm Pumpkin Seeds, PC4 và Taiwanese Bankruptcy trên seed 42. Đã phát lại đủ 216 lượt. Macro-F1 test trung bình của Agent từng lượt đạt 0,82732, 079 đạt 0,81760, luật đạt 0,81842. Giữ 079 mặc định trong khi chờ kiểm tra nhiều seed. [Báo cáo 093](reports/093-studio-three-datasets.md)
- [x] Sau khi xem kết quả 093, chuyển mặc định web và API sang kiểm chứng từng lượt. Giữ nguyên sáu mức trần và tùy chọn 079. Kiểm tra phiên mẫu, hai cách chạy và xuất mô hình khi dừng theo ngân sách. [Báo cáo 094](reports/094-studio-default.md)
- [x] Đồng nhất báo cáo, PowerPoint, PDF slide và kịch bản 7 phút theo phiên Taiwanese Bankruptcy của v1. [Báo cáo 097](reports/097-defense-alignment.md)
- [x] Trình bày toàn bộ Project III từ bài toán, thiết kế, ngân sách và chọn LLM đến so sánh, cải tiến, demo và giới hạn. [Báo cáo 098](reports/098-project-iii-defense.md)
- [x] Tổng kết phiên bản ML Studio đã chọn, làm rõ logic kiểm chứng từng lượt và kết quả trên ba bộ. [Báo cáo 099](reports/099-project-iii-final.md)
- [x] Tách slide báo cáo và kịch bản demo trực tiếp. Kiểm tra trình tự chuyển lượt 17–19 trên web. [Báo cáo 100](reports/100-presentation-and-live-demo.md)
- [x] Đối chiếu công thức và điểm của ba LLM, giải thích lựa chọn sau kiểm chứng trên Raisin ở slide 10–11 và mục 4.4. [Báo cáo 101](reports/101-llm-benchmark-defense.md)
- [x] Đối chiếu 39 mục tiêu, bổ sung Random Search và Optuna TPE trên ba bộ của 093, so sánh năm phương pháp và đồng bộ slide 10, 15–16 với báo cáo cuối kỳ. [Báo cáo 102](reports/102-targets-and-five-methods.md)
- [ ] Để kết luận riêng về tác dụng của phản hồi, đối chứng có và ẩn phản hồi trên dữ liệu mới với nhiều seed, cùng cách tạo cấu hình và chọn ngưỡng.
