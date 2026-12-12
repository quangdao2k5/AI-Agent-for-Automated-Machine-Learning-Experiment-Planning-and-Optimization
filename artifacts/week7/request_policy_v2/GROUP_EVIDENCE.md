# Minh chứng trần theo sáu nhóm

Sinh từ log bằng `scripts/summarize_request_policy.py`; không gọi API. Trần dưới đây gắn với GPT-5 mini, registry và guard đã khóa.

## Trần vận hành cho đủ sáu nhóm

| Nhóm | Trần USD/phiên | Xác nhận tại trần | Đạt cả hai gate chất lượng |
| --- | ---: | --- | --- |
| 1 — Ngưỡng cải thiện nhỏ, dữ liệu A | 0.16 | 1/3 | Không; best effort |
| 2 — Ngưỡng cải thiện nhỏ, dữ liệu B | 0.16 | 2/3 | Không; best effort |
| 3 — Ngưỡng cải thiện lớn, dữ liệu A | 0.24 | 1/3 | Không; best effort |
| 4 — Ngưỡng cải thiện lớn, dữ liệu B | 0.24 | 0/3 | Không; best effort |
| 5 — Tìm best, dữ liệu A | 0.16 | 3/3 | Có |
| 6 — Tìm best, dữ liệu B | 0.16 | 3/3 | Có |

Trần vận hành được chọn từ hiệu chỉnh và giữ nguyên khi xác nhận. Có trần không đồng nghĩa bảo đảm đạt target; case gián đoạn vẫn nằm trong mẫu số.

## Quy tắc chứng nhận chất lượng ban đầu

| Nhóm | 0,12 USD: đạt/đã chạy | 0,16 USD | 0,24 USD | Chọn từ hiệu chỉnh | Xác nhận | Trần đạt tiêu chí pilot |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| 1 — Ngưỡng cải thiện nhỏ, dữ liệu A | 4/6 | 5/6 | 6/6 | 0.16 | 1/3 | Không đạt/chưa xác nhận |
| 2 — Ngưỡng cải thiện nhỏ, dữ liệu B | 4/6 | 6/6 | 6/6 | 0.16 | 2/3 | Không đạt/chưa xác nhận |
| 3 — Ngưỡng cải thiện lớn, dữ liệu A | 3/6 | 4/6 | 4/6 | Không chọn | Không chạy: không đạt hiệu chỉnh | Không đạt/chưa xác nhận |
| 4 — Ngưỡng cải thiện lớn, dữ liệu B | 3/6 | 3/6 | 4/6 | Không chọn | Không chạy: không đạt hiệu chỉnh | Không đạt/chưa xác nhận |
| 5 — Tìm best, dữ liệu A | 3/6 | 6/6 | 6/6 | 0.16 | 3/3 | 0.16 |
| 6 — Tìm best, dữ liệu B | 4/6 | 6/6 | 6/6 | 0.16 | 3/3 | 0.16 |

Chọn mức thấp nhất đạt ≥80% trên hiệu chỉnh (5/6) rồi xác nhận riêng (3/3). Không chứng nhận mức lớn nhất nếu chất lượng vẫn không đạt. “Không chạy” trong bảng này chỉ nói quy trình chứng nhận gốc; kết quả xác nhận bổ sung cho trần best effort nằm ở bảng vận hành phía trên.

## Chi tiết từng case

Usage là phần phí đã ghi nhận; case gián đoạn có thể còn request chưa rõ phí, được giữ reservation trong ledger. Trạng thái và chi phí bảo thủ nằm trong log liên kết.

