# 020 — Chính sách trần theo yêu cầu, ưu tiên chất lượng

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày:** 27/10/2026  
**Liên quan roadmap:** hiệu chỉnh chính sách trước benchmark tuần 7  
**Trạng thái thực thi:** `all_six_operating_caps_evaluated`. Báo cáo này cập nhật khi tiến trình chạy; không coi công việc đang chạy là hoàn thành.

## Kết quả chính

- Đã chuẩn bị 57 yêu cầu: 3 kiểm tra model, 36 hiệu chỉnh và 18 xác nhận; sáu nhóm theo mục tiêu và metadata. Chạy thành công 168 ML tham chiếu trên 21 dataset phát triển.
- Đã có kết quả: kiểm tra model **3/3**, hiệu chỉnh **36/36**, xác nhận **18/18**. Các nhóm không chọn được trần sẽ không chạy xác nhận trả phí.
- API có usage: **4.343428 USD**; tổng tính vào ngân sách kể cả request đang chờ/chưa rõ: **4.801320 USD**, trong giới hạn **5 USD** được duyệt. Các con số này chỉ thuộc đợt mới.

## Công việc và quyết định

Bản v1 dừng tại gate: tham số JSON `1`/`1.0` cùng nghĩa theo schema nhưng khác kiểu runtime, gây bốn lần từ chối cấu hình ở ca nhiều feature. V2 chuẩn hóa kiểu số tại biên JSON chỉ khi registry có duy nhất một lựa chọn số tương ứng; validator runtime giữ nguyên. Raw response được giữ để truy vết. Đây là sửa tích hợp, chưa có căn cứ đổi model. Phí v1 (0,080066 USD có usage; 0,084674 USD tính vào ngân sách) vẫn được trừ khỏi cùng ngân sách 5 USD. [Gate v1](../artifacts/week7/request_policy_v1/quality_gate.json), [adapter](../scripts/policy_json_adapter.py).

Phân nhóm bằng mục tiêu (tìm best, ngưỡng gần/xa baseline) kết hợp đặc tính dữ liệu có sẵn trước khi tối ưu. Mọi nhóm đều chạy cùng quy trình Agent. Không dùng số lượt ML làm loại yêu cầu. Model khởi đầu là GPT-5 mini; chất lượng được kiểm tra trước khi chọn trần, cho phép thay model/prompt bằng version mới nếu không đạt, không chọn chỉ vì rẻ.

Bộ tham chiếu tám model mặc định chỉ dùng kiểm tra chất lượng; Agent chỉ biết baseline LR và kết quả chính nó đã chạy. Hiệu chỉnh dùng seed 301/302; xác nhận seed 901 và tham số sinh dữ liệu khác. Bảng trần được khóa từ training trước khi xem kết quả xác nhận.

Lưới 0,12/0,16/0,24 USD là **ứng viên để thử**, chưa phải kết luận. Hiệu chỉnh dùng replay guard theo từng prefix vì planner không nhận USD; xác nhận chạy trực tiếp ở trần đã chọn. Các ngưỡng phân nhóm/chấp nhận là tiêu chí thiết kế khai báo trước, không được gán thành kết luận từ paper. Xem [giao thức đầy đủ](../docs/REQUEST_BUDGET_STUDY.md).

## Kiểm tra và bằng chứng

- [Cấu hình](../configs/request_policy_study_v2.json), [contract](../artifacts/week7/request_policy_v2/contract.json), [danh sách 57 yêu cầu](../artifacts/week7/request_policy_v2/tasks.json), [checksum task/reference](../artifacts/week7/request_policy_v2/prepared_integrity.json).
- [Runner theo giai đoạn](../scripts/run_request_policy_study_v2.py), [phân nhóm/chọn trần](../scripts/request_policy_core.py), [áp policy cho yêu cầu mới](../scripts/apply_request_budget.py), [audit/export offline](../scripts/audit_request_policy_v2.py).
- [Ledger API](../artifacts/week7/request_policy_v2/ledger.jsonl), [log kiểm tra model](../artifacts/week7/request_policy_v2/gate.log), [test policy](../tests/test_request_policy.py).

### Kiểm tra chất lượng model

Kết quả gate: **đạt**. [Chi tiết](../artifacts/week7/request_policy_v2/quality_gate.json).

| Phiên | Tăng F1 so LR | Gần mốc tham chiếu | ML thành công | USD |
| --- | ---: | --- | ---: | ---: |
| gate_moons_maximize | 0.09531 | True | 100% | 0.02288 |
| gate_mixed_maximize | 0.07111 | True | 100% | 0.02420 |
| gate_high_dim_maximize | 0.07873 | True | 100% | 0.02338 |

- [Bảng chọn trên hiệu chỉnh](../artifacts/week7/request_policy_v2/selected_caps.json).

- [Gate chất lượng sau hiệu chỉnh](../artifacts/week7/request_policy_v2/training_quality_gate.json).

- [Kết quả xác nhận](../artifacts/week7/request_policy_v2/validated_policy.json).

- [Kiểm chứng độc lập](../artifacts/week7/request_policy_v2/verification.json).

- [Policy được xuất](../artifacts/week7/request_policy_v2/policy.json).

### Trần theo nhóm sau xác nhận

| Nhóm | Trần đã xác nhận (USD) | Đạt / số mẫu xác nhận |
| --- | ---: | --- |
| maximize__numeric | 0.16 | 100% / 3 |
| maximize__structured | 0.16 | 100% / 3 |
| target_modest__numeric | Chưa có | 33% / 3 |
| target_modest__structured | Chưa có | 67% / 3 |
| target_stretch__numeric | Chưa có | 0% / 3 |
| target_stretch__structured | Chưa có | 0% / 3 |

### Trần vận hành cho cả sáu nhóm

Bổ sung theo yêu cầu 31/10, giữ riêng trạng thái chất lượng. [Policy vận hành](../artifacts/week7/request_policy_v2/operating_policy.json), [căn cứ phân nhóm](../docs/REQUEST_GROUPING_RATIONALE.md).

| Nhóm | Trần vận hành USD | Đạt xác nhận | Gate chất lượng |
| --- | ---: | --- | --- |
| maximize__numeric | 0.16 | 3/3 | Đạt |
| maximize__structured | 0.16 | 3/3 | Đạt |
| target_modest__numeric | 0.16 | 1/3 | Không đạt; best effort |
| target_modest__structured | 0.16 | 2/3 | Không đạt; best effort |
| target_stretch__numeric | 0.24 | 1/3 | Không đạt; best effort |
| target_stretch__structured | 0.24 | 0/3 | Không đạt; best effort |

## Hạn chế và việc chưa làm

Sáu mẫu hiệu chỉnh và ba mẫu xác nhận mỗi nhóm là pilot, chưa bảo đảm tỷ lệ thành công trên mọi bài toán thực. Các ngưỡng pressure mới thử ở 0,10/0,40; phân nhóm giá trị trung gian là giả thuyết cần tiếp tục xác nhận. Bài toán ngoài phạm vi/nhóm chưa đạt không được tự cấp trần. Chưa chấm rubric định tính hoặc chạy benchmark chính.

## Bước tiếp theo

Tiến trình chỉ đi tiếp khi các gate đạt. Lỗi chất lượng/hạ tầng/ngân sách thì lưu bằng chứng và dừng để xử lý; không tự tăng chi. Khi policy có kết quả, rà soát các nhóm đạt/chưa đạt và phạm vi áp dụng trước benchmark tuần 7.
