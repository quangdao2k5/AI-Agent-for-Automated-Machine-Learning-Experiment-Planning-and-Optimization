# 007 — Rà soát và sửa lỗi mã nguồn tuần 2–3

**Ngày:** 2026-09-29  
**Liên quan roadmap:** tuần 2 — runner; tuần 3 — baseline và pilot  
**Trạng thái:** đã sửa các lỗi phát hiện, bổ sung kiểm thử và chạy lại pilot phát triển

## Kết quả chính

Đã sửa những lỗi ảnh hưởng trực tiếp tới tính đúng của thực nghiệm: thống kê gửi Agent chứa cả test, kiểm tra tham số sai kiểu, ghép trial Optuna, nối log nhiều phiên và timeout không bao phủ toàn bộ experiment. Giữ đầy đủ registry 8 model.

**108 test đạt** (trước rà soát: 77). Pilot mới trên Breast Cancer, seed 42: **Random Search 20/20 và Optuna TPE 20/20 thành công**. Hai phương pháp cùng có best CV macro-F1 **0,973763**, từ Logistic Regression lượt đầu. Đây là kiểm tra vận hành; không phải bằng chứng phương pháp nào tốt hơn.

## Công việc và quyết định

| Phát hiện | Cách sửa và ảnh hưởng |
| --- | --- |
| `get_dataset_summary()` trả thống kê toàn bộ snapshot, gồm test | Summary tính riêng development theo seed; test không được đưa vào feedback. Đây là lỗi ở đường cung cấp dữ liệu, chưa có LLM chạy để nhận thông tin này. |
| Group sidecar không được xác minh; cache split thiếu gắn kết với dữ liệu | Tạo group lại từ X đã kiểm tra checksum. Cache gắn hash dữ liệu/protocol/phiên bản sklearn; kiểm tra partition, chỉ số, nhãn và group isolation trước khi sử dụng. |
| Validator chấp nhận `"1.0"`, `True` như số; categorical dùng phép so sánh bỏ qua kiểu | Kiểm tra kiểu, miền và tính hữu hạn. `max_features=1` không bị nhầm với `1.0`; KNN kiểm tra cả defaults với train fold nhỏ nhất. |
| Bỏ tham số dùng defaults thư viện, có thể khác defaults registry; chống trùng bỏ sót cấu hình tương đương | Bổ sung defaults trước dựng pipeline, lưu log và chống trùng. Pipeline cũng kiểm tra cấu hình khi được gọi trực tiếp. |
| Trial LR đầu của Optuna bị thêm với params/distributions rỗng; retry có thể bỏ lại trial RUNNING; lỗi bị gán F1=0 | Dùng enqueue/ask/tell xuyên suốt, ghép theo ID cấu hình; thêm `observe()`/`reject()` chung cho proposer. Lỗi và đề xuất bị từ chối đóng FAIL, không tạo điểm số giả. |
| Chạy lại cùng dataset/method/seed nối kết quả vào log cũ | Tách run_id, từ chối phiên đã tồn tại, tạo manifest bằng cơ chế exclusive creation. Pilot lưu raw log cùng artifact để xem lại và tái lập. |
| Hết retry ghi cấu hình LR giả, thiếu thông tin lý do và thời gian đề xuất | Ghi `config=null`, `failure_stage=proposal`, các lần thử/lý do và thời gian. Kiểm tra dataset/seed của proposer và từng đề xuất. |
| `SIGALRM` làm tròn timeout dưới 1 giây về 0, chỉ dùng ở main thread; phần confusion matrix ở ngoài timeout/catch | Chuyển sang worker process, dừng và thu hồi worker khi hết hạn. Deadline bao gồm khởi tạo, fit và metrics. Lỗi khi thu thập metrics được ghi thành kết quả lỗi. |
| `n_jobs=1` chưa giới hạn BLAS/OpenMP | Thêm threadpoolctl vào dependency trực tiếp, cập nhật lockfile; giới hạn một luồng bên trong runner. |
| CLI có thể báo lỗi nhưng exit 0; script plot đọc log cũ bị trộn | CLI trả mã lỗi phù hợp, kiểm tra JSON/params; plot yêu cầu run_id. Pilot cho chọn dataset/seed/budget/timeout/output và không ghi đè output cũ. |

Cấu trúc `src/`, `scripts/`, `tests/`, `configs/`, `docs/`, `reports/`, `artifacts/` phù hợp với quy mô project hiện tại. Giữ cách tổ chức này, bổ sung hướng dẫn trách nhiệm từng module và lệnh sử dụng trong README. Test session chuyển sang thư mục tạm để không xóa log làm việc của người dùng.

Cập nhật trạng thái tài liệu từ tuần 1 sang tuần 2–3. Adult đã được xem performance CV trong pilot cũ, nên phải công bố là benchmark đã khảo sát và không dùng tiếp để chỉnh prompt. Giữ lịch sử báo cáo 005–006, thêm ghi chú đính chính và liên kết sang báo cáo này.

Đính chính SVC: tham số `probability` vẫn có trong scikit-learn 1.9.1 nhưng deprecated; mặc định hiện tại không ước lượng probability. Đã kiểm tra constructor và mã thư viện local; phát biểu “tham số đã bị xóa” trong báo cáo 005 là sai.

