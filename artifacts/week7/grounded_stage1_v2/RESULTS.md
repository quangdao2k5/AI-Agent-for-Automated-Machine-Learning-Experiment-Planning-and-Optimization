# Kết quả giai đoạn 1 — bộ case có witness

Số tiền đo từ usage, chưa phải trần đã xác nhận cho nhóm. Chỉ gồm case hiệu chỉnh.

| Case | Nhóm | LR | Target | Best CV | API | USD | Trạng thái |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [case_1120_42_target_2](live/case_1120_42_target_2/decisions.jsonl) | target_lower_gap__numeric | 0.756448 | 0.795991 | 0.852359 | 3 | 0.00943150 | target_met |
| [case_1489_42_target_2](live/case_1489_42_target_2/decisions.jsonl) | target_higher_gap__numeric | 0.683973 | 0.879555 | 0.874600 | 7 | 0.02398425 | paused |
| [case_15_42_target_1](live/case_15_42_target_1/decisions.jsonl) | target_lower_gap__structured | 0.964171 | 0.972395 | 0.972544 | 4 | 0.01317650 | target_met |
| [case_1485_42_target_1](live/case_1485_42_target_1/decisions.jsonl) | target_higher_gap__structured | 0.539237 | 0.682070 | 0.786428 | 1 | 0.00321275 | target_met |
| [case_37_42_maximize](live/case_37_42_maximize/decisions.jsonl) | maximize__numeric | 0.731371 | maximize | 0.740763 | 7 | 0.02511350 | paused |
| [case_15_42_maximize](live/case_15_42_maximize/decisions.jsonl) | maximize__structured | 0.964171 | maximize | 0.976470 | 7 | 0.02373250 | paused |

Giai đoạn này: **0.09865100 USD**. Tổng đợt mới gồm probe: **0.10177675 USD**.

Phiên `paused` dừng ở checkpoint vận hành, có thể tiếp tục cùng hợp đồng; không coi là đã tìm tối ưu hoặc Agent không thể đạt target.
Mỗi nhóm chỉ có một case/seed ở giai đoạn này. Chưa chạy phía xác nhận; không lấy phí một case làm trần cho cả nhóm.

[Quỹ đạo điểm–chi phí và kiểm tra](analysis.json) · [Review lượt đầu](initial_review.json)
