# Thử nghiệm cải thiện Agent v5

**17/11/2026 — Kết luận:** đã cải thiện Blood Transfusion từ **0,557601 lên 0,607048** trên trung bình ba seed; chưa cải thiện đồng đều trên các ca khác. Chưa thay bản chính.

Sửa ba điểm: schema yêu cầu khám phá model chưa thử; context báo độ phủ/đình trệ/class weight; chuẩn hóa và chặn cấu hình tương đương. Giữ cùng model LLM, folds, seed và cap v2.

| Dataset / seed | Test bản cũ | Test v5 | Chênh lệch |
| --- | ---: | ---: | ---: |
| Blood Transfusion / 42 | 0.573799 | 0.669958 | +0.096159 |
| Blood Transfusion / 137 | 0.522459 | 0.593247 | +0.070788 |
| Blood Transfusion / 2026 | 0.576544 | 0.557938 | -0.018606 |
| KC2 / 42 | 0.710832 | 0.691176 | -0.019656 |
| QSAR / 42 | 0.830181 | 0.830181 | +0.000000 |

Blood vẫn thấp hơn TPE 0,619320 và bản không feedback 0,629642 trên ba seed. Không kết luận đã vượt các baseline.

5/5 ca phủ đủ 8 model trong 8 lượt đầu. Thắng/hòa/thua bản cũ: **2/1/2**. Đây là chạy mới trên năm ca đã khóa trước, đối chiếu log cũ; test đã từng được xem, nên là kết quả phát triển, không phải xác nhận độc lập.

Chi phí usage **0,407511 USD**; tổng nghiên cứu tính vào ngân sách **4,711804/5 USD**. Không ghép các ca tăng vào bảng benchmark chính.

| Ca | Quyết định trước train | Kết quả refit/test |
| --- | --- | --- |
| case_1464_42_maximize | [decisions](../artifacts/planning_v5/sessions/case_1464_42_maximize/decisions.jsonl) | [final evaluation](../artifacts/planning_v5/sessions/case_1464_42_maximize/final_evaluation.json) |
| case_1464_137_maximize | [decisions](../artifacts/planning_v5/sessions/case_1464_137_maximize/decisions.jsonl) | [final evaluation](../artifacts/planning_v5/sessions/case_1464_137_maximize/final_evaluation.json) |
| case_1464_2026_maximize | [decisions](../artifacts/planning_v5/sessions/case_1464_2026_maximize/decisions.jsonl) | [final evaluation](../artifacts/planning_v5/sessions/case_1464_2026_maximize/final_evaluation.json) |
| case_1063_42_maximize | [decisions](../artifacts/planning_v5/sessions/case_1063_42_maximize/decisions.jsonl) | [final evaluation](../artifacts/planning_v5/sessions/case_1063_42_maximize/final_evaluation.json) |
| case_1494_42_maximize | [decisions](../artifacts/planning_v5/sessions/case_1494_42_maximize/decisions.jsonl) | [final evaluation](../artifacts/planning_v5/sessions/case_1494_42_maximize/final_evaluation.json) |

[Báo cáo 040](../reports/040-agent-v5-exploration-experiment.md) · [Bảng số liệu máy đọc](../artifacts/planning_v5/comparison.json).
