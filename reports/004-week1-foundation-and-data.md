# 004 — Hoàn thành nền tảng tuần 1

**Ngày:** 26/09/2026  
**Liên quan roadmap:** tuần 1 — đề cương, dữ liệu, thiết kế, môi trường và smoke test  
**Trạng thái:** hoàn thành phạm vi tuần 1. Chưa triển khai runner tổng quát, các bộ tìm kiếm hoặc LLM Agent.

## Kết quả chính

Đã tải và kiểm tra bốn dataset UCI, ghi nguồn/checksum và thống kê thực tế; dựng môi trường Python có lockfile; kiểm tra đặc tả tám model với thư viện đã cài; chạy một cấu hình Logistic Regression trên Breast Cancer. Đã hoàn thiện đề cương, tài liệu nền và giao thức đánh giá ban đầu.

## Công việc và quyết định

### Dữ liệu đã kiểm tra

| Dataset | Mẫu | Feature | Nhãn 0 / 1 | Tỷ lệ nhãn 1 | Ô thiếu | Dòng X trùng vượt lần đầu |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Breast Cancer | 569 | 30 | 357 / 212 | 37,26% | 0 | 0 |
| Adult | 48.842 | 14 | 37.155 / 11.687 | 23,93% | 6.465 | 57 |
| Credit Default | 30.000 | 23 | 23.364 / 6.636 | 22,12% | 0 | 56 |
| Spambase | 4.601 | 57 | 2.788 / 1.813 | 39,40% | 0 | 394 |

- Adult có 3.620 dòng chứa ít nhất một giá trị thiếu: workclass 2.799 ô, occupation 2.809 ô, native_country 857 ô. Chuẩn hóa token `?` thành missing, chưa impute toàn bộ dữ liệu.
- Credit Default có mã EDUCATION 0/5/6 và MARRIAGE 0 ngoài các mô tả rút gọn thông thường. Giữ chúng như các category quan sát được; không tự suy diễn hoặc gộp theo target.
- Số nhóm X giống nhau nhưng có nhãn khác nhau: Adult 5, Credit Default 21, Spambase 3. Giữ nguyên nhãn và số dòng.
- Không kết luận mọi dòng giống X là bản ghi lỗi/trùng thực thể. Để hạn chế rò rỉ, chia theo group X giống hệt nhau, thay cho chia phân tầng thông thường.
- Dữ liệu gốc/prepared được lưu local và bỏ qua Git; manifest/checksum/thống kê được lưu trong repo để tái lập.

### Môi trường và thiết kế

- Python 3.11.15; scikit-learn 1.9.1; pandas 2.3.3; NumPy 2.4.6. Dependencies cụ thể nằm trong `uv.lock`.
- Đặc tả tám model có defaults, miền tham số, class weighting và preprocessing trong `configs/experiment_space.json`.
- Đã kiểm tra tên tham số, constructor, defaults trong miền khai báo và hỗ trợ class_weight của cả tám model. Đây chưa phải validator runtime hoặc kiểm tra fit tám model.
- Tạo `.env.example` và loader biến môi trường. Môi trường thực thi hiện chưa có OPENAI_API_KEY/OPENAI_MODEL; chưa gọi API, chưa phát sinh chi phí LLM.
- Lưu mẫu báo cáo tuần đúng ba mục của người dùng; bổ sung yêu cầu vào AGENTS.md.

## Đầu ra

