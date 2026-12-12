# Witness trên giao thức 9 fold — sàng lọc 25/11/2026

Target là macro-F1 đo lại từ cấu hình công khai trong registry; không phải accuracy công bố. Cùng 3 seed × (3 fold chính + 3 fold seed 731 + 3 fold seed 991). Không mở test.

| Dataset | Seed | LR | Target thấp | Target cao | Qua ngưỡng cũ? |
| --- | ---: | ---: | ---: | ---: | --- |
| breast-w | 42 | 0.961447 | 0.966878 | 0.973107 | Có |
| breast-w | 137 | 0.954125 | 0.958601 | 0.959575 | Không |
| breast-w | 2026 | 0.958329 | 0.959306 | 0.960375 | Không |
| madelon | 42 | 0.532759 | — | — | Chỉ 1 target cải thiện |
| madelon | 137 | 0.533191 | — | — | Chỉ 1 target cải thiện |
| madelon | 2026 | 0.539739 | — | — | Chỉ 1 target cải thiện |
| qsar-biodeg | 42 | 0.862051 | — | — | Chỉ 0 target cải thiện |
| qsar-biodeg | 137 | 0.847780 | — | — | Chỉ 0 target cải thiện |
| qsar-biodeg | 2026 | 0.853536 | — | — | Chỉ 0 target cải thiện |
| MagicTelescope | 42 | 0.755934 | 0.793509 | 0.856155 | Có |
| MagicTelescope | 137 | 0.755153 | 0.791809 | 0.859571 | Có |
| MagicTelescope | 2026 | 0.757414 | 0.791175 | 0.856270 | Không |
| phoneme | 42 | 0.682879 | 0.824129 | 0.878563 | Không |
| phoneme | 137 | 0.673870 | 0.825000 | 0.880879 | Không |
| phoneme | 2026 | 0.674308 | 0.821505 | 0.873879 | Không |
| blood-transfusion-service-center | 42 | 0.550601 | 0.555205 | 0.601056 | Không |
| blood-transfusion-service-center | 137 | 0.565086 | 0.609161 | 0.649267 | Không |
| blood-transfusion-service-center | 2026 | 0.534340 | 0.564506 | 0.608070 | Không |

Ngưỡng cũ chỉ dùng chẩn đoán: nó được fit bằng score 3 fold trước đây, chưa trở thành partition v3 đã xác nhận. Không đổi tên hai target cùng phía thành hai nhóm khác nhau.

Đã kiểm tra 162 kết quả 3 fold, tổng hợp thành 54 kết quả 9 fold. 111 khối 3 fold đo mới, 51 khối dùng lại. API LLM: 0 USD.

Chưa mở hiệu chỉnh USD: phải bổ sung nguồn/cặp hợp lệ hoặc sửa cách phân tầng trên development trước, đồng thời tách dataset xác nhận mới. Không bỏ QSAR hay đổi LR để biến nguồn yếu thành target hợp lệ.

[Toàn bộ nguồn/cấu hình/loại trừ khóa trước khi đo](contract.json) · [Kết quả và hash](evidence.json) · [Kiểm tra và coverage](verification.json)
