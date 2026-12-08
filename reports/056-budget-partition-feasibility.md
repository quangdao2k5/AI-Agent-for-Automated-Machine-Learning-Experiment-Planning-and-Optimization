# 056 — Kiểm tra có thể sửa sáu nhóm bằng cách đổi ngưỡng không

**Ngày:** 2026-11-26  
**Liên quan roadmap:** hiệu chỉnh ngân sách v3, sau sàng lọc witness 055  
**Trạng thái:** hoàn tất kiểm tra phân nhóm trên bộ witness hiện có; chưa phát hành policy hoặc trần mới.

## Kết quả chính

**Cập nhật 27/11:** người dùng đã chọn giữ sáu nhóm, bổ sung thực nghiệm. Điều kiện “mỗi dataset qua cùng ngưỡng ở đủ ba seed” bên dưới là điều kiện riêng của thiết kế cũ, không phải yêu cầu bắt buộc để kiểm chứng sáu trần. Giao thức mới tách phép so target cùng quỹ đạo khỏi phép xác nhận ngân sách trên dataset riêng; xem [thiết kế v4](../docs/BUDGET_REPAIR_V4.md). Giữ nguyên phép tính lịch sử trong báo cáo này.

**Chỉ đổi ngưỡng thấp/cao không giải quyết được lỗi lệch dataset trong bộ case hiện tại.** Đã kiểm tra toàn bộ các khoảng ngưỡng có thể thay đổi số case ghép cặp, không chỉ thử vài con số. Với bất kỳ ngưỡng chung nào trong từng profile:

- Nhóm A: tối đa **1/3 dataset** có target hai phía ngưỡng ở đủ cả ba seed.
- Nhóm B: **0/3 dataset** đáp ứng điều kiện đó; Breast-w có cặp nhưng không có ngưỡng chung cho ba seed, Madelon/QSAR thiếu cặp.

Đây là kết luận về **bộ cấu hình tham chiếu đã đo**, không chứng minh mọi cách chia sáu nhóm đều sai hoặc không còn nguồn công khai khác. Không phát sinh train ML hay lời gọi API trong lần kiểm tra này.

## Công việc và quyết định

### 1. Kiểm tra đúng chỗ còn khúc mắc

Sau báo cáo 055, đã có 12 cặp target cùng dataset/seed, nhưng phần lớn không qua ranh giới cũ. Câu hỏi tiếp theo là: **liệu chỉ cần học lại ngưỡng từ điểm 9 fold là đủ?**

Đặt `p = (target − LR)/(1 − LR)`. Một ngưỡng `c` tách đúng hai target của một case khi `p_thấp ≤ c < p_cao`. Để một dataset góp mặt ở cả hai nhóm trong cả ba seed, lấy giao của ba khoảng này. Sau đó kiểm tra có ngưỡng nào cùng nằm trong khoảng của nhiều dataset không.

Target vẫn là điểm witness đo được; không thay target, LR, dataset hoặc điểm số để đạt điều kiện. Cấu hình witness tiếp tục chỉ nằm phía evaluator. Phép kiểm tra này không dùng chi phí hoặc kết quả LLM để chọn ngưỡng.

### 2. Bằng chứng cụ thể

| Profile | Dataset | Khoảng ngưỡng tách được cặp ở cả ba seed |
| --- | --- | --- |
| A | Blood Transfusion | từ 0,101343 đến dưới 0,112273 |
| A | MAGIC | từ 0,153954 đến dưới 0,407509 |
| A | Phoneme | từ 0,463404 đến dưới 0,612762 |
| B | Breast-w | Không có: cần đồng thời ≥ 0,140885 và < 0,049088 |
| B | Madelon | Chưa có hai witness cải thiện cho mỗi seed |
| B | QSAR | Chưa có witness cải thiện LR trong tập nguồn đã đo |

Ba khoảng A **không giao nhau**. Ví dụ chọn `c=0,2` thì MAGIC có target ở cả hai nhóm; Blood vẫn chỉ ở phía thấp, Phoneme chỉ ở phía cao. Vì thế đổi ngưỡng vẫn có thể khiến so sánh thấp/cao thực chất là so sánh các dataset khác nhau.

