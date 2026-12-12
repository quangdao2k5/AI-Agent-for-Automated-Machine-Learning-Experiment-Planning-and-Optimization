# Benchmark LLM dưới policy v2 — từng case

Replay tuần tự theo guard; không dùng kết quả sau bước đầu tiên không đủ ngân sách. Chỉ 4 response mới; lịch sử v1 giữ nguyên.

| Model | Case | Cap v2 USD | Số response v1 → v2 | Chi phí tiền tố v2 USD | Best CV | Dừng |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| GPT-5 mini low | [case_1120_42_target_2](../../../artifacts/week7/grounded_stage3_v4/live/case_1120_42_target_2/decisions.jsonl) | 0.021 | 1 → 1 | 0.00403600 | 0.844802 | target_met |
| GPT-5 mini low | [case_1489_42_target_2](../../../artifacts/week7/grounded_stage3_v4/live/case_1489_42_target_2/decisions.jsonl) | 0.071 | 10 → 10 | 0.03970475 | 0.879748 | target_met |
| GPT-5 mini low | [case_15_42_target_1](../../../artifacts/week7/grounded_stage3_v4/live/case_15_42_target_1/decisions.jsonl) | 0.041 | 9 → 9 | 0.03465650 | 0.972450 | target_met |
| GPT-5 mini low | [case_1485_42_target_1](../../../artifacts/week7/grounded_stage3_v4/live/case_1485_42_target_1/decisions.jsonl) | 0.022 | 2 → 2 | 0.00822850 | 0.786428 | target_met |
| GPT-5 mini low | [case_37_42_maximize](../../../artifacts/week7/grounded_stage3_v4/live/case_37_42_maximize/decisions.jsonl) | 0.089 | 24 → 19 | 0.07900825 | 0.740763 | v2_budget_stop |
| GPT-5 mini low | [case_15_42_maximize](../../../artifacts/week7/grounded_stage3_v4/live/case_15_42_maximize/decisions.jsonl) | 0.104 | 19 → 23 | 0.09664525 | 0.978457 | completed |
| GPT-5.4 nano low | [case_1120_42_target_2](../../../artifacts/week7/model_selection_v1/live/nano/case_1120_42_target_2/decisions.jsonl) | 0.021 | 5 → 5 | 0.01025085 | 0.847204 | target_met |
| GPT-5.4 nano low | [case_1489_42_target_2](../../../artifacts/week7/model_selection_v1/live/nano/case_1489_42_target_2/decisions.jsonl) | 0.071 | 11 → 11 | 0.02472600 | 0.879555 | target_met |
| GPT-5.4 nano low | [case_15_42_target_1](../../../artifacts/week7/model_selection_v1/live/nano/case_15_42_target_1/decisions.jsonl) | 0.041 | 11 → 11 | 0.02437440 | 0.972395 | target_met |
| GPT-5.4 nano low | [case_1485_42_target_1](../../../artifacts/week7/model_selection_v1/live/nano/case_1485_42_target_1/decisions.jsonl) | 0.022 | 10 → 7 | 0.01760700 | 0.543408 | v2_budget_stop |
| GPT-5.4 nano low | [case_37_42_maximize](../../../artifacts/week7/model_selection_v1/live/nano/case_37_42_maximize/decisions.jsonl) | 0.089 | 23 → 23 | 0.05576870 | 0.742292 | completed |
| GPT-5.4 nano low | [case_15_42_maximize](../../../artifacts/week7/model_selection_v1/live/nano/case_15_42_maximize/decisions.jsonl) | 0.104 | 18 → 18 | 0.04185330 | 0.972544 | invalid_output_stop |
| GPT-4.1 mini | [case_1120_42_target_2](../../../artifacts/week7/model_selection_v1/live/mini41/case_1120_42_target_2/decisions.jsonl) | 0.021 | 1 → 1 | 0.00246360 | 0.858100 | target_met |
| GPT-4.1 mini | [case_1489_42_target_2](../../../artifacts/week7/model_selection_v1/live/mini41/case_1489_42_target_2/decisions.jsonl) | 0.071 | 14 → 14 | 0.04997320 | 0.883196 | target_met |
| GPT-4.1 mini | [case_15_42_target_1](../../../artifacts/week7/model_selection_v1/live/mini41/case_15_42_target_1/decisions.jsonl) | 0.041 | 7 → 7 | 0.02368360 | 0.972477 | target_met |
| GPT-4.1 mini | [case_1485_42_target_1](../../../artifacts/week7/model_selection_v1/live/mini41/case_1485_42_target_1/decisions.jsonl) | 0.022 | 2 → 2 | 0.00659080 | 0.683992 | target_met |
| GPT-4.1 mini | [case_37_42_maximize](../../../artifacts/week7/model_selection_v1/live/mini41/case_37_42_maximize/decisions.jsonl) | 0.089 | 5 → 5 | 0.01531680 | 0.737168 | invalid_output_stop |
| GPT-4.1 mini | [case_15_42_maximize](../../../artifacts/week7/model_selection_v2/live/mini41/case_15_42_maximize/decisions.jsonl) | 0.104 | 20 → 24 | 0.08803960 | 0.976533 | invalid_output_stop |
