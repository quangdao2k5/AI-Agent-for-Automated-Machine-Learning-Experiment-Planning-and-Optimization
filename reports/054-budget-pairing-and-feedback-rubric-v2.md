# 054 — Sửa thiết kế hiệu chỉnh trần và cập nhật rubric feedback

**Ngày:** 2026-11-22  
**Liên quan roadmap:** hiệu chỉnh ngân sách và đánh giá quyết định sau probe v9  
**Trạng thái:** hoàn tất rà soát, công cụ offline và rubric v2; chưa hoàn tất hiệu chỉnh trần v3 hoặc chấm toàn bộ agent.

## Kết quả chính

**Đã có bằng chứng trực tiếp cho điểm yếu của phân nhóm cũ:** trong 64 yêu cầu có witness, ghép được 10 cặp target trên cùng dataset/seed. Chỉ 3 cặp MAGIC nằm hai phía ranh giới target thấp/cao; nhóm B chưa có cặp nào qua ranh giới. Vì vậy chưa đủ căn cứ dùng mức 0,041/0,022 USD để suy ra chi phí của yêu cầu thấp/cao B trên dữ liệu mới.

**Rubric v2 đã dùng được với log hiện tại:** giữ năm tiêu chí, tách phản ứng feedback một bước khỏi theo dõi kế hoạch nhiều bước. Xuất đủ 24 mẫu v9, 12 mẫu có thể chấm feedback; không mẫu nào có kế hoạch trước trong context. Chấm thử một cặp để kiểm tra cách áp dụng, không biến 22 phiếu còn trống thành điểm 0.

Không phát sinh API LLM hoặc lượt ML mới. Giữ nguyên rubric v1, điểm cũ, sáu cap v2, kết quả benchmark và bản trình bày 053.

## Công việc và quyết định

### 1. Trần chi phí: thay cách lấy mẫu trước khi thay số tiền

Tạo kiểm tra ghép cặp từ cấu hình tham chiếu công khai đã đo lại. Kiểm tra hash chứng cứ, cấu hình registry, macro-F1 từ confusion matrix; đối chiếu data/split/metric với phiên Maximize và checksum kết quả. Tính lại reservation từ request lưu trong log.

Ví dụ trên **cùng quỹ đạo Breast-w seed 42**:

| Mốc macro-F1 có witness | Mức USD cần để guard cho đi tới mốc |
| --- | ---: |
| 0,970163 | 0,01254750 |
| 0,972395 | 0,04039350 |

Đây là hai mốc thực đo cùng thuộc nhóm thấp B cũ, **không đổi tên thành hai nhóm thấp/cao B**. Nó cho thấy cùng dataset cũng có thể cần ngân sách khác đáng kể khi đổi target. Hai mốc MAGIC seed 42 cùng được vượt ở request đầu nên có cùng mức 0,00934550 USD: target cao hơn không nhất thiết đắt hơn, nhưng trên một quỹ đạo chung không thể được chạm sớm hơn target thấp.

Các số này là chi phí cần để qua guard theo log, không phải chi phí usage, không phải trần v3 mới. Nhánh Maximize không nhận target từ đầu: đây là chẩn đoán offline, chưa thay cho phép so hai yêu cầu target live.

Thiết kế mới yêu cầu cùng dataset góp mặt ở hai mức target, nhiều dataset mỗi profile, tách dataset xác nhận. Chọn trần theo **đường cong tỷ lệ đạt theo ngân sách, cân bằng trọng số dataset**, không mặc định lấy max hoặc bỏ case thất bại. Hàm đã triển khai giữ case chưa đạt trong mẫu, chặn dùng validation để fit và trả về chưa đủ chứng cứ khi thiếu dataset. Mục tiêu 80% là lựa chọn của dự án, không phải đảm bảo thống kê.

Sáu nhóm vẫn là giả thuyết cần kiểm tra. Chưa có đủ witness qua ranh giới thì tìm thêm nguồn và đo trước; không bịa target để lấp ma trận, không gọi API hàng loạt trên bộ phân nhóm đang lệch. Log v4 ba fold chỉ dùng chẩn đoán lịch sử, không trộn thành hiệu chỉnh chi phí của agent v7/v9 chín fold.

### 2. Rubric: chấm chất lượng sử dụng dữ kiện, không chấm việc chép đúng schema

