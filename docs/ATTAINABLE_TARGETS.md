# Target có bằng chứng khả thi

**03/11/2026.** Có ba target thực đo trên ba split của **một dataset Spambase**. Chưa phải ba dataset độc lập, chưa đủ sáu nhóm, chưa xác nhận ngân sách mới.

**Mở rộng 04/11/2026:** đã đo thêm 11 dataset công khai, tạo 28 target có witness và 33 maximize. [Bộ bài toán mới](GROUNDED_TASK_SUITE.md) và [báo cáo 023](../reports/023-grounded-task-suite.md). Số liệu Spambase bên dưới giữ riêng; chưa gộp thành một bộ đủ sáu nhóm.

**Cập nhật 05/11/2026:** đã bổ sung witness, khóa [31 target + 33 maximize và phân nhóm pilot](GROUNDED_CASE_GROUPS.md). Đủ sáu nhóm ở hiệu chỉnh/xác nhận; chưa đo lại chi phí. Spambase vẫn giữ riêng.

## 1. Kết quả có thể dùng để đặt yêu cầu

Metric là trung bình macro-F1 của ba fold development. Test được giữ riêng, không chấm trong bước này. Các con số dưới đây được đo bằng runner của project; không phải điểm của bài công bố chuyển sang.

| Seed/split | LR khởi tạo | RF tham chiếu = target khả thi | Tăng điểm F1 |
| --- | ---: | ---: | ---: |
| 42 | 0.908313 | **0.938472** | 0.030158 |
| 137 | 0.904374 | **0.943193** | 0.038819 |
| 2026 | 0.902552 | **0.938811** | 0.036259 |

JSON dùng số thực đầy đủ, không dùng số làm tròn trong bảng làm ngưỡng. [Ba yêu cầu đã xuất](../configs/grounded_requests_spambase.json) · [Cấu hình, nguồn, kết quả và checksum](../artifacts/week7/attainable_targets/witnesses.json) · [Kết quả seed 42](../artifacts/week7/attainable_targets/witness_schmitz_rf_no_smote_seed_42.json).

Ví dụ báo cáo: “Trên split 42, LR đạt 0,908313. Một cấu hình RF được phép đã đạt 0,9384718976362585; vì thế yêu cầu Agent tìm cấu hình đạt mức này có lời giải trong action space.” Điều này **chưa chứng minh Agent sẽ tìm được lời giải**, và không xác định điểm tối ưu toàn cục.

## 2. Nguồn ngoài và ánh xạ vào action space

