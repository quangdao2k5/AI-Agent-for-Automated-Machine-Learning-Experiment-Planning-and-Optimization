# Đợt hiệu chỉnh ngân sách trên case có witness

**13/11/2026 — hoàn thành pilot ngân sách:** 18 case hiệu chỉnh (một quỹ đạo bị gián đoạn), 13 xác nhận, sáu trần vận hành; [kết luận](BUDGET_POLICY.md), [báo cáo 028](../reports/028-grounded-budget-ceilings.md). Không đổi trần theo kết quả xác nhận. Phần dưới giữ lịch sử các giai đoạn.

**Phê duyệt 05/11/2026:** tối đa 5 USD cho đợt mới, chạy theo giai đoạn. Đợt này dùng các target đã đo đạt bằng cấu hình trong registry; không dùng lại target tổng hợp chưa có lời giải của `request_policy_v1/v2`.

**Tiến độ mới nhất:** v4 hoàn tất sáu quỹ đạo: 4/4 target đạt, hai maximize đủ 24 kết quả/phiên, 0,28429445 USD. Tổng bảo thủ đợt mới 0,72979175 USD, còn 4,27020825 USD. V3 có lỗi quy ước diff, loại khỏi chọn trần nhưng vẫn tính tiền. [Báo cáo 027](../reports/027-protocol-repair-and-grounded-trajectories.md). Phần mô tả giai đoạn đầu bên dưới giữ lịch sử thiết kế; trần sáu nhóm chưa được xác nhận.

## 1. Ngân sách nào thuộc đợt nào?

- Đợt cũ: hai ledger `request_policy_v1/v2`, tổng bảo thủ 4,80131950 USD. Giữ nguyên để truy vết; không tính vào hạn mức mới.
- Đợt mới: probe `grounded_runner_v1` 0,00312575 USD, cộng các ledger giai đoạn mới. Probe được tính đúng một lần, không sao chép thành một giao dịch phát sinh thêm.
- Hạn mức mới **5 USD là mức người dùng duyệt**, không phải chi phí dự kiến phải tiêu hết và không phải trần cho một case/nhóm. Tổng chi phí theo thời gian của project khác với tổng tính trong từng đợt.

[Bản ghi phê duyệt](../artifacts/week7/grounded_stage1_v2/authorization.json) · [Cấu hình giai đoạn 1](../configs/grounded_stage1_v2.json).

## 2. Giữ cố định gì?

- Sáu nhóm và 64 case trong [GROUNDED_CASE_GROUPS.md](GROUNDED_CASE_GROUPS.md); chỉ dùng phía hiệu chỉnh để sửa thiết kế/chọn trần. Chưa dùng Agent trên phía xác nhận.
- Target là macro-F1 đo lại trên cùng development/folds/seed bằng cấu hình hợp lệ. Agent nhận target và lịch sử; không nhận cấu hình witness. Điểm CV có witness không bảo đảm Agent sẽ tìm được cấu hình đó với ít lượt.
- GPT-5 mini snapshot `gpt-5-mini-2025-08-07`, reasoning low; cùng tám model ML và registry. V4 kế thừa `initial_baseline` của v2 và thêm protocol/typed plan; các phiên bản cũ được giữ nguyên, không gộp như một phương pháp để chọn trần.
- Runner dừng ngay khi target đạt. Yêu cầu maximize không có target giả và không được diễn giải là tìm tối ưu toàn cục; lưu quỹ đạo điểm tốt nhất theo chi phí.

## 3. Giai đoạn đầu chạy thế nào?

Sáu case, một case mỗi nhóm, seed 42, tổng năm dataset hiệu chỉnh: MAGIC, Phoneme, Breast-w, Madelon và Diabetes. Chọn trước khi quan sát kết quả v2. Chọn target cao hơn khi có hai target cho Phoneme/Breast-w; Diabetes maximize bổ sung trường hợp reference chưa cải thiện được LR.

1. Kiểm tra offline, sau đó một quyết định/ML mới mỗi case; đọc reflection khởi tạo và đối chiếu evidence/config thực thi.
2. Nếu không còn lỗi khởi tạo và các cấu hình thực thi hợp lệ, cho phép tiếp tục đợt chẩn đoán có giới hạn; ghi riêng các điểm yếu còn lại trong văn bản reasoning.
3. Phiên chưa đạt target được tạm dừng ở checkpoint tám kết quả (LR tái sử dụng + tối đa bảy ML mới). Tổng budget Agent nhận vẫn là 24 slots, nên có thể resume cùng hợp đồng. Checkpoint tám không phải ngưỡng độ khó hoặc trần nhóm.

Giới hạn bảo vệ giai đoạn: **0,60 USD và 60 API attempt**. Đây là phân bổ vận hành trong hạn mức được duyệt, không phải kết luận khoa học. Reservation 0,108 USD trước mỗi request là mức bảo thủ theo context/output tối đa; không phải giá của request thực. Lỗi API chưa rõ usage giữ reservation và chặn retry tự động.

## 4. Kết quả dùng để quyết định gì?

- Với target: đo chi phí tới lần đầu đạt, giữ cả phiên chưa đạt vào kết quả. Không lấy trung bình riêng các phiên thắng rồi coi là trần bảo đảm cho mọi case.
- Với maximize: đo điểm tốt nhất và các lần còn cải thiện theo chi phí. Một checkpoint ngắn chưa chứng minh ngân sách đã đủ; cần quỹ đạo dài hơn trước khi chọn điểm dừng.
- Chỉ sau khi có đủ hiệu chỉnh mới khóa trần đề xuất và kiểm tra trên phía xác nhận. Mỗi nhóm chỉ một case ở giai đoạn đầu chưa đủ chốt trần nhóm.
- Các lỗi lập luận phải được báo riêng với điểm ML: schema/claim số liệu đúng không có nghĩa suy luận nhân quả hoặc kế hoạch tương lai đúng. Khi sửa prompt/model, dùng phiên bản mới; không gộp phiên bản như cùng một phương pháp.

Nguồn tổng hợp chi phí và điểm thực nằm trong [summary.json](../artifacts/week7/grounded_stage1_v2/summary.json); review khởi tạo có cả các hạn chế tại [initial_review.json](../artifacts/week7/grounded_stage1_v2/initial_review.json).