- E/H/A/F/S vẫn 0–2. F đánh giá liên hệ giữa feedback và bước tiếp theo; theo dõi kế hoạch có nhãn riêng, cần bằng chứng nhiều bước.
- Python cung cấp observation, incumbent và pool action: điền đúng không tự là reasoning tốt. Action hợp lệ và CV tăng báo riêng, không tự làm điểm lập luận tăng.
- Nhánh không feedback ghi F=N/A. Context có dữ kiện nhưng model bỏ qua phải chấm thấp; không dùng N/A để né. Nếu so tổng giữa hai nhánh, chỉ dùng bốn tiêu chí chung.
- Mỗi điểm có trích đoạn thật, vị trí context và lý do. Bộ kiểm tra không xác nhận ngữ nghĩa; người chấm chịu trách nhiệm nhận xét và khai báo đã thấy outcome hay chưa.

Chấm thử Haberman prefix 9 repeat 1: nhánh có feedback đọc đúng kết quả nhưng nối kết còn yếu giữa RF vừa thất bại và quyết định tăng số cây Extra Trees, nên F=1/2. Nhánh không feedback F=N/A. Đây là minh họa cách chấm, chưa là kết luận chất lượng toàn bộ.

## Đầu ra

- [Thiết kế hiệu chỉnh v3 và nguồn tham khảo](../docs/BUDGET_RECALIBRATION_V3.md).
- [10 cặp target, chi phí và tình trạng quỹ đạo](../artifacts/budget_pair_audit_v1/RESULTS.md), [chứng cứ máy đọc được](../artifacts/budget_pair_audit_v1/audit.json).
- [Rubric v2](../docs/REASONING_RUBRIC_V2.md), [ví dụ chấm một cặp](../artifacts/feedback_rubric_v2/PILOT_REVIEW.md).
- [Bộ tính/replay chi phí](../scripts/budget_pair_audit.py), [xuất và kiểm tra phiếu rubric](../scripts/feedback_rubric_v2.py).
- [Mẫu 24 context/decision](../artifacts/feedback_rubric_v2/packets.json), [manifest nguồn](../artifacts/feedback_rubric_v2/manifest.json).

## Kiểm tra và bằng chứng

- Chạy audit trên **57 dòng kết quả tham chiếu**, tái dựng 64 yêu cầu và 10 cặp; đối chiếu lại kết quả ML đã lưu, không train lại. Profile A có 9 cặp/3 dataset, profile B có 1 cặp/1 dataset. Không tính “không có quỹ đạo” thành “agent thất bại”.
- Xuất đủ 24 quyết định theo hash, không chọn theo kết quả tốt/xấu. 12 mẫu áp dụng F, 0 mẫu đủ kế hoạch trước; 2 phiếu minh họa qua kiểm tra, 22 pending được báo riêng.
- Kiểm thử bằng unittest cho first-hit, curve sai, case chưa đạt, trọng số dataset, không fit validation, trích dẫn/context sai, N/A, pending và thiếu mẫu. Kết quả kiểm tra lưu ở [verification](../artifacts/feedback_rubric_v2/verification.json).
- Tham khảo [COCO](https://numbbo.github.io/coco-doc/perf-assessment/) cho cách đo tới mốc chất lượng; [scikit-learn](https://scikit-learn.org/stable/modules/cross_validation.html) cho tách đánh giá khỏi quá trình điều chỉnh. Cách phân nhóm, ngưỡng vận hành và thang rubric là thiết kế của dự án, không gán cho nguồn các kết luận chưa có.

## Hạn chế và việc chưa làm

Chưa có cap v3 được hiệu chỉnh/xác nhận, chưa khóa agent và ma trận live mới. Chưa đủ witness cho phép so qua ranh giới B. Không thể suy ra trần mới đáng tin chỉ bằng việc đổi công thức trên mẫu cũ. Rubric mới chưa được chấm độc lập; ví dụ đã chịu ảnh hưởng của việc người chấm từng xem kết quả. Chưa đánh giá theo dõi kế hoạch cả phiên.

## Bước tiếp theo

1. Bổ sung witness công khai tương thích để đủ cặp trên nhiều dataset; kiểm tra lại sáu nhóm, giữ dataset xác nhận riêng.
2. Khóa phiên bản agent/giao thức, ma trận và giới hạn thu thập; thu log theo giai đoạn rồi fit trần và xác nhận. Cùng log phục vụ rubric, không phải chạy riêng một đợt API chỉ để chấm.
3. Chấm đầy đủ bộ mẫu đã khóa; sau khi thiết kế ổn định mới kiểm chứng chất lượng/feedback trên dataset mới và rà lại benchmark chọn model theo trần mới.
