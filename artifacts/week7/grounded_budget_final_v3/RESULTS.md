# Trần đã chốt và kết quả xác nhận của pilot

Policy được khóa trước các phiên xác nhận; không chỉnh trần theo kết quả xác nhận.

| Nhóm | Trần API/phiên | Chi phí căn cứ lớn nhất | Hiệu chỉnh (case/dataset) | Xác nhận |
| --- | ---: | ---: | ---: | --- |
| Đạt ngưỡng, khoảng cải thiện thấp hơn — A | $0.04 | $0.01383725 | 3/1 | 2/2 đạt target; 2 dataset |
| Đạt ngưỡng, khoảng cải thiện cao hơn — A | $0.09 | $0.06424625 | 3/2 | 2/2 đạt target; 1 dataset |
| Đạt ngưỡng, khoảng cải thiện thấp hơn — B | $0.06 | $0.03465650 | 3/1 | 1/1 đạt target; 1 dataset |
| Đạt ngưỡng, khoảng cải thiện cao hơn — B | $0.04 | $0.01514625 | 3/1 | 1/2 đạt target; 1 dataset |
| Maximize — A | $0.14 | $0.10905275 | 3/3 | 4/4 cải thiện LR; 4 dataset |
| Maximize — B | $0.10 | $0.07347925 | 3/2 | 2/2 cải thiện LR; 2 dataset |

Tổng đợt mới: **1.89725835 USD theo usage / 1.99105275 USD bảo thủ**, còn **3.00894725 USD**.
Trần = làm tròn lên cent (căn cứ lớn nhất + 0,022548 USD dự phòng request). Căn cứ target là phí lần đầu đạt; phiên chưa đạt giữ chi phí toàn phiên và ghi bị giới hạn. Căn cứ maximize là phí lần đầu giữ 95% phần cải thiện của quỹ đạo hiệu chỉnh; riêng MAGIC gián đoạn lấy toàn bộ phí bảo thủ (gồm reservation timeout), không giả định đã quan sát đầy đủ 24 kết quả.

## Từng phiên xác nhận

| Case | Nhóm | LR | Target | Best CV | Gain | API | ML đạt/tổng | USD thực | USD bảo thủ | Trần | Kết thúc |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [case_1046_137_target_1](validation/live/case_1046_137_target_1/decisions.jsonl) | target_higher_gap__numeric | 0.829370 | 0.914300 | 0.934517 | 0.105147 | 3 | 3/3 | 0.00964750 | 0.00964750 | 0.09 | target_met |
| [case_1046_42_maximize](validation/live/case_1046_42_maximize/decisions.jsonl) | maximize__numeric | 0.830985 | maximize | 0.944446 | 0.113462 | 23 | 23/23 | 0.09455875 | 0.09455875 | 0.14 | completed |
| [case_1046_42_target_1](validation/live/case_1046_42_target_1/decisions.jsonl) | target_higher_gap__numeric | 0.830985 | 0.916094 | 0.939949 | 0.108964 | 7 | 7/7 | 0.02742325 | 0.02742325 | 0.09 | target_met |
| [case_1063_137_maximize](validation/live/case_1063_137_maximize/decisions.jsonl) | maximize__numeric | 0.726458 | maximize | 0.772899 | 0.046441 | 24 | 23/23 | 0.10296155 | 0.10451675 | 0.14 | completed |
| [case_1462_2026_maximize](validation/live/case_1462_2026_maximize/decisions.jsonl) | maximize__numeric | 0.979775 | maximize | 0.998154 | 0.018380 | 23 | 23/23 | 0.09504600 | 0.09504600 | 0.14 | completed |
| [case_1462_2026_target_1](validation/live/case_1462_2026_target_1/decisions.jsonl) | target_lower_gap__numeric | 0.979775 | 0.980609 | 0.980697 | 0.000923 | 2 | 2/2 | 0.00738050 | 0.00738050 | 0.04 | target_met |
| [case_1464_42_maximize](validation/live/case_1464_42_maximize/decisions.jsonl) | maximize__numeric | 0.553332 | maximize | 0.679315 | 0.125984 | 23 | 23/23 | 0.09545400 | 0.09545400 | 0.14 | completed |
| [case_1464_42_target_2](validation/live/case_1464_42_target_2/decisions.jsonl) | target_lower_gap__numeric | 0.553332 | 0.604324 | 0.656233 | 0.102901 | 2 | 2/2 | 0.00756350 | 0.00756350 | 0.04 | target_met |
| [case_1494_42_maximize](validation/live/case_1494_42_maximize/decisions.jsonl) | maximize__structured | 0.859196 | maximize | 0.860655 | 0.001459 | 19 | 17/17 | 0.07184270 | 0.09571550 | 0.10 | interrupted |
| [case_41138_137_target_1](validation/live/case_41138_137_target_1/decisions.jsonl) | target_lower_gap__structured | 0.856837 | 0.890458 | 0.894925 | 0.038088 | 2 | 2/2 | 0.00774225 | 0.00774225 | 0.06 | target_met |
| [case_41138_2026_target_1](validation/live/case_41138_2026_target_1/decisions.jsonl) | target_higher_gap__structured | 0.854430 | 0.898458 | 0.899095 | 0.044664 | 3 | 3/3 | 0.01150925 | 0.01150925 | 0.04 | target_met |
| [case_41138_42_target_1](validation/live/case_41138_42_target_1/decisions.jsonl) | target_higher_gap__structured | 0.851810 | 0.891890 | 0.880085 | 0.028275 | 5 | 3/5 | 0.02063750 | 0.02063750 | 0.04 | budget_exhausted |
| [case_41138_137_maximize](../grounded_budget_final_tail/validation/live/case_41138_137_maximize/decisions.jsonl) | maximize__structured | 0.856837 | maximize | 0.906783 | 0.049947 | 18 | 16/18 | 0.08207300 | 0.08207300 | 0.10 | budget_exhausted |

## Độ nhạy với phần lợi ích giữ lại (chỉ hiệu chỉnh)

| Phần gain giữ lại | Maximize A | Maximize B |
| --- | ---: | ---: |
| 90% | $0.14 | $0.10 |
| 95% | $0.14 | $0.10 |
| 100% | $0.14 | $0.13 |

Đây là phân tích offline từ cùng log; tiêu chí chọn vẫn là 95% đã khóa, không thay sau xác nhận.

## Phạm vi kết luận

- Chốt được sáu **trần vận hành** và thực thi chúng trên dataset riêng. Không gọi trần là bảo đảm chất lượng; tỷ lệ đạt/không đạt được giữ đầy đủ trong bảng.
- Maximize xác nhận chỉ đo gain trong ngân sách, chưa có quỹ đạo dài hơn cùng phiên để xác nhận giữ 95% lợi ích ngoài mẫu.
- Model/prompt/registry/splits/giá đã khóa; mẫu pilot còn nhỏ, seed trên cùng dataset phụ thuộc. Không khẳng định tối ưu toàn cục hoặc tổng quát hóa trên test.
- Ngân sách chỉ gồm API, không phải giá thuê CPU hoặc toàn bộ chi phí nghiên cứu. Các phiên cũ có lỗi vẫn có trong ledger tổng, không dùng để fit policy.

[Kết luận máy đọc được](conclusions.json) · [Policy](../../../configs/grounded_cost_policy_v1.json) · [Quy tắc và căn cứ](../../../docs/GROUNDED_CAP_METHOD.md)
