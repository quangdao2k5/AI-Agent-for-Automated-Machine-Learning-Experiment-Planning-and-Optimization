# Phân nhóm yêu cầu đã khóa

Chưa gán trần USD. Mỗi target có witness; các seed không là dataset độc lập.

| Vai trò | Nhóm | Request | Dataset |
| --- | --- | ---: | --- |
| calibration | target_lower_gap__numeric | 3 | openml_1120 |
| calibration | target_lower_gap__structured | 3 | openml_15 |
| calibration | target_higher_gap__numeric | 9 | openml_1120, openml_1489 |
| calibration | target_higher_gap__structured | 3 | openml_1485 |
| calibration | maximize__numeric | 9 | openml_1120, openml_1489, openml_37 |
| calibration | maximize__structured | 6 | openml_1485, openml_15 |
| validation | target_lower_gap__numeric | 7 | openml_1462, openml_1464 |
| validation | target_lower_gap__structured | 1 | openml_41138 |
| validation | target_higher_gap__numeric | 3 | openml_1046 |
| validation | target_higher_gap__structured | 2 | openml_41138 |
| validation | maximize__numeric | 12 | openml_1046, openml_1063, openml_1462, openml_1464 |
| validation | maximize__structured | 6 | openml_1494, openml_41138 |

## Các ngưỡng đạt được

