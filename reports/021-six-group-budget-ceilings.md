# 021 — Chốt trần vận hành cho sáu nhóm yêu cầu

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày:** 2026-11-01  
**Liên quan roadmap:** hiệu chỉnh ngân sách trước benchmark tuần 7  
**Trạng thái:** hoàn tất 36 phiên hiệu chỉnh, đánh giá 18 case xác nhận (2 case gián đoạn được giữ trong mẫu số) và kiểm toán; chưa chạy benchmark chính.

## Kết quả chính

| Nhóm | Trần USD/phiên | Hiệu chỉnh tại trần | Xác nhận | Trạng thái chất lượng |
| --- | ---: | --- | --- | --- |
| 1 — Ngưỡng cải thiện nhỏ, dữ liệu A | **0.16** | 5/6 | 1/3 | Best effort; không đạt gate |
| 2 — Ngưỡng cải thiện nhỏ, dữ liệu B | **0.16** | 6/6 | 2/3 | Best effort; không đạt gate |
| 3 — Ngưỡng cải thiện lớn, dữ liệu A | **0.24** | 4/6 | 1/3 | Best effort; không đạt gate |
| 4 — Ngưỡng cải thiện lớn, dữ liệu B | **0.24** | 4/6 | 0/3 | Best effort; không đạt gate |
| 5 — Tìm best, dữ liệu A | **0.16** | 6/6 | 3/3 | Đạt gate pilot |
| 6 — Tìm best, dữ liệu B | **0.16** | 6/6 | 3/3 | Đạt gate pilot |

Sáu nhóm dẫn tới hai mức tiền; A/B chưa cho mức trần khác nhau trong lưới đã thử.
Không suy ra mọi yêu cầu có target đều được đáp ứng ở các trần này.

Tổng usage **4.343428 USD**, tổng tính vào ngân sách **4.801320 USD**, không vượt 5 USD.
Có 2/6 nhóm đạt gate chất lượng; các nhóm khác chỉ được kết luận là trần
best effort đã đo, không phải ngân sách bảo đảm đạt mục tiêu.

## Công việc và quyết định

- Giữ sáu nhóm theo mục tiêu và metadata đã được người dùng duyệt; bổ sung
  căn cứ COCO, meta-learning, Auto-sklearn 2.0 và FLAML, nêu rõ phần tự thiết kế.
- Khôi phục bằng hai phiên thay thế cho lỗi hết số dư và timeout; giữ nguyên phiên cũ,
  checksum và toàn bộ chi phí. 2 timeout validation tiếp theo giữ trong mẫu số,
  không loại khỏi mẫu số. Không chạy lại các case chất lượng thấp để chọn điểm đẹp.
- Giữ quy tắc chọn cap đạt ≥80% từ training và kiểm tra validation; bổ sung
  trần vận hành best effort theo yêu cầu cần ngân sách cho đủ sáu nhóm. Quy tắc
  bổ sung ghi sau một phần training nhưng trước validation, không nhận là
  đăng ký từ đầu. Trạng thái gate thất bại được giữ nguyên.

## Đầu ra

- [Bảng trần, lý do từng con số và phạm vi áp dụng](../docs/BUDGET_POLICY.md).
- [Căn cứ phân nhóm từ nghiên cứu](../docs/REQUEST_GROUPING_RATIONALE.md).
- [Policy để định tuyến](../configs/request_budget_policy.json),
  [hàm áp policy](../scripts/apply_request_budget.py),
  [ví dụ định tuyến từ input](../artifacts/week7/request_policy_v2/routing_examples.json).
- [Số liệu từng nhóm/từng case và link log](../artifacts/week7/request_policy_v2/GROUP_EVIDENCE.md).

## Kiểm tra và bằng chứng

- Audit nguồn đóng băng, dữ liệu/fold, ràng buộc cấu hình, raw response với
  config thực thi, bằng chứng số liệu, giá/token/ledger và cả reservation lỗi:
  57 phiên, 1170 ML thành công,
  4364 claim được đối chiếu.
- Tái tính lựa chọn cap từ training, kiểm tra đủ 18 validation và guard trước
  từng call; định tuyến lại 18 input ra đúng nhóm/cap. Không dùng điểm validation
  để chọn mức mới. [Audit chính sách](../artifacts/week7/request_policy_v2/operating_verification.json).
- Kiểm tra mã tập trung vào phân loại, replay, JSON numeric adapter, thay thế
  phiên hạ tầng, chọn cap và tách best effort khỏi chứng nhận chất lượng.
  [Log kiểm tra](../artifacts/week7/request_policy_v2/final_unit_tests.log).

## Hạn chế và việc chưa làm

- Do lỗi API, tăng timeout lên 180 giây (không retry) và cho các target còn lại
  dừng khi đạt ngưỡng. Giữ phiên cũ; không suy ra chênh lệch chi phí do một yếu
  tố duy nhất. Hai timeout giữ lại làm giảm tỷ lệ thành công quan sát, không
  phải bằng chứng thuần túy về chất lượng LLM.
- Mẫu tổng hợp nhỏ; không suy rộng thành cam kết thành công trên mọi dataset
  thực, không khẳng định sáu nhóm là cách phân loại tối ưu.
- Không đổi model/registry để cứu các target chưa đạt. Chưa có bằng chứng
  rằng chỉ tăng chi phí sẽ giải được chúng. Chưa chấm rubric định tính hoặc
  chạy benchmark so sánh model.

## Bước tiếp theo

Dùng bảng trần hiện hành để thiết kế benchmark tiếp theo trong đúng miền đã
thử, tách riêng tỷ lệ đạt mục tiêu và chất lượng reasoning. Nếu mở rộng sang
miền dữ liệu/model/guard khác, cần hiệu chỉnh hoặc xác nhận bổ sung có phiên bản.