| Case / seed | Nhóm | Baseline | Ngưỡng nghiệm thu | Best CV | Đạt | USD theo usage | Lượt đầu đạt | Bằng chứng |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| train_linear_maximize / 301 | maximize__numeric | 0.97875 | 0.97751 | 0.98875 | Có | 0.088742 | 2 | [Log](sessions/train_linear_maximize/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_linear_0p1 / 301 | target_modest__numeric | 0.97875 | 0.98088 | 0.98875 | Có | 0.085432 | 8 | [Log](sessions/train_linear_0p1/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_linear_0p4 / 301 | target_stretch__numeric | 0.97875 | 0.98725 | 0.99000 | Có | 0.083381 | 9 | [Log](sessions/train_linear_0p4/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_moons_maximize / 301 | maximize__numeric | 0.87864 | 0.95000 | 0.96000 | Có | 0.086105 | 5 | [Log](sessions/train_moons_maximize/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_moons_0p1 / 301 | target_modest__numeric | 0.87864 | 0.89078 | 0.96000 | Có | 0.082686 | 4 | [Log](sessions/train_moons_0p1/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_moons_0p4 / 301 | target_stretch__numeric | 0.87864 | 0.92719 | 0.96000 | Có | 0.084548 | 2 | [Log](sessions/train_moons_0p4/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_noisy_maximize / 301 | maximize__numeric | 0.79840 | 0.80973 | 0.81973 | Có | 0.084834 | 9 | [Log](sessions/train_noisy_maximize/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_noisy_0p1 / 301 | target_modest__numeric | 0.79840 | 0.81856 | 0.82346 | Có | 0.082519 | 19 | [Log](sessions/train_noisy_0p1/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_noisy_0p4 / 301 | target_stretch__numeric | 0.79840 | 0.87904 | 0.81973 | Không | 0.089866 | — | [Log](sessions/train_noisy_0p4/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_mixed_maximize / 301 | maximize__structured | 0.87104 | 0.90991 | 0.91991 | Có | 0.084329 | 11 | [Log](sessions/train_mixed_maximize/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_mixed_0p1 / 301 | target_modest__structured | 0.87104 | 0.88394 | 0.91990 | Có | 0.090159 | 2 | [Log](sessions/train_mixed_0p1/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_mixed_0p4 / 301 | target_stretch__structured | 0.87104 | 0.92263 | 0.92616 | Có | 0.089031 | 23 | [Log](sessions/train_mixed_0p4/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_imbalanced_maximize / 301 | maximize__structured | 0.80545 | 0.79545 | 0.86852 | Có | 0.084064 | 2 | [Log](sessions/train_imbalanced_maximize/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_imbalanced_0p1 / 301 | target_modest__structured | 0.80545 | 0.82490 | 0.86852 | Có | 0.086070 | 8 | [Log](sessions/train_imbalanced_0p1/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_imbalanced_0p4 / 301 | target_stretch__structured | 0.80545 | 0.88327 | 0.86852 | Không | 0.084972 | — | [Log](sessions/train_imbalanced_0p4/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_high_dim_maximize / 301 | maximize__structured | 0.84612 | 0.89241 | 0.92370 | Có | 0.086194 | 2 | [Log](sessions/train_high_dim_maximize/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_high_dim_0p1 / 301 | target_modest__structured | 0.84612 | 0.86151 | 0.92243 | Có | 0.090439 | 2 | [Log](sessions/train_high_dim_0p1/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_high_dim_0p4 / 301 | target_stretch__structured | 0.84612 | 0.90767 | 0.92370 | Có | 0.094349 | 4 | [Log](sessions/train_high_dim_0p4/seed_301/gpt-5-mini-2025-08-07/summary.json) |
| train_linear_maximize / 302 | maximize__numeric | 0.92245 | 0.97625 | 0.98625 | Có | 0.088781 | 13 | [Log](sessions/train_linear_maximize/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_linear_0p1 / 302 | target_modest__numeric | 0.92245 | 0.93020 | 0.98625 | Có | 0.082190 | 4 | [Log](sessions/train_linear_0p1/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_linear_0p4 / 302 | target_stretch__numeric | 0.92245 | 0.95347 | 0.98250 | Có | 0.080748 | 4 | [Log](sessions/train_linear_0p4/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_moons_maximize / 302 | maximize__numeric | 0.87495 | 0.92626 | 0.94624 | Có | 0.090693 | 3 | [Log](sessions/train_moons_maximize/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_moons_0p1 / 302 | target_modest__numeric | 0.87495 | 0.88746 | 0.94500 | Có | 0.083371 | 2 | [Log](sessions/train_moons_0p1/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_moons_0p4 / 302 | target_stretch__numeric | 0.87495 | 0.92497 | 0.93874 | Có | 0.083950 | 5 | [Log](sessions/train_moons_0p4/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_noisy_maximize / 302 | maximize__numeric | 0.74749 | 0.83355 | 0.84355 | Có | 0.085101 | 15 | [Log](sessions/train_noisy_maximize/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_noisy_0p1 / 302 | target_modest__numeric | 0.74749 | 0.77275 | 0.84355 | Có | 0.085984 | 2 | [Log](sessions/train_noisy_0p1__infrastructure_replacement1/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_noisy_0p4 / 302 | target_stretch__numeric | 0.74749 | 0.84850 | 0.83609 | Không | 0.087085 | — | [Log](sessions/train_noisy_0p4/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_mixed_maximize / 302 | maximize__structured | 0.76739 | 0.89614 | 0.90989 | Có | 0.083871 | 9 | [Log](sessions/train_mixed_maximize/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_mixed_0p1 / 302 | target_modest__structured | 0.76739 | 0.79065 | 0.90989 | Có | 0.086148 | 2 | [Log](sessions/train_mixed_0p1/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_mixed_0p4 / 302 | target_stretch__structured | 0.76739 | 0.86043 | 0.90614 | Có | 0.087206 | 2 | [Log](sessions/train_mixed_0p4/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_imbalanced_maximize / 302 | maximize__structured | 0.72247 | 0.71247 | 0.78257 | Có | 0.087723 | 2 | [Log](sessions/train_imbalanced_maximize/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_imbalanced_0p1 / 302 | target_modest__structured | 0.72247 | 0.75023 | 0.78257 | Có | 0.088074 | 7 | [Log](sessions/train_imbalanced_0p1/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_imbalanced_0p4 / 302 | target_stretch__structured | 0.72247 | 0.83348 | 0.78257 | Không | 0.087553 | — | [Log](sessions/train_imbalanced_0p4/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_high_dim_maximize / 302 | maximize__structured | 0.75489 | 0.85991 | 0.89126 | Có | 0.089138 | 2 | [Log](sessions/train_high_dim_maximize/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_high_dim_0p1 / 302 | target_modest__structured | 0.75489 | 0.77940 | 0.87748 | Có | 0.084121 | 4 | [Log](sessions/train_high_dim_0p1/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| train_high_dim_0p4 / 302 | target_stretch__structured | 0.75489 | 0.85293 | 0.89252 | Có | 0.090464 | 2 | [Log](sessions/train_high_dim_0p4/seed_302/gpt-5-mini-2025-08-07/summary.json) |
| validation_linear_maximize / 901 | maximize__numeric | 0.96664 | 0.96499 | 0.97604 | Có | 0.052943 | 2 | [Log](sessions/validation_linear_maximize/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_linear_0p1 / 901 | target_modest__numeric | 0.96664 | 0.96998 | 0.96978 | Không | 0.053790 | — | [Log](sessions/validation_linear_0p1/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_linear_0p4 / 901 | target_stretch__numeric | 0.96664 | 0.97998 | 0.97708 | Không | 0.084477 | — | [Log](sessions/validation_linear_0p4/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_moons_maximize / 901 | maximize__numeric | 0.85933 | 0.93687 | 0.94687 | Có | 0.053732 | 2 | [Log](sessions/validation_moons_maximize__infrastructure_replacement1/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_moons_0p1 / 901 | target_modest__numeric | 0.85933 | 0.87339 | 0.94582 | Có | 0.051168 | 2 | [Log](sessions/validation_moons_0p1/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_moons_0p4 / 901 | target_stretch__numeric | 0.85933 | 0.91560 | 0.93854 | Có | 0.003109 | 2 | [Log](sessions/validation_moons_0p4/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_noisy_maximize / 901 | maximize__numeric | 0.83110 | 0.85039 | 0.85726 | Có | 0.053484 | 9 | [Log](sessions/validation_noisy_maximize/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_noisy_0p1 / 901 | target_modest__numeric | 0.83110 | 0.84799 | 0.84476 | Không | 0.034524 | — | [Log](sessions/validation_noisy_0p1/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_noisy_0p4 / 901 | target_stretch__numeric | 0.83110 | 0.89866 | 0.86353 | Không | 0.088302 | — | [Log](sessions/validation_noisy_0p4/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_mixed_maximize / 901 | maximize__structured | 0.89053 | 0.90350 | 0.91456 | Có | 0.054291 | 4 | [Log](sessions/validation_mixed_maximize/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_mixed_0p1 / 901 | target_modest__structured | 0.89053 | 0.90147 | 0.91456 | Có | 0.054734 | 4 | [Log](sessions/validation_mixed_0p1/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_mixed_0p4 / 901 | target_stretch__structured | 0.89053 | 0.93432 | 0.91456 | Không | 0.091334 | — | [Log](sessions/validation_mixed_0p4/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_imbalanced_maximize / 901 | maximize__structured | 0.88583 | 0.87583 | 0.89593 | Có | 0.053862 | 2 | [Log](sessions/validation_imbalanced_maximize/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_imbalanced_0p1 / 901 | target_modest__structured | 0.88583 | 0.89725 | 0.88583 | Không | 0.006521 | — | [Log](sessions/validation_imbalanced_0p1/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_imbalanced_0p4 / 901 | target_stretch__structured | 0.88583 | 0.93150 | 0.88653 | Không | 0.088860 | — | [Log](sessions/validation_imbalanced_0p4/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_high_dim_maximize / 901 | maximize__structured | 0.88223 | 0.91181 | 0.92495 | Có | 0.054504 | 4 | [Log](sessions/validation_high_dim_maximize/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_high_dim_0p1 / 901 | target_modest__structured | 0.88223 | 0.89401 | 0.89474 | Có | 0.006579 | 3 | [Log](sessions/validation_high_dim_0p1/seed_901/gpt-5-mini-2025-08-07/summary.json) |
| validation_high_dim_0p4 / 901 | target_stretch__structured | 0.88223 | 0.92934 | 0.92598 | Không | 0.089044 | — | [Log](sessions/validation_high_dim_0p4/seed_901/gpt-5-mini-2025-08-07/summary.json) |

Với maximize, ngưỡng nghiệm thu = best của tám cấu hình tham chiếu −0,01; đây là kiểm tra chất lượng, không phải optimum. Với target, dùng đúng ngưỡng yêu cầu.
