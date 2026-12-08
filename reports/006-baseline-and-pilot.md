# 006 — Baseline và pilot tuần 3

**Ngày:** 29/09/2026  
**Liên quan roadmap:** tuần 3  
**Trạng thái:** hoàn thành toàn bộ checklist tuần 3; hai baseline chạy được, timeout đã chốt

## Kết quả chính

Xây xong hai phương pháp đối chứng (Random Search, Optuna TPE) dùng chung session runner, proposer interface, và action space. Pilot trên Breast Cancer (20 exp) và Adult (10 exp) cho kết quả:

| Dataset | Method | Budget | Best F1 | Best model | Tổng thời gian |
| --- | --- | ---: | ---: | --- | ---: |
| Breast Cancer | Random Search | 20 | 0.9738 | logistic_regression | 13.4s |
| Breast Cancer | Optuna TPE | 20 | 0.9738 | logistic_regression | 8.6s |
| Adult | Random Search | 10 | 0.7804 | logistic_regression | 478s* |
| Adult | Optuna TPE | 10 | 0.7836 | hist_gradient_boosting | 43.6s |

\* SVC trên Adult mất 430s ở 1 experiment duy nhất. Đây là lý do cần timeout.

**Quyết định timeout: 120 giây** — bắt được SVC pathological trên dữ liệu lớn, cho phép HGB và các model khác chạy đủ.

## Công việc và quyết định

- **Proposer interface** (`src/proposer.py`): abstract base class với `propose(history, budget_remaining)`, shared initial config (LR C=1 defaults).
- **Random Search** (`src/proposers/random_search.py`): model đều, categorical đều, float log-uniform khi `log=True`, preprocessing đều, class_weight đều.
- **Optuna TPE** (`src/proposers/optuna_search.py`): conditional search space (model → model-specific params), ask/tell interface, 5 startup trials, no pruning.
- **Session runner** (`src/session.py`): vòng lặp propose → validate → check duplicate → run → save. Retry tối đa 3 lần/turn, failed turn ghi nhận. Tích hợp Optuna tell.
- **Timeout 120s** (`src/runner.py`): dùng `signal.SIGALRM` trên macOS. Experiment timeout trả status="timeout".
- **Plot script** (`scripts/plot_best_so_far.py`): đọc JSONL, vẽ best-so-far curves với matplotlib.
- Thêm `optuna>=4,<5` và `matplotlib>=3.8,<4` vào dependencies.

### Phát hiện từ pilot

1. **Breast Cancer quá dễ** — LR default (experiment #1) đã đạt 0.9738, không method nào vượt qua trong 20 lượt. Đồ thị best-so-far phẳng. Dataset này chỉ phù hợp làm dev/debug, không thể hiện sự khác biệt giữa các phương pháp.

2. **SVC trên dữ liệu lớn** — O(n²) complexity khiến SVC mất 430s trên Adult (48K rows). Timeout 120s sẽ cắt trường hợp này ở benchmark chính.

3. **Optuna TPE tìm được HGB 0.7836 > LR 0.7804** trên Adult — cho thấy search có thể cải thiện so với default. Tuy nhiên cần benchmark đầy đủ (3 seeds, 20 lượt) để kết luận.

4. **LR convergence warning** khi scaling="none" trên Adult — hành vi bình thường, LR LBFGS chậm hội tụ khi feature scale khác nhau nhiều.

## Đầu ra

| File | Vai trò |
| --- | --- |
| [src/proposer.py](../src/proposer.py) | Abstract base class cho proposer |
| [src/proposers/random_search.py](../src/proposers/random_search.py) | Random Search proposer |
| [src/proposers/optuna_search.py](../src/proposers/optuna_search.py) | Optuna TPE proposer |
| [src/session.py](../src/session.py) | Session runner |
| [src/runner.py](../src/runner.py) | Runner với timeout 120s |
| [scripts/plot_best_so_far.py](../scripts/plot_best_so_far.py) | Plot best-so-far curves |
| [scripts/run_pilot.py](../scripts/run_pilot.py) | Pilot script |
| [tests/test_proposers.py](../tests/test_proposers.py) | Tests cho proposers |
| [tests/test_session.py](../tests/test_session.py) | Tests cho session runner |
| [artifacts/week3/pilot_results.json](../artifacts/week3/pilot_results.json) | Kết quả pilot (JSON) |
| [artifacts/week3/pilot_best_so_far.png](../artifacts/week3/pilot_best_so_far.png) | Đồ thị best-so-far |

## Kiểm tra và bằng chứng

```bash
# Chạy toàn bộ test suite
.venv/bin/python -m unittest discover -s tests -v
# Kết quả: 77 tests, 0 errors, 0 failures

# Chạy pilot
.venv/bin/python scripts/run_pilot.py
# Random Search: 20 exp, 13.4s, best=0.9738
# Optuna TPE: 20 exp, 8.6s, best=0.9738

# Plot
.venv/bin/python scripts/plot_best_so_far.py --dataset breast_cancer --seed 42
```

### Bảng thời gian pilot (Breast Cancer)

| Model | Mean (s) | Max (s) |
| --- | ---: | ---: |
| logistic_regression | 0.04 | 0.07 |
| decision_tree | 0.03 | 0.04 |
| random_forest | 0.81 | 0.81 |
| extra_trees | 0.32 | 0.61 |
| hist_gradient_boosting | 5.53 | 5.94 |
| svc | 0.05 | 0.05 |
| knn | 0.05 | 0.06 |
| gaussian_nb | 0.03 | 0.03 |

### Bảng thời gian pilot (Adult, 10 exp Random Search)

| Model | Time (s) | Ghi chú |
| --- | ---: | --- |
| logistic_regression | 0.7 | |
| decision_tree | 0.4–1.1 | |
| knn | 2.7–4.3 | |
| extra_trees | 4.4–30.5 | Phụ thuộc n_estimators |
| svc | **432.8** | **Pathological — cần timeout** |

## Hạn chế và việc chưa làm

- Chưa đo bộ nhớ (memory profiling). Quan sát sơ bộ: không có model nào dùng quá nhiều RAM trên MacBook M2 Pro 16GB.
- Pilot Breast Cancer không có sự khác biệt giữa các method — cần dùng 3 dataset benchmark chính (Adult, Credit Default, Spambase) ở tuần 7.
- Optuna TPE chưa được kiểm tra kỹ với conditional search space phức tạp; có thể cần tinh chỉnh cách đồng bộ kết quả.
- Chưa test timeout trên experiment thực tế (chỉ đã triển khai cơ chế).

## Bước tiếp theo

1. **Tuần 4**: Agent phiên bản đầu — prompt LLM, tích hợp API, chạy phiên 10 experiment tự động.
2. Dùng session runner để chạy Agent qua cùng proposer interface.
3. So sánh Agent vs Random Search vs Optuna trên Adult.