| Case | Nhóm | LR | Target | Nguồn | Kết quả |
| --- | --- | ---: | ---: | --- | --- |
| case_15_42_target_1 | target_lower_gap__structured | 0.964171 | 0.972395 | [OpenML](https://www.openml.org/search?type=run&id=10592483) | [JSON](../grounded_extension_v1/cases/15/seed_42/run_10592483.json) |
| case_15_42_target_2 | target_lower_gap__structured | 0.964171 | 0.970163 | [OpenML](https://www.openml.org/search?type=run&id=10592523) | [JSON](../grounded_extension_v1/cases/15/seed_42/run_10592523.json) |
| case_15_137_target_1 | target_lower_gap__structured | 0.952089 | 0.952367 | [OpenML](https://www.openml.org/search?type=run&id=10592523) | [JSON](../grounded_extension_v1/cases/15/seed_137/run_10592523.json) |
| case_1046_42_target_1 | target_higher_gap__numeric | 0.830985 | 0.916094 | [OpenML](https://www.openml.org/search?type=run&id=10592128) | [JSON](../grounded_suite_v1/cases/1046/seed_42/run_10592128.json) |
| case_1046_137_target_1 | target_higher_gap__numeric | 0.829370 | 0.914300 | [OpenML](https://www.openml.org/search?type=run&id=10592128) | [JSON](../grounded_suite_v1/cases/1046/seed_137/run_10592128.json) |
| case_1046_2026_target_1 | target_higher_gap__numeric | 0.833806 | 0.920278 | [OpenML](https://www.openml.org/search?type=run&id=10592128) | [JSON](../grounded_suite_v1/cases/1046/seed_2026/run_10592128.json) |
| case_1120_42_target_1 | target_higher_gap__numeric | 0.756448 | 0.858100 | [OpenML](https://www.openml.org/search?type=run&id=10588922) | [JSON](../grounded_suite_v1/cases/1120/seed_42/run_10588922.json) |
| case_1120_42_target_2 | target_lower_gap__numeric | 0.756448 | 0.795991 | [OpenML](https://www.openml.org/search?type=run&id=10592132) | [JSON](../grounded_suite_v1/cases/1120/seed_42/run_10592132.json) |
| case_1120_137_target_1 | target_higher_gap__numeric | 0.754426 | 0.858943 | [OpenML](https://www.openml.org/search?type=run&id=10588922) | [JSON](../grounded_suite_v1/cases/1120/seed_137/run_10588922.json) |
| case_1120_137_target_2 | target_lower_gap__numeric | 0.754426 | 0.795338 | [OpenML](https://www.openml.org/search?type=run&id=10592132) | [JSON](../grounded_suite_v1/cases/1120/seed_137/run_10592132.json) |
| case_1120_2026_target_1 | target_higher_gap__numeric | 0.758141 | 0.857665 | [OpenML](https://www.openml.org/search?type=run&id=10588922) | [JSON](../grounded_suite_v1/cases/1120/seed_2026/run_10588922.json) |
| case_1120_2026_target_2 | target_lower_gap__numeric | 0.758141 | 0.788803 | [OpenML](https://www.openml.org/search?type=run&id=10592132) | [JSON](../grounded_suite_v1/cases/1120/seed_2026/run_10592132.json) |
| case_1462_2026_target_1 | target_lower_gap__numeric | 0.979775 | 0.980609 | [OpenML](https://www.openml.org/search?type=run&id=10592153) | [JSON](../grounded_suite_v1/cases/1462/seed_2026/run_10592153.json) |
| case_1464_42_target_1 | target_lower_gap__numeric | 0.553332 | 0.596890 | [OpenML](https://www.openml.org/search?type=run&id=10587952) | [JSON](../grounded_suite_v1/cases/1464/seed_42/run_10587952.json) |
| case_1464_42_target_2 | target_lower_gap__numeric | 0.553332 | 0.604324 | [OpenML](https://www.openml.org/search?type=run&id=10592154) | [JSON](../grounded_suite_v1/cases/1464/seed_42/run_10592154.json) |
| case_1464_137_target_1 | target_lower_gap__numeric | 0.557936 | 0.665100 | [OpenML](https://www.openml.org/search?type=run&id=10587952) | [JSON](../grounded_suite_v1/cases/1464/seed_137/run_10587952.json) |
| case_1464_137_target_2 | target_lower_gap__numeric | 0.557936 | 0.635219 | [OpenML](https://www.openml.org/search?type=run&id=10592154) | [JSON](../grounded_suite_v1/cases/1464/seed_137/run_10592154.json) |
| case_1464_2026_target_1 | target_lower_gap__numeric | 0.525650 | 0.606786 | [OpenML](https://www.openml.org/search?type=run&id=10587952) | [JSON](../grounded_suite_v1/cases/1464/seed_2026/run_10587952.json) |
| case_1464_2026_target_2 | target_lower_gap__numeric | 0.525650 | 0.598433 | [OpenML](https://www.openml.org/search?type=run&id=10592154) | [JSON](../grounded_suite_v1/cases/1464/seed_2026/run_10592154.json) |
| case_1485_42_target_1 | target_higher_gap__structured | 0.539237 | 0.682070 | [OpenML](https://www.openml.org/search?type=run&id=10592144) | [JSON](../grounded_suite_v1/cases/1485/seed_42/run_10592144.json) |
| case_1485_137_target_1 | target_higher_gap__structured | 0.535026 | 0.712619 | [OpenML](https://www.openml.org/search?type=run&id=10592144) | [JSON](../grounded_suite_v1/cases/1485/seed_137/run_10592144.json) |
| case_1485_2026_target_1 | target_higher_gap__structured | 0.538424 | 0.690813 | [OpenML](https://www.openml.org/search?type=run&id=10592144) | [JSON](../grounded_suite_v1/cases/1485/seed_2026/run_10592144.json) |
| case_1489_42_target_1 | target_higher_gap__numeric | 0.683973 | 0.828218 | [OpenML](https://www.openml.org/search?type=run&id=10591999) | [JSON](../grounded_suite_v1/cases/1489/seed_42/run_10591999.json) |
| case_1489_42_target_2 | target_higher_gap__numeric | 0.683973 | 0.879555 | [OpenML](https://www.openml.org/search?type=run&id=10593676) | [JSON](../grounded_suite_v1/cases/1489/seed_42/run_10593676.json) |
| case_1489_137_target_1 | target_higher_gap__numeric | 0.671258 | 0.826657 | [OpenML](https://www.openml.org/search?type=run&id=10591999) | [JSON](../grounded_suite_v1/cases/1489/seed_137/run_10591999.json) |
| case_1489_137_target_2 | target_higher_gap__numeric | 0.671258 | 0.873300 | [OpenML](https://www.openml.org/search?type=run&id=10593676) | [JSON](../grounded_suite_v1/cases/1489/seed_137/run_10593676.json) |
| case_1489_2026_target_1 | target_higher_gap__numeric | 0.676424 | 0.817048 | [OpenML](https://www.openml.org/search?type=run&id=10591999) | [JSON](../grounded_suite_v1/cases/1489/seed_2026/run_10591999.json) |
| case_1489_2026_target_2 | target_higher_gap__numeric | 0.676424 | 0.866606 | [OpenML](https://www.openml.org/search?type=run&id=10593676) | [JSON](../grounded_suite_v1/cases/1489/seed_2026/run_10593676.json) |
| case_41138_42_target_1 | target_higher_gap__structured | 0.851810 | 0.891890 | [OpenML](https://www.openml.org/search?type=run&id=10592341) | [JSON](../grounded_suite_v1/cases/41138/seed_42/run_10592341.json) |
| case_41138_137_target_1 | target_lower_gap__structured | 0.856837 | 0.890458 | [OpenML](https://www.openml.org/search?type=run&id=10592341) | [JSON](../grounded_suite_v1/cases/41138/seed_137/run_10592341.json) |
| case_41138_2026_target_1 | target_higher_gap__structured | 0.854430 | 0.898458 | [OpenML](https://www.openml.org/search?type=run&id=10592341) | [JSON](../grounded_suite_v1/cases/41138/seed_2026/run_10592341.json) |