- [Báo cáo tuần 1 để trình bày](weekly/WEEK_01.md) và [mẫu tuần](weekly/TEMPLATE.md).
- [Đề cương](../docs/PROPOSAL.md), [tài liệu nền](../docs/RELATED_WORK.md), [giao thức đánh giá](../docs/EVALUATION_PROTOCOL.md).
- [Đặc tả model](../configs/experiment_space.json), [thiết kế Agent](../docs/AGENT_DESIGN.md), [dữ liệu](../docs/DATASETS.md).
- [Script dữ liệu](../scripts/prepare_data.py), [kiểm tra catalog](../scripts/check_catalog.py), [smoke test](../scripts/week1_smoke.py).
- [Data audit](../artifacts/week1/data_audit.json), [catalog check](../artifacts/week1/catalog_check.json), [kết quả chạy](../artifacts/week1/smoke_results.json), [split phát triển đã lưu](../artifacts/week1/breast_cancer_split_seed42.json).
- [Kiểm tra bàn giao](../artifacts/week1/verification.json): mẫu ba mục, checksum dữ liệu, kết quả unit test, đường dẫn được bỏ qua bởi Git và hash mã nguồn/lockfile.

## Kiểm tra và bằng chứng

| Lệnh | Kết quả thực tế |
| --- | --- |
| `uv sync` | Tạo môi trường và lockfile, cài dependencies thành công |
| `.venv/bin/python scripts/prepare_data.py` | Tải đủ bốn archive, kiểm tra số dòng/feature/nhãn, lưu checksum và profile |
| `.venv/bin/python scripts/check_catalog.py` | 8/8 đặc tả qua kiểm tra constructor/tên tham số/defaults/class weighting |
| `.venv/bin/python scripts/week1_smoke.py` | Kiểm tra 4 dataset × 3 seed; không giao group giữa train/validation/test và mọi fold có hai lớp |
| `.venv/bin/python -m unittest discover -s tests -v` | 3/3 kiểm tra dữ liệu đạt: nhóm X trùng khác nhãn, chuẩn hóa Adult, từ chối target không biết |

Smoke test dùng Breast Cancer, seed 42: 455 mẫu phát triển, 114 mẫu giữ riêng. Chạy median imputation → StandardScaler → LogisticRegression(C=1, max_iter=2000) với 3-fold CV trên 455 mẫu:

| Chỉ số | Kết quả |
| --- | ---: |
| CV macro-F1 từng fold | 0,971509; 0,985965; 0,963815 |
| Trung bình CV macro-F1 | 0,973763 |
| Độ lệch chuẩn giữa fold (ddof=0) | 0,009182 |
| Trung bình train macro-F1 | 0,987012 |
| Trung bình CV balanced accuracy | 0,968745 |

Chạy lại cùng cấu hình/fold cho điểm macro-F1 khớp trong sai số 1e-12. Đã kiểm tra thống kê imputer/scaler khớp dữ liệu train của từng fold. Không tính test score và không train trên ba benchmark chính.

Trong kiểm tra biên, phát hiện parser Adult không xử lý được cột categorical thiếu toàn bộ ở fixture nhỏ. Đã sửa ép kiểu string có hỗ trợ missing trước khi strip; ba kiểm tra sau sửa đều đạt. File chuẩn bị dữ liệu thực tế đã được tạo lại sau sửa.

## Hạn chế và việc chưa làm

- Điểm 0,973763 là smoke test một model trên một dataset phát triển; không phải điểm của Agent hoặc kết quả so sánh phương pháp.
- Chưa có registry thực thi hoàn chỉnh, validator cho đề xuất LLM, runner tổng quát, Random Search, Optuna hoặc Agent.
- Chưa xác minh API key hay model LLM bằng lời gọi thật; sẽ cần cấu hình trước tuần 4.
- Group X chỉ xử lý trùng quan sát được; không loại bỏ mọi phụ thuộc tiềm ẩn giữa các thực thể.
- Metadata/nhãn đã được dùng để kiểm tra dữ liệu và chia tập, nhưng chưa dùng performance benchmark để điều chỉnh chiến lược.
- Tài liệu nền mới ở mức tổng quan; cần khảo sát thêm công trình LLM cho AutoML trước khi khẳng định tính mới.

## Bước tiếp theo

Tuần 2: tách loader và split thành module tái sử dụng, triển khai schema/validator và pipeline builder đủ tám model, xây runner cùng logging/artifact, kiểm tra cấu hình sai và chống rò rỉ dữ liệu. Chưa cần gọi LLM để nghiệm thu runner.