## Đầu ra

- [README](../README.md), [roadmap](../ROADMAP.md), [giao thức hiện hành](../docs/EVALUATION_PROTOCOL.md), [dataset](../docs/DATASETS.md), [thiết kế Agent](../docs/AGENT_DESIGN.md).
- [Data manager](../src/data_manager.py), [validator](../src/validator.py), [pipeline](../src/pipeline_builder.py), [runner](../src/runner.py).
- [Proposer interface](../src/proposer.py), [Optuna](../src/proposers/optuna_search.py), [session](../src/session.py), [storage](../src/storage.py).
- [Test hồi quy](../tests/test_review_regressions.py), [kết quả kiểm chứng](../artifacts/review_week2_3/verification.json), [log test](../artifacts/review_week2_3/tests.log).
- [Tổng hợp pilot](../artifacts/review_week2_3/pilot/pilot_results.json), [trial Optuna](../artifacts/review_week2_3/pilot/optuna_trials.json), [đồ thị](../artifacts/review_week2_3/pilot/pilot_best_so_far.png), [log chạy pilot](../artifacts/review_week2_3/pilot.log).
- Session [Random Search](../artifacts/review_week2_3/pilot/sessions/breast_cancer/random_search/seed_42/review_20260929/session.json) và [Optuna](../artifacts/review_week2_3/pilot/sessions/breast_cancer/optuna_tpe/seed_42/review_20260929/session.json); `results.jsonl` nằm cùng từng manifest.

## Kiểm tra và bằng chứng

```bash
uv sync --frozen
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m compileall -q src scripts tests
.venv/bin/python scripts/run_pilot.py --output-dir artifacts/review_week2_3/pilot --run-id review_20260929
```

Lệnh pilot trên là lệnh đã thực thi. Khi chạy lại, chọn output-dir/run-id mới; phiên đã có được bảo vệ khỏi ghi đè.

- Bộ test cuối: 108 test, 0 lỗi, 21,200 giây. Bổ sung 31 test về lỗi kiểu/defaults, preprocessing chỉ fit trên train fold, dữ liệu/split, lifecycle Optuna, phiên trùng, timeout và CLI.
- Kiểm tra timeout gồm deadline 0,2 giây; worker đã vào thao tác chặn với deadline 3 giây; không còn worker con sau khi dừng; thực nghiệm kế tiếp vẫn chạy được. Thao tác chặn là fixture có kiểm soát, không phải phép đo SVC trên Adult.
- Đã đối chiếu 40 cấu hình pilot: hợp lệ, không trùng trong từng phiên, ID config/result khớp. Đối chiếu đủ model, hyperparameters, preprocessing, class weight và điểm của 20 trial Optuna với log runner; tất cả COMPLETE, không có trial RUNNING bị bỏ lại.
- Hai manifest có hash mã nguồn và registry khớp với mã kiểm tra. Optuna thực thi đủ 8 model; Random Search chọn 7 model trong phiên này. Không ép baseline thử đủ model.
- Best@5/10/20 của cả hai phương pháp đều 0,9737629389821821. Không tính test score, không gọi API LLM trong đợt review.
- Log có cảnh báo joblib không đọc được số core vật lý trong sandbox; các experiment vẫn thành công. Không dùng số core đó làm tiêu chí đánh giá.

Cách ghép trial theo vòng đời tham khảo [Optuna ask-and-tell](https://optuna.readthedocs.io/en/stable/tutorial/20_recipes/009_ask_and_tell.html); runner dùng [multiprocessing của Python 3.11](https://docs.python.org/3.11/library/multiprocessing.html). Tính tương thích với phiên bản cài đặt được kiểm tra bằng test và pilot phía trên.

## Hạn chế và việc chưa làm

- Pilot này chỉ gồm một dataset phát triển, một seed; chưa thay thế benchmark chính. Có chạy test đồng thời trong một phần pilot, nên số thời gian chỉ để chẩn đoán vận hành, không dùng so sánh chi phí giữa hai phương pháp.
- Deadline 120 giây được giữ từ quyết định trước; chưa chạy lại trường hợp SVC dài trên Adult trong review. Cơ chế dừng được kiểm chứng bằng fixture chặn và test runner, không suy ra mọi model luôn hoàn tất trước hạn.
- Không dùng lại số liệu pilot Optuna cũ như baseline đã sửa; dữ liệu và báo cáo cũ được giữ để truy vết.
- Resume phiên gián đoạn, logging token/API và kiểm tra căn cứ reasoning nằm ở tuần 4–5. Hiện hệ thống lưu trạng thái gián đoạn và từ chối nối phiên tự động.
- Chưa đo peak memory. Hash mã trong manifest bao phủ `src/`; lockfile và phiên bản dependency được lưu riêng trong repo/manifest.

## Bước tiếp theo

1. Tuần 4: xây schema đầu ra reasoning/planning, tích hợp LLM qua giao diện proposer hiện có.
2. Dùng summary development và log runner làm bằng chứng; chạy phiên Agent 10 experiment trên Breast Cancer.
3. Tuần 5: bổ sung kiểm tra tham chiếu bằng chứng, memory và resume có khôi phục trạng thái bộ đề xuất.