Nếu đếm riêng từng case mà không yêu cầu đủ ba seed/dataset, ngưỡng tốt nhất cũng chỉ tách được **5/9 case A và 1/9 case B**. Các cực đại này là hai phép kiểm tra riêng, không phải ngưỡng đã được chọn để triển khai.

### 3. Quyết định sau kiểm tra

1. **Không tự học lại trung vị rồi công bố sáu trần v3.** Thay điểm chia đơn thuần chưa khắc phục được lỗi thiết kế trên bộ hiện tại.
2. Giữ sáu nhóm cũ và số tiền cũ trong lịch sử; chưa thay policy đang dùng. Cũng không tự gộp thành bốn nhóm rồi gọi đó là cải tiến đã được xác nhận.
3. Bước thiết kế tiếp theo cần đối chiếu hai phương án: bổ sung witness/dataset để kiểm tra sáu nhóm, hoặc bỏ việc cắt đôi `p` trong mỗi profile và đánh giá ngân sách theo mục tiêu/metadata bằng một thiết kế khác. Việc chọn phải dựa trên độ phủ và đường đáp ứng–chi phí, không nhằm làm bảng trần tăng dần đẹp mắt.

Sàn ba dataset/profile × ba seed là lựa chọn thiết kế pilot của dự án. Không đạt sàn này không phải một kiểm định thống kê bác bỏ sáu nhóm trên mọi dữ liệu; nó cho biết **ma trận đang có chưa thực hiện được phép đối chiếu đã đặt ra**.

## Đầu ra

- [Kết quả đầy đủ và từng ngưỡng kiểm tra](../artifacts/budget_partition_v3_audit/audit.json).
- [Mã kiểm tra khoảng ngưỡng](../scripts/audit_budget_partition_v3.py), [unit test](../tests/test_budget_partition_v3.py).
- [Nguồn 54 kết quả đã đo và kiểm chứng](../artifacts/budget_witness_v3/verification.json), [báo cáo witness 055](055-public-witness-screen-and-matched-targets.md).
- [Thiết kế hiệu chỉnh hiện hành](../docs/BUDGET_RECALIBRATION_V3.md).

## Kiểm tra và bằng chứng

Đã chạy lại verifier: **162/162 khối CV, 54/54 kết quả tổng hợp** khớp confusion matrix, cấu hình và checksum. Replay 12 kết quả Breast-w với hàm train bị chặn thành công; không sửa JSON khoa học.

**13 unit test đạt**, gồm 6 kiểm tra witness và 7 kiểm tra ngưỡng: biên phải loại trừ, khoảng không giao nhau, seed thiếu vẫn nằm trong mẫu, cặp thiếu không tạo target, giao qua nhiều dataset, dữ liệu lỗi và case trùng. Xem [kiểm tra hoàn tất](../artifacts/budget_partition_v3_audit/completion_check.json).

Phần mới là phép phân tích nội bộ từ số đo đã xác minh, không phải ngưỡng hay kết luận mượn từ một bài báo. Nguồn công khai của cấu hình và các điều chỉnh khi đo lại nằm trong báo cáo 055. Không dùng test để điều chỉnh policy.

## Hạn chế và việc chưa làm

Chưa bổ sung dataset hoặc witness mới trong lần này, chưa đo quan hệ giữa `p` và chi phí trên phiên target-aware mới. Không kết luận `p` vô ích để dự đoán chi phí; mới chỉ kiểm tra khả năng phân tầng bộ witness hiện tại. Chưa có dataset xác nhận độc lập, chưa có sáu trần mới. Rubric v2 không thay đổi trong đầu việc này.

## Bước tiếp theo

1. Chốt lại thiết kế phân tầng có thể kiểm tra được trên nhiều dataset, dựa trên chẩn đoán này; ưu tiên bổ sung nguồn B và không chọn dữ liệu chỉ vì Agent dễ thắng.
2. Khóa bộ hiệu chỉnh và bộ xác nhận riêng, agent nhận target từ đầu, cùng giao thức 9 fold. Sau đó mới chạy các phiên trong hạn mức đã duyệt và đo đường đáp ứng–chi phí.
3. Tính trần từ tỷ lệ đạt cân bằng dataset, giữ case không đạt trong mẫu; xác nhận trên dữ liệu riêng trước khi cập nhật benchmark.