Nguồn phù hợp là [notebook của Matheus Schmitz, mục 3.1](https://matheus-schmitz.github.io/Algorithm_Optimization_Spam/#3.1.-K-Fold-Cross-Validation-for-the-Best-Model). Phần này chạy StandardScaler + RandomForest **không SMOTE**, công bố validation error trung bình 0.048098. Đây là thực nghiệm công khai của cá nhân, **không phải bài báo phản biện**. Không dùng kết quả SMOTE ở phần 2 làm chứng cứ cho pipeline hiện tại.

Cấu hình đã ánh xạ và chạy: RF 100 cây, gini, depth=None, min_samples_split=2, min_samples_leaf=1, max_features=sqrt, bootstrap=True, class_weight=None; scaling=standard. Nguồn làm tròn split=2.2 thành 2, leaf=1.0 thành 1. `max_features=auto` của sklearn 0.24 tương đương `sqrt` cho classifier theo [tài liệu chính thức](https://scikit-learn.org/0.24/modules/generated/sklearn.ensemble.RandomForestClassifier.html).

Các điều chỉnh được công khai: seed được hệ thống cố định, n_jobs đổi từ -1 sang 1; thêm imputer mean không tác động vì đã xác nhận không có ô thiếu. Phiên bản sklearn, folds và metric khác nguồn, nên đây là **đo lại phương pháp tương thích trong giao thức project**, không tuyên bố tái lập nguyên điểm công bố. Hyperparameter, preprocessing và cấu hình mặc định đều được kiểm tra; không sửa registry.

Hai nguồn OpenML khác đã kiểm tra và chạy:

| Nguồn công khai | Accuracy nguồn | Kết quả macro-F1 project, seed 42 | Quyết định |
| --- | ---: | ---: | --- |
| [Run 10592022 — DecisionTree](https://www.openml.org/search?type=run&id=10592022) | 0.924147 | 0.889985 | Hợp lệ nhưng thấp hơn LR; loại khỏi bài toán cải thiện |
| [Run 10592043 — KNN](https://www.openml.org/search?type=run&id=10592043) | 0.805694 | 0.755274 | Hợp lệ nhưng thấp hơn LR; loại khỏi bài toán cải thiện |

Cả hai đều thấp hơn LR ở cả ba seed. OpenML là nguồn run công khai có task/flow/parameter/result để truy vết, không mặc nhiên biến mỗi run thành bài báo phản biện. [Cấu trúc run theo OpenML](https://openml.github.io/docs/concepts/runs/).

Một số ứng viên bị loại ngay khi đọc cấu hình: OpenML RF run 8884972 dùng 10 cây, ngoài registry 100/200/400; run 573391 dùng Weka J48, không phải sklearn DecisionTree; pipeline có chọn feature, SMOTE hoặc ensemble ngoài registry không được coi là tương đương. Không đổi tham số của nguồn rồi gắn điểm nguồn cho cấu hình mới.

## 3. Quy trình kiểm tra trước khi dùng target

1. Lưu nguồn ngoài; kiểm tra dataset, model, toàn bộ preprocessing, hyperparameter và metric. Phân biệt paper với notebook/run cộng đồng.
2. Kiểm tra cấu hình bằng registry/validator. Đối chiếu dữ liệu: OpenML Spambase và prepared của project khớp toàn bộ X/y theo đúng thứ tự dòng.
3. Chạy cấu hình tham chiếu và LR trên cùng development/folds/seed; không dùng test để lựa target. Chỉ nhận target cải thiện nếu cao hơn LR và không vượt điểm thực đo của cấu hình tham chiếu.
4. Khóa dataset, split, source, registry, runtime, cấu hình và kết quả bằng checksum. Tính lại macro-F1 từ confusion matrix, kiểm tra khớp các fold và mean.
5. Xuất yêu cầu cho Agent gồm dataset, seed, metric, baseline và target. Cấu hình lời giải nằm ở artifact đánh giá, không nằm trong request được xuất. Khi tích hợp runner phải giữ ranh giới này; hiện chưa chạy Agent trên các request mới.

[Mã đo witness](../scripts/verify_published_targets.py) · [Gate xuất request](../scripts/attainable_target_gate.py) · [Kết quả gate: nhận 3, loại 6](../artifacts/week7/attainable_targets/request_verification.json) · [Kiểm thử](../tests/test_attainable_targets.py).

Gate từ chối target quá điểm đo, target đã đạt ở khởi tạo, nguồn/kết quả bị thay đổi, sai split, sai cấu hình hoặc macro-F1 không khớp confusion matrix. Đây là kiểm tra tính toàn vẹn của bằng chứng do project tạo; không phải chứng nhận độc lập về chất lượng nghiên cứu nguồn.

## 4. Điều gì thay đổi so với pilot cũ?

- Không dùng `baseline + 0.1/0.4 × (1 − baseline)` để tự tạo target. Một tỷ lệ cải thiện có vẻ nhỏ vẫn có thể không khả thi trong action space.
- Các mức 0,16/0,24 USD giữ làm số đo lịch sử. [Policy hiện hành](../configs/request_budget_policy.json) đã tạm ngừng áp dụng; không chứng nhận đủ tiền cho các target mới.
- Không bóp target để vừa nhóm cũ: target seed 137 có pressure lớn hơn 0,40, ngoài miền phân nhóm cũ. Phân nhóm và lưới ngân sách phải được xem lại trên bộ task hợp lệ trước khi hiệu chỉnh.
- Đã quan sát reference CV Spambase khi thiết kế task. Không dùng kết quả này để tối ưu prompt; không gọi Spambase là dữ liệu hoàn toàn chưa quan sát. Bộ xác nhận tiếp theo phải tách riêng.

## 5. Phạm vi kết luận và bước kế tiếp

**Đã chứng minh:** tồn tại lời giải hợp lệ đạt từng target trên ba split đã khóa. Có 12 experiment thành công trong bộ kết quả cuối: 3 LR + 3 DT + 3 KNN + 3 RF. Không gọi API, không chấm test.

**Chưa chứng minh:** Agent đạt các target; đủ ngân sách bao nhiêu; kết quả tốt trên dataset mới; khả năng tổng quát ra test; mức tốt nhất có thể. Nguồn RF hiện là notebook cộng đồng, cần bổ sung benchmark/paper có code và cấu hình đầy đủ khi mở rộng bộ dữ liệu.

Tiếp theo: bổ sung nguồn và witness trên dataset khác, tách bộ hiệu chỉnh/xác nhận theo dataset → khóa bộ yêu cầu và nhóm trước khi chạy Agent → đo lại trần theo nhóm → mới benchmark. Ba split của một dataset không được đếm thành ba dataset xác nhận độc lập.
