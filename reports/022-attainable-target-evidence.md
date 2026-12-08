# 022 — Target có lời giải trong action space

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày:** 2026-11-03  
**Liên quan roadmap:** tuần 7, sửa giao thức trước hiệu chỉnh ngân sách/benchmark  
**Trạng thái:** hoàn thành bước kiểm chứng đầu tiên trên Spambase và gate xuất request; chưa hoàn thành bộ task đa dạng hoặc hiệu chỉnh lại ngân sách.

## Kết quả chính

Đã tìm cấu hình RF công khai, kiểm tra nằm trong registry hiện có và chạy thành công trên ba split Spambase. Target lấy đúng điểm đo của cấu hình hợp lệ, thay cho việc tự đặt tỷ lệ cải thiện rồi yêu cầu Agent đạt.

| Seed | LR | RF = target thực đo |
| --- | ---: | ---: |
| 42 | 0.908313 | **0.938472** |
| 137 | 0.904374 | **0.943193** |
| 2026 | 0.902552 | **0.938811** |

Đây là macro-F1 CV của project, không phải điểm do Agent đạt, không phải điểm công bố nguyên bản. Ba split thuộc một dataset; không đếm là ba dataset độc lập. Không gọi thêm API: chi phí mới **0 USD**.

## Công việc và quyết định

- Kiểm tra nguồn ngoài tới cấp estimator, preprocessing, hyperparameter và defaults; không ghép accuracy công bố với macro-F1 của project. Nguồn RF là [notebook của tác giả](https://matheus-schmitz.github.io/Algorithm_Optimization_Spam/), chưa phải bài báo phản biện. Chi tiết nguồn, phần chạy không SMOTE và các điều chỉnh ở [tài liệu target](../docs/ATTAINABLE_TARGETS.md).
- Chạy thêm DecisionTree/KNN từ hai run OpenML. Cả hai thấp hơn LR ở cả ba seed nên loại khỏi task cải thiện; không nâng ngưỡng lên một con số không có cấu hình chứng minh.
- Tạm ngừng áp policy ngân sách hiện hành cho yêu cầu mới. Các trần cũ và log 36+18 case giữ nguyên làm lịch sử; chưa có căn cứ chuyển chúng sang bộ task mới. Publisher cũ được chặn ghi đè trạng thái tạm ngừng.
- Giữ nguyên registry tám model, mã Agent/runner và artifact nghiên cứu cũ. Spambase được ghi nhận đã quan sát reference CV khi thiết kế task; không dùng kết quả này để chỉnh prompt.

## Đầu ra

- [Giải thích ngắn, nguồn và bảng kết quả](../docs/ATTAINABLE_TARGETS.md).
- [Chứng cứ cấu hình, dữ liệu, fold, metric, checksum](../artifacts/week7/attainable_targets/witnesses.json).
- [Ba request không chứa cấu hình lời giải](../configs/grounded_requests_spambase.json).
- [Script kiểm chứng tham chiếu](../scripts/verify_published_targets.py), [gate xuất request](../scripts/attainable_target_gate.py), [tests](../tests/test_attainable_targets.py).
- [Policy đã tạm ngừng](../configs/request_budget_policy.json), [policy lịch sử giữ nguyên](../artifacts/week7/request_policy_v2/operating_policy.json).

## Kiểm tra và bằng chứng

- Bộ đo cuối có **12/12 experiment thành công**: 3 LR, 3 DT, 3 KNN, 3 RF; chỉ dùng development 3-fold, không chấm test. [Log đo](../artifacts/week7/attainable_targets/verification_run.log).
- OpenML Spambase và prepared của project khớp toàn bộ X/y theo dòng; xác nhận không có ô thiếu. Nguồn, dữ liệu, split, registry, source và kết quả được ghi hash; gate kiểm tra lại hash và macro-F1 từ confusion matrix.
- Gate xuất **3 request**, loại **6** cấu hình thấp hơn LR. [Kết quả kiểm tra](../artifacts/week7/attainable_targets/request_verification.json).
- Thử sửa target, split, dữ liệu, cấu hình, runtime, trạng thái test và gọi router với policy đã suspended: **7/7 trường hợp bị từ chối**. [Log kiểm tra âm](../artifacts/week7/attainable_targets/negative_gate_verification.json). Đối chiếu contract nguồn đóng băng của đợt nghiên cứu cũ: không thay đổi.
- **10 test đạt**, gồm target vượt witness/đã đạt ở baseline, RF 10→100 không được đổi ngầm, hash split chứa ndarray, thay đổi bằng chứng, F1 không khớp confusion matrix và publisher không được khôi phục policy đã suspended; kèm regression cho chọn/áp operating cap. [Log test](../artifacts/week7/attainable_targets/tests.log).
- Trong sandbox, joblib cảnh báo không lấy được số physical core và dùng logical core; không có ML experiment thất bại vì cảnh báo này.

## Hạn chế và việc chưa làm

- Một nguồn RF cộng đồng và một dataset chưa đủ bộ hiệu chỉnh/xác nhận đa dạng. Không coi notebook là paper hoặc chỉ số CV là kết quả test/tối ưu toàn cục.
- Gate mới là công cụ offline xuất task; chưa tích hợp vào runner benchmark đóng băng và chưa chạy Agent trên các request mới. Khi tích hợp phải chỉ gửi request công khai, không đưa cấu hình witness vào context.
- Seed 137 có pressure hơn 0,40, ngoài miền classifier cũ. Không giảm target để khớp nhóm cũ; cần xem lại phân nhóm trên bộ task có căn cứ.
- Không có trần USD mới được xác nhận trong đầu việc này. Hạn mức đợt cũ vẫn 5 USD; số tiền tính vào ngân sách đã ghi nhận 4.8013195 USD, chưa được tự tăng ngân sách.

## Bước tiếp theo

1. Bổ sung cấu hình có nguồn ngoài trên dataset khác, ưu tiên benchmark/paper có code; chỉ giữ target có witness hợp lệ và cao hơn khởi tạo.
2. Khóa bộ hiệu chỉnh và xác nhận tách theo dataset, kiểm tra độ phủ các nhóm yêu cầu trước khi gọi Agent.
3. Hiệu chỉnh/xác nhận lại trần trên bộ đó; sau đó mới so sánh LLM/phương pháp trong benchmark. Giữ nguyên mọi trường hợp không đạt, không kết luận thiếu tiền khi chưa phân biệt lỗi lập kế hoạch và tính khả thi.
