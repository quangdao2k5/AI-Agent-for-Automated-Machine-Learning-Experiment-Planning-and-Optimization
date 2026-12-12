# Kết quả giai đoạn 3 — bộ case có witness

Số tiền đo từ usage, chưa phải trần đã xác nhận cho nhóm. Chỉ gồm case hiệu chỉnh.

| Case | Nhóm | LR | Target | Best CV | API | USD | Trạng thái |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [case_1120_42_target_2](live/case_1120_42_target_2/decisions.jsonl) | target_lower_gap__numeric | 0.756448 | 0.795991 | 0.844802 | 1 | 0.00403600 | target_met |
| [case_1489_42_target_2](live/case_1489_42_target_2/decisions.jsonl) | target_higher_gap__numeric | 0.683973 | 0.879555 | 0.879748 | 10 | 0.03970475 | target_met |
| [case_15_42_target_1](live/case_15_42_target_1/decisions.jsonl) | target_lower_gap__structured | 0.964171 | 0.972395 | 0.972450 | 9 | 0.03465650 | target_met |
| [case_1485_42_target_1](live/case_1485_42_target_1/decisions.jsonl) | target_higher_gap__structured | 0.539237 | 0.682070 | 0.786428 | 2 | 0.00822850 | target_met |
| [case_37_42_maximize](live/case_37_42_maximize/decisions.jsonl) | maximize__numeric | 0.731371 | maximize | 0.740763 | 24 | 0.10102345 | completed |
| [case_15_42_maximize](live/case_15_42_maximize/decisions.jsonl) | maximize__structured | 0.964171 | maximize | 0.978457 | 23 | 0.09664525 | completed |

Giai đoạn này: **0.28429445 USD**. Tổng đợt mới gồm probe: **0.72979175 USD**.

Phiên `paused` dừng ở checkpoint vận hành, có thể tiếp tục cùng hợp đồng; không coi là đã tìm tối ưu hoặc Agent không thể đạt target.
Mỗi nhóm chỉ có một case/seed ở giai đoạn này. Chưa chạy phía xác nhận; không lấy phí một case làm trần cho cả nhóm.

[Quỹ đạo điểm–chi phí và kiểm tra](analysis.json) · [Review lượt đầu](initial_review.json)
