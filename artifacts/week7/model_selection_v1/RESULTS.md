# Kết quả chọn LLM trong trần

Chọn **GPT-5 mini, low** cho benchmark tiếp theo. Xem [báo cáo](../../../reports/029-llm-selection-under-caps.md) và [cấu hình đã chọn](../../../configs/selected_llm_v1.json).

| Model | Case | Best CV | Target | Trạng thái | USD bảo thủ / trần | API / ML mới |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| GPT-5 mini (replay) | [case_1120_42_target_2](../grounded_stage3_v4/live/case_1120_42_target_2/summary.json) | 0.844802 | 0.795991 | target_met | 0.004036 / 0.04 | 1 / 1 |
| GPT-5 mini (replay) | [case_1489_42_target_2](../grounded_stage3_v4/live/case_1489_42_target_2/summary.json) | 0.879748 | 0.879555 | target_met | 0.039705 / 0.09 | 10 / 10 |
| GPT-5 mini (replay) | [case_15_42_target_1](../grounded_stage3_v4/live/case_15_42_target_1/summary.json) | 0.972450 | 0.972395 | target_met | 0.034656 / 0.06 | 9 / 9 |
| GPT-5 mini (replay) | [case_1485_42_target_1](../grounded_stage3_v4/live/case_1485_42_target_1/summary.json) | 0.786428 | 0.682070 | target_met | 0.008228 / 0.04 | 2 / 2 |
| GPT-5 mini (replay) | [case_37_42_maximize](../grounded_stage3_v4/live/case_37_42_maximize/summary.json) | 0.740763 | Maximize | completed | 0.102348 / 0.14 | 24 / 23 |
| GPT-5 mini (replay) | [case_15_42_maximize](../grounded_stage3_v4/live/case_15_42_maximize/summary.json) | 0.978457 | Maximize | replay_cap_stop | 0.077578 / 0.10 | 19 / 19 |
| GPT-5.4 nano | [case_1120_42_target_2](live/nano/case_1120_42_target_2/summary.json) | 0.847204 | 0.795991 | target_met | 0.010251 / 0.04 | 5 / 5 |
| GPT-5.4 nano | [case_1489_42_target_2](live/nano/case_1489_42_target_2/summary.json) | 0.879555 | 0.879555 | target_met | 0.024726 / 0.09 | 11 / 11 |
| GPT-5.4 nano | [case_15_42_target_1](live/nano/case_15_42_target_1/summary.json) | 0.972395 | 0.972395 | target_met | 0.024374 / 0.06 | 11 / 11 |
| GPT-5.4 nano | [case_1485_42_target_1](live/nano/case_1485_42_target_1/summary.json) | 0.576253 | 0.682070 | budget_exhausted | 0.025657 / 0.04 | 10 / 8 |
| GPT-5.4 nano | [case_37_42_maximize](live/nano/case_37_42_maximize/summary.json) | 0.742292 | Maximize | completed | 0.055769 / 0.14 | 23 / 23 |
| GPT-5.4 nano | [case_15_42_maximize](live/nano/case_15_42_maximize/summary.json) | 0.972544 | Maximize | invalid_output_stop | 0.041853 / 0.10 | 18 / 16 |
| GPT-4.1 mini | [case_1120_42_target_2](live/mini41/case_1120_42_target_2/summary.json) | 0.858100 | 0.795991 | target_met | 0.002464 / 0.04 | 1 / 1 |
| GPT-4.1 mini | [case_1489_42_target_2](live/mini41/case_1489_42_target_2/summary.json) | 0.883196 | 0.879555 | target_met | 0.049973 / 0.09 | 14 / 14 |
| GPT-4.1 mini | [case_15_42_target_1](live/mini41/case_15_42_target_1/summary.json) | 0.972477 | 0.972395 | target_met | 0.023684 / 0.06 | 7 / 7 |
| GPT-4.1 mini | [case_1485_42_target_1](live/mini41/case_1485_42_target_1/summary.json) | 0.683992 | 0.682070 | target_met | 0.006591 / 0.04 | 2 / 2 |
| GPT-4.1 mini | [case_37_42_maximize](live/mini41/case_37_42_maximize/summary.json) | 0.737168 | Maximize | invalid_output_stop | 0.015317 / 0.14 | 5 / 3 |
| GPT-4.1 mini | [case_15_42_maximize](live/mini41/case_15_42_maximize/summary.json) | 0.976533 | Maximize | budget_exhausted | 0.071381 / 0.10 | 20 / 19 |

Link summary của GPT-5 mini là artifact lịch sử nguyên bản; dòng bảng ở đây lấy tiền tố trong trần mới. Với Breast-w maximize, summary lịch sử có thể ghi số lượt lớn hơn replay. [analysis.json](analysis.json) là số liệu được dùng để xếp hạng.

Trạng thái `budget_exhausted` nghĩa là không đủ dự phòng cho request tiếp theo, không nhất thiết đã tiêu hết trần. `invalid_output_stop` là dừng sau hai proposal bị từ chối liên tiếp. Không loại những phiên này khỏi so sánh.

**Chi mới:** 0.34500392 USD theo usage; 0.35203880 USD bảo thủ. Không cộng phí replay vào chi mới.

![Chi phí và điểm CV](cost_quality.png)

Chấm cuối đường là điểm dừng thật; không kéo dài đường sau khi dừng. Trục dọc khác nhau giữa dataset; không so chiều cao trực quan giữa các ô.

[Minh họa reasoning](reasoning_examples.md) · [Kiểm chứng](verification.json) · [Ledger](ledger.jsonl)
