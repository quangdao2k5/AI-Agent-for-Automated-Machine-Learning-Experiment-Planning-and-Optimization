# Bảng nguồn → cấu hình → kết quả → target

Bộ mới có 11 dataset, chưa gộp Spambase đã đo trước. Điểm là macro-F1 CV đo lại bằng project; bảng làm tròn 6 chữ số, JSON giữ toàn bộ độ chính xác. Đây là kết quả cấu hình tham chiếu, chưa phải kết quả Agent.

| Dataset / vai trò | Nguồn run | Seed | LR | Cấu hình tham chiếu | Target cải thiện | Kết quả thô |
| --- | --- | ---: | ---: | ---: | --- | --- |
| diabetes / calibration | [decision_tree — 10592111](https://www.openml.org/search?type=run&id=10592111) | 42 | 0.731371 | 0.660015 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/37/seed_42/run_10592111.json) |
| diabetes / calibration | [random_forest — 10588022](https://www.openml.org/search?type=run&id=10588022) | 42 | 0.731371 | 0.694259 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/37/seed_42/run_10588022.json) |
| diabetes / calibration | [decision_tree — 10592111](https://www.openml.org/search?type=run&id=10592111) | 137 | 0.743055 | 0.669997 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/37/seed_137/run_10592111.json) |
| diabetes / calibration | [random_forest — 10588022](https://www.openml.org/search?type=run&id=10588022) | 137 | 0.743055 | 0.728283 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/37/seed_137/run_10588022.json) |
| diabetes / calibration | [decision_tree — 10592111](https://www.openml.org/search?type=run&id=10592111) | 2026 | 0.721683 | 0.679899 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/37/seed_2026/run_10592111.json) |
| diabetes / calibration | [random_forest — 10588022](https://www.openml.org/search?type=run&id=10588022) | 2026 | 0.721683 | 0.717303 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/37/seed_2026/run_10588022.json) |
| breast-w / calibration | [decision_tree — 10592083](https://www.openml.org/search?type=run&id=10592083) | 42 | 0.964171 | 0.944567 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/15/seed_42/run_10592083.json) |
| breast-w / calibration | [decision_tree — 10592083](https://www.openml.org/search?type=run&id=10592083) | 137 | 0.952089 | 0.932756 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/15/seed_137/run_10592083.json) |
| breast-w / calibration | [decision_tree — 10592083](https://www.openml.org/search?type=run&id=10592083) | 2026 | 0.962441 | 0.930250 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/15/seed_2026/run_10592083.json) |
| phoneme / calibration | [decision_tree — 10591999](https://www.openml.org/search?type=run&id=10591999) | 42 | 0.683973 | 0.828218 | 0.828218 | [JSON](cases/1489/seed_42/run_10591999.json) |
| phoneme / calibration | [random_forest — 10593676](https://www.openml.org/search?type=run&id=10593676) | 42 | 0.683973 | 0.879555 | 0.879555 | [JSON](cases/1489/seed_42/run_10593676.json) |
| phoneme / calibration | [decision_tree — 10591999](https://www.openml.org/search?type=run&id=10591999) | 137 | 0.671258 | 0.826657 | 0.826657 | [JSON](cases/1489/seed_137/run_10591999.json) |
| phoneme / calibration | [random_forest — 10593676](https://www.openml.org/search?type=run&id=10593676) | 137 | 0.671258 | 0.873300 | 0.873300 | [JSON](cases/1489/seed_137/run_10593676.json) |
| phoneme / calibration | [decision_tree — 10591999](https://www.openml.org/search?type=run&id=10591999) | 2026 | 0.676424 | 0.817048 | 0.817048 | [JSON](cases/1489/seed_2026/run_10591999.json) |
| phoneme / calibration | [random_forest — 10593676](https://www.openml.org/search?type=run&id=10593676) | 2026 | 0.676424 | 0.866606 | 0.866606 | [JSON](cases/1489/seed_2026/run_10593676.json) |
| madelon / calibration | [decision_tree — 10592144](https://www.openml.org/search?type=run&id=10592144) | 42 | 0.539237 | 0.682070 | 0.682070 | [JSON](cases/1485/seed_42/run_10592144.json) |
| madelon / calibration | [decision_tree — 10592144](https://www.openml.org/search?type=run&id=10592144) | 137 | 0.535026 | 0.712619 | 0.712619 | [JSON](cases/1485/seed_137/run_10592144.json) |
| madelon / calibration | [decision_tree — 10592144](https://www.openml.org/search?type=run&id=10592144) | 2026 | 0.538424 | 0.690813 | 0.690813 | [JSON](cases/1485/seed_2026/run_10592144.json) |
| MagicTelescope / calibration | [decision_tree — 10592132](https://www.openml.org/search?type=run&id=10592132) | 42 | 0.756448 | 0.795991 | 0.795991 | [JSON](cases/1120/seed_42/run_10592132.json) |
| MagicTelescope / calibration | [random_forest — 10588922](https://www.openml.org/search?type=run&id=10588922) | 42 | 0.756448 | 0.858100 | 0.858100 | [JSON](cases/1120/seed_42/run_10588922.json) |
| MagicTelescope / calibration | [decision_tree — 10592132](https://www.openml.org/search?type=run&id=10592132) | 137 | 0.754426 | 0.795338 | 0.795338 | [JSON](cases/1120/seed_137/run_10592132.json) |
| MagicTelescope / calibration | [random_forest — 10588922](https://www.openml.org/search?type=run&id=10588922) | 137 | 0.754426 | 0.858943 | 0.858943 | [JSON](cases/1120/seed_137/run_10588922.json) |
| MagicTelescope / calibration | [decision_tree — 10592132](https://www.openml.org/search?type=run&id=10592132) | 2026 | 0.758141 | 0.788803 | 0.788803 | [JSON](cases/1120/seed_2026/run_10592132.json) |
| MagicTelescope / calibration | [random_forest — 10588922](https://www.openml.org/search?type=run&id=10588922) | 2026 | 0.758141 | 0.857665 | 0.857665 | [JSON](cases/1120/seed_2026/run_10588922.json) |
| mozilla4 / validation | [decision_tree — 10592128](https://www.openml.org/search?type=run&id=10592128) | 42 | 0.830985 | 0.916094 | 0.916094 | [JSON](cases/1046/seed_42/run_10592128.json) |
| mozilla4 / validation | [decision_tree — 10592128](https://www.openml.org/search?type=run&id=10592128) | 137 | 0.829370 | 0.914300 | 0.914300 | [JSON](cases/1046/seed_137/run_10592128.json) |
| mozilla4 / validation | [decision_tree — 10592128](https://www.openml.org/search?type=run&id=10592128) | 2026 | 0.833806 | 0.920278 | 0.920278 | [JSON](cases/1046/seed_2026/run_10592128.json) |
| kc2 / validation | [decision_tree — 10592131](https://www.openml.org/search?type=run&id=10592131) | 42 | 0.714330 | 0.713702 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/1063/seed_42/run_10592131.json) |
| kc2 / validation | [decision_tree — 10592131](https://www.openml.org/search?type=run&id=10592131) | 137 | 0.726458 | 0.662795 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/1063/seed_137/run_10592131.json) |
| kc2 / validation | [decision_tree — 10592131](https://www.openml.org/search?type=run&id=10592131) | 2026 | 0.709602 | 0.653650 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/1063/seed_2026/run_10592131.json) |
| qsar-biodeg / validation | [decision_tree — 10592139](https://www.openml.org/search?type=run&id=10592139) | 42 | 0.859196 | 0.786939 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/1494/seed_42/run_10592139.json) |
| qsar-biodeg / validation | [decision_tree — 10592139](https://www.openml.org/search?type=run&id=10592139) | 137 | 0.842532 | 0.787480 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/1494/seed_137/run_10592139.json) |
| qsar-biodeg / validation | [decision_tree — 10592139](https://www.openml.org/search?type=run&id=10592139) | 2026 | 0.848960 | 0.766320 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/1494/seed_2026/run_10592139.json) |
| banknote-authentication / validation | [decision_tree — 10592153](https://www.openml.org/search?type=run&id=10592153) | 42 | 0.981602 | 0.970544 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/1462/seed_42/run_10592153.json) |
| banknote-authentication / validation | [decision_tree — 10592153](https://www.openml.org/search?type=run&id=10592153) | 137 | 0.981596 | 0.968705 | Không dùng: chưa hơn LR hoặc lỗi | [JSON](cases/1462/seed_137/run_10592153.json) |
| banknote-authentication / validation | [decision_tree — 10592153](https://www.openml.org/search?type=run&id=10592153) | 2026 | 0.979775 | 0.980609 | 0.980609 | [JSON](cases/1462/seed_2026/run_10592153.json) |
| blood-transfusion-service-center / validation | [decision_tree — 10592154](https://www.openml.org/search?type=run&id=10592154) | 42 | 0.553332 | 0.604324 | 0.604324 | [JSON](cases/1464/seed_42/run_10592154.json) |
| blood-transfusion-service-center / validation | [random_forest — 10587952](https://www.openml.org/search?type=run&id=10587952) | 42 | 0.553332 | 0.596890 | 0.596890 | [JSON](cases/1464/seed_42/run_10587952.json) |
| blood-transfusion-service-center / validation | [decision_tree — 10592154](https://www.openml.org/search?type=run&id=10592154) | 137 | 0.557936 | 0.635219 | 0.635219 | [JSON](cases/1464/seed_137/run_10592154.json) |
| blood-transfusion-service-center / validation | [random_forest — 10587952](https://www.openml.org/search?type=run&id=10587952) | 137 | 0.557936 | 0.665100 | 0.665100 | [JSON](cases/1464/seed_137/run_10587952.json) |
| blood-transfusion-service-center / validation | [decision_tree — 10592154](https://www.openml.org/search?type=run&id=10592154) | 2026 | 0.525650 | 0.598433 | 0.598433 | [JSON](cases/1464/seed_2026/run_10592154.json) |
| blood-transfusion-service-center / validation | [random_forest — 10587952](https://www.openml.org/search?type=run&id=10587952) | 2026 | 0.525650 | 0.606786 | 0.606786 | [JSON](cases/1464/seed_2026/run_10587952.json) |
| APSFailure / validation | [random_forest — 10592341](https://www.openml.org/search?type=run&id=10592341) | 42 | 0.851810 | 0.891890 | 0.891890 | [JSON](cases/41138/seed_42/run_10592341.json) |
| APSFailure / validation | [random_forest — 10592341](https://www.openml.org/search?type=run&id=10592341) | 137 | 0.856837 | 0.890458 | 0.890458 | [JSON](cases/41138/seed_137/run_10592341.json) |
| APSFailure / validation | [random_forest — 10592341](https://www.openml.org/search?type=run&id=10592341) | 2026 | 0.854430 | 0.898458 | 0.898458 | [JSON](cases/41138/seed_2026/run_10592341.json) |

## Độ phủ theo bộ phân nhóm cũ (chỉ để kiểm tra)

| Vai trò | Nhóm | Số request | Dataset phân biệt |
| --- | --- | ---: | --- |
| calibration | maximize__numeric | 9 | MagicTelescope, diabetes, phoneme |
| calibration | maximize__structured | 6 | breast-w, madelon |
| calibration | outside_old_pressure_range | 9 | MagicTelescope, phoneme |
| calibration | target_modest__numeric | 0 | Chưa có |
| calibration | target_modest__structured | 0 | Chưa có |
| calibration | target_stretch__numeric | 3 | MagicTelescope |
| calibration | target_stretch__structured | 3 | madelon |
| validation | maximize__numeric | 12 | banknote-authentication, blood-transfusion-service-center, kc2, mozilla4 |
| validation | maximize__structured | 6 | APSFailure, qsar-biodeg |
| validation | outside_old_pressure_range | 3 | mozilla4 |
| validation | target_modest__numeric | 2 | banknote-authentication, blood-transfusion-service-center |
| validation | target_modest__structured | 0 | Chưa có |
| validation | target_stretch__numeric | 5 | blood-transfusion-service-center |
| validation | target_stretch__structured | 3 | APSFailure |

Số request không phải số dataset độc lập. Nhóm ngoài miền pressure cũ được giữ nguyên target và báo riêng; không giảm target để vừa nhóm. Trường hợp maximize được đánh giá bằng khoảng cách tới kết quả tốt nhất đã đo trong LR và các cấu hình tham chiếu, không gọi đó là tối ưu toàn cục.

[Nguồn, config, metadata, checksum và bằng chứng từng request](evidence.json) · [Audit](audit.json)
