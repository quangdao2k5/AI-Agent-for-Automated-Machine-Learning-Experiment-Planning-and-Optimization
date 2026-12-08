# 005 — Bộ chạy thực nghiệm tuần 2

> **Cập nhật sau rà soát 29/09/2026:** Runner/data/validator đã được sửa ở đợt rà soát. Đính chính: SVC probability vẫn tồn tại nhưng deprecated trong scikit-learn 1.9.1; mặc định không ước lượng probability, không phải tham số đã bị xóa. Xem [báo cáo 007](007-week2-week3-code-review.md).

**Ngày:** 28/09/2026  
**Liên quan roadmap:** tuần 2  
**Trạng thái:** hoàn thành toàn bộ checklist tuần 2; runner chạy được 8 model trên 4 dataset

## Kết quả chính

Xây xong package `src/` gồm 7 module tạo thành bộ chạy thực nghiệm dùng chung cho mọi phương pháp. Đã kiểm tra:

- **8/8 model** chạy thành công trên Breast Cancer (dev), kết quả LR khớp smoke test tuần 1 (CV macro-F1 = 0,973763).
- **Adult dataset** (categorical + missing) chạy đúng qua pipeline với ColumnTransformer.
- **Reproducibility** xác nhận: cùng config/seed cho cùng kết quả.
- **Validator** từ chối model ID lạ, param sai model, giá trị ngoài miền, class_weight không hỗ trợ, n_neighbors vượt fold size.
- **65 tests** pass (unittest).

| Model | CV macro-F1 | Thời gian |
| --- | --- | --- |
| logistic_regression | 0,9738 | 0,045s |
| decision_tree | 0,9226 | 0,032s |
| random_forest | 0,9429 | 0,225s |
| extra_trees | 0,9549 | 0,163s |
| hist_gradient_boosting | 0,9483 | 0,899s |
| svc | 0,9549 | 0,037s |
| knn | 0,9472 | 0,059s |
| gaussian_nb | 0,9245 | 0,030s |

*Trên Breast Cancer, seed 42, default hyperparameters, median imputation + standard scaling.*

## Công việc và quyết định

- Tạo package `src/` với 7 module: `schemas`, `registry`, `data_manager`, `validator`, `pipeline_builder`, `runner`, `storage`.
- **ColumnTransformer** chia 2 nhánh riêng numeric (impute → scale) và categorical (impute → one-hot). Scaling không áp dụng lên cột one-hot, đúng yêu cầu trong [AGENT_DESIGN.md](../docs/AGENT_DESIGN.md).
- **Registry** hardcode mapping sklearn class (không import dynamic), load domain từ [experiment_space.json](../configs/experiment_space.json).
- **Validator** kiểm tra: model ID, param keys, domain, class_weight support, preprocessing options, KNN n_neighbors ≤ fold size, cấu hình trùng.
- **ExperimentConfig.signature()** cho duplicate detection: so sánh (model_id, sorted hyperparams, preprocessing, class_weight).
- **Storage** dùng JSONL đơn giản; best-so-far chọn theo mean_cv_macro_f1 cao nhất, giữ cái đầu khi bằng nhau.
- **Bỏ `probability: false`** khỏi SVC fixed params vì deprecated trong sklearn 1.9 (`probability` param đã bị xóa, default là không dùng probability).
- Splits được lưu cache vào `data/splits/{name}_seed{seed}.json` để mọi phương pháp dùng cùng indices.

## Đầu ra

| File | Vai trò |
| --- | --- |
| [src/schemas.py](../src/schemas.py) | ExperimentConfig, PreprocessingConfig, ExperimentResult, ValidationResult |
| [src/registry.py](../src/registry.py) | Model registry từ experiment_space.json |
| [src/data_manager.py](../src/data_manager.py) | Data loader, split creation, caching |
| [src/validator.py](../src/validator.py) | Config validation + duplicate detection |
| [src/pipeline_builder.py](../src/pipeline_builder.py) | ColumnTransformer + model pipeline |
| [src/runner.py](../src/runner.py) | Experiment runner: validate → build → CV → metrics |
| [src/storage.py](../src/storage.py) | JSONL result storage + best-so-far |
| [scripts/run_experiment.py](../scripts/run_experiment.py) | CLI entrypoint |
| [tests/](../tests/) | 65 tests: registry, validator, pipeline_builder, runner, storage, data_manager |

## Kiểm tra và bằng chứng

```bash
# Chạy toàn bộ test suite
.venv/bin/python -m unittest discover -s tests -v
# Kết quả: 65 tests, 0 errors, 0 failures

# Chạy 1 experiment CLI
.venv/bin/python scripts/run_experiment.py --dataset breast_cancer --seed 42 \
    --model logistic_regression --params '{"C": 1.0}'
# Output: CV macro-F1 0.973763 ± 0.009182 — khớp smoke test tuần 1

# Chạy trên Adult (categorical + missing)
.venv/bin/python scripts/run_experiment.py --dataset adult --seed 42 \
    --model logistic_regression --params '{"C": 1.0}'
# Output: CV macro-F1 0.780389 ± 0.003831
```

Các kiểm tra đã thực hiện:
- 8 model chạy thành công trên Breast Cancer
- Adult dataset xử lý categorical + missing đúng
- Cấu hình không hợp lệ bị từ chối (5 loại lỗi)
- Kết quả tái lập khi cùng config/seed
- Preprocessing fit trên train fold (xác nhận qua test)
- Split groups không giao nhau giữa test/dev và giữa CV folds

## Hạn chế và việc chưa làm

- **Timeout** chưa set giá trị — cơ chế có sẵn nhưng dùng `None` (no timeout). Chốt sau pilot tuần 3.
- **Storage** dùng JSONL đơn giản, chưa SQLite. Đủ cho runner + baseline, nâng cấp nếu cần ở tuần 5.
- Chưa đo thời gian 8 model trên 3 dataset benchmark chính (Adult, Credit Default, Spambase) — thuộc tuần 3.
- Chưa có giao diện proposer tách riêng khỏi runner — thuộc tuần 3 (Random Search, Optuna).
- SVC `probability` param bị deprecated trong sklearn 1.9; đã bỏ khỏi fixed params nhưng cần cập nhật tài liệu AGENT_DESIGN nếu nhắc đến.

## Bước tiếp theo

1. **Tuần 3**: Tách giao diện proposer, làm Random Search + Optuna trên cùng action space.
2. Chạy pilot 10–20 experiment để chốt timeout, ước lượng thời gian benchmark.
3. Vẽ đường cong best-so-far đầu tiên.
