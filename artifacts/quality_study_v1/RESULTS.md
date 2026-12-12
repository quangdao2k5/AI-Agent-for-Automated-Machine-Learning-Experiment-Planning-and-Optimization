# Kết quả kiểm chứng development — 19/11/2026

Đủ 36 phiên LLM + 27 baseline CPU. Điểm dưới đây là CV kiểm tra sau khóa cấu hình; không phải test độc lập. Giữ cả phiên dừng sớm.

| Phương pháp | Haberman | PC1 | Climate | Trung bình |
|---|---:|---:|---:|---:|
| LLM có feedback | 0.631471 | 0.684095 | 0.693477 | 0.669681 |
| LLM không feedback | 0.636315 | 0.683187 | 0.696612 | 0.672038 |
| Random Search | 0.642518 | 0.666443 | 0.701046 | 0.670002 |
| Optuna TPE | 0.646620 | 0.661457 | 0.689259 | 0.665779 |
| Theo luật | 0.638099 | 0.678700 | 0.690342 | 0.669047 |
| LR khởi tạo | 0.551841 | 0.585076 | 0.620591 | 0.585836 |

Mỗi dataset lấy trung bình ba seed; mỗi seed LLM lấy trung bình hai lần lặp. Điểm toàn bộ đặt trọng số bằng nhau cho ba dataset.

## So sánh trên chín cặp dataset/seed

Lấy trung bình hai lần lặp LLM trước khi so sánh. Thắng/hòa/thua là mô tả số cặp, không phải kiểm định ý nghĩa thống kê.

| Đối chứng | Chênh có feedback − đối chứng | Thắng | Hòa | Thua |
|---|---:|---:|---:|---:|
| LLM không feedback | -0.002357 | 3 | 2 | 4 |
| Random Search | -0.000321 | 3 | 1 | 5 |
| Optuna TPE | +0.003902 | 4 | 0 | 5 |
| Theo luật | +0.000634 | 4 | 2 | 3 |
| LR khởi tạo | +0.083845 | 9 | 0 | 0 |

Ở cấp case/lần lặp: có feedback thắng/hòa/thua không feedback **5/5/8 trên 18 cặp**. Các cặp dùng chung dataset, không độc lập.

## Từng dataset/seed

| Dataset | Seed | Feedback | Không feedback | Random | TPE | Luật | LR |
|---|---:|---:|---:|---:|---:|---:|---:|
| haberman | 42 | 0.640683 | 0.634045 | 0.654606 | 0.650885 | 0.636373 | 0.548290 |
| haberman | 137 | 0.626057 | 0.626057 | 0.626057 | 0.634541 | 0.626057 | 0.535431 |
| haberman | 2026 | 0.627672 | 0.648842 | 0.646891 | 0.654434 | 0.651866 | 0.571803 |
| pc1 | 42 | 0.654396 | 0.646588 | 0.635747 | 0.625986 | 0.646646 | 0.591422 |
| pc1 | 137 | 0.741039 | 0.741039 | 0.712592 | 0.702932 | 0.702932 | 0.596104 |
| pc1 | 2026 | 0.656849 | 0.661934 | 0.650990 | 0.655454 | 0.686520 | 0.567702 |
| climate-model-simulation-crashes | 42 | 0.649134 | 0.667036 | 0.649889 | 0.662853 | 0.633625 | 0.586107 |
| climate-model-simulation-crashes | 137 | 0.752030 | 0.737429 | 0.767877 | 0.719551 | 0.752030 | 0.691876 |
| climate-model-simulation-crashes | 2026 | 0.679268 | 0.685371 | 0.685371 | 0.685371 | 0.685371 | 0.583791 |

## Mức cải thiện trong tìm kiếm

So sánh best-CV chín fold sau tám cấu hình đầu với best-CV cuối phiên. Đây là điểm dùng để tìm kiếm, không thay cho audit chất lượng.

| Nhánh | Số phiên cải thiện thêm | Tăng best-CV trung bình |
|---|---:|---:|
| LLM có feedback | 15/18 | 0.007496 |
| LLM không feedback | 11/18 | 0.005966 |

## Đầu ra thực thi được

Tách lỗi schema/cấu hình khỏi chất lượng lời giải thích. Request lỗi hạ tầng chưa nhận phản hồi không được tính thành lỗi đề xuất của LLM.

| Nhánh | Response | Đề xuất đã chạy ML | Bị từ chối | Usage của đề xuất bị từ chối (USD) |
|---|---:|---:|---:|---:|
| LLM có feedback | 465 | 412 | 53 | 0.15716640 |
| LLM không feedback | 416 | 414 | 2 | 0.01067675 |

## Chi phí và trạng thái

- Usage phát sinh từ lúc nối tiếp sau nạp credit: **0.86168940 USD**.
- Usage toàn ma trận, gồm pilot được tận dụng: **2.22820270 USD**. Phần thực chạy thêm ngoài pilot: **1.85585725 USD**.
- Tổng tính vào ngân sách: **2.34105050 USD**, gồm 5 request cũ giữ nguyên khoản tiền vì chưa có usage. Không coi đó là chi phí đã được nhà cung cấp xác nhận.
- Chi phí tính theo usage và bảng giá đã khóa trong contract, chưa đối soát hóa đơn. Không so tốc độ CPU từ các lượt cache với lượt refit.

| Phiên | Lượt ML | Trạng thái | Usage USD | Tính vào ngân sách USD | Trần USD |
|---|---:|---|---:|---:|---:|
| [openml_43_seed_42/with_feedback/repeat_1](sessions/openml_43_seed_42/with_feedback/repeat_1/selection.json) | 24 | completed | 0.07700965 | 0.08181925 | 0.089 |
| [openml_43_seed_42/without_feedback/repeat_1](sessions/openml_43_seed_42/without_feedback/repeat_1/selection.json) | 24 | completed | 0.05043300 | 0.05043300 | 0.089 |
| [openml_43_seed_42/without_feedback/repeat_2](sessions/openml_43_seed_42/without_feedback/repeat_2/selection.json) | 24 | completed | 0.04921525 | 0.04921525 | 0.089 |
| [openml_43_seed_42/with_feedback/repeat_2](sessions/openml_43_seed_42/with_feedback/repeat_2/selection.json) | 24 | completed | 0.07268320 | 0.07660000 | 0.089 |
| [openml_43_seed_137/without_feedback/repeat_1](sessions/openml_43_seed_137/without_feedback/repeat_1/selection.json) | 24 | completed | 0.04958240 | 0.04992800 | 0.089 |
| [openml_43_seed_137/with_feedback/repeat_1](sessions/openml_43_seed_137/with_feedback/repeat_1/selection.json) | 24 | completed | 0.07423940 | 0.07861700 | 0.089 |
| [openml_43_seed_137/with_feedback/repeat_2](sessions/openml_43_seed_137/with_feedback/repeat_2/selection.json) | 22 | budget_exhausted | 0.07309070 | 0.08233550 | 0.089 |
| [openml_43_seed_137/without_feedback/repeat_2](sessions/openml_43_seed_137/without_feedback/repeat_2/selection.json) | 24 | completed | 0.04988245 | 0.05106325 | 0.089 |
| [openml_43_seed_2026/with_feedback/repeat_1](sessions/openml_43_seed_2026/with_feedback/repeat_1/selection.json) | 24 | completed | 0.07085945 | 0.07218425 | 0.089 |
| [openml_43_seed_2026/without_feedback/repeat_1](sessions/openml_43_seed_2026/without_feedback/repeat_1/selection.json) | 24 | completed | 0.05095990 | 0.05130550 | 0.089 |
| [openml_43_seed_2026/without_feedback/repeat_2](sessions/openml_43_seed_2026/without_feedback/repeat_2/selection.json) | 24 | completed | 0.04969765 | 0.05004325 | 0.089 |
| [openml_43_seed_2026/with_feedback/repeat_2](sessions/openml_43_seed_2026/with_feedback/repeat_2/selection.json) | 24 | completed | 0.07202445 | 0.07507725 | 0.089 |
| [openml_1068_seed_42/without_feedback/repeat_1](sessions/openml_1068_seed_42/without_feedback/repeat_1/selection.json) | 24 | completed | 0.05459300 | 0.05459300 | 0.104 |
| [openml_1068_seed_42/with_feedback/repeat_1](sessions/openml_1068_seed_42/with_feedback/repeat_1/selection.json) | 24 | completed | 0.07093860 | 0.07361700 | 0.104 |
| [openml_1068_seed_42/with_feedback/repeat_2](sessions/openml_1068_seed_42/with_feedback/repeat_2/selection.json) | 24 | completed | 0.06632310 | 0.06698550 | 0.104 |
| [openml_1068_seed_42/without_feedback/repeat_2](sessions/openml_1068_seed_42/without_feedback/repeat_2/selection.json) | 24 | completed | 0.04949040 | 0.04983600 | 0.104 |
| [openml_1068_seed_137/with_feedback/repeat_1](../quality_study_recovery_v1/sessions/openml_1068_seed_137/with_feedback/repeat_1/selection.json) | 24 | completed | 0.07624940 | 0.08862250 | 0.104 |
| [openml_1068_seed_137/without_feedback/repeat_1](sessions/openml_1068_seed_137/without_feedback/repeat_1/selection.json) | 24 | completed | 0.05205115 | 0.05282875 | 0.104 |
| [openml_1068_seed_137/without_feedback/repeat_2](sessions/openml_1068_seed_137/without_feedback/repeat_2/selection.json) | 24 | completed | 0.05162035 | 0.05329075 | 0.104 |
| [openml_1068_seed_137/with_feedback/repeat_2](sessions/openml_1068_seed_137/with_feedback/repeat_2/selection.json) | 24 | completed | 0.07099490 | 0.07335650 | 0.104 |
| [openml_1068_seed_2026/without_feedback/repeat_1](../quality_study_recovery_v1/sessions/openml_1068_seed_2026/without_feedback/repeat_1/selection.json) | 24 | completed | 0.05724165 | 0.06612100 | 0.104 |
| [openml_1068_seed_2026/with_feedback/repeat_1](../quality_study_recovery_v1/sessions/openml_1068_seed_2026/with_feedback/repeat_1/selection.json) | 24 | completed | 0.07374375 | 0.08626425 | 0.104 |
| [openml_1068_seed_2026/with_feedback/repeat_2](../quality_study_recovery_v1/sessions/openml_1068_seed_2026/with_feedback/repeat_2/selection.json) | 24 | completed | 0.07538815 | 0.09138300 | 0.104 |
| [openml_1068_seed_2026/without_feedback/repeat_2](../quality_study_recovery_v1/sessions/openml_1068_seed_2026/without_feedback/repeat_2/selection.json) | 24 | completed | 0.05196550 | 0.06046950 | 0.104 |
| [openml_1467_seed_42/with_feedback/repeat_1](sessions/openml_1467_seed_42/with_feedback/repeat_1/selection.json) | 24 | completed | 0.06808540 | 0.06943900 | 0.104 |
| [openml_1467_seed_42/without_feedback/repeat_1](sessions/openml_1467_seed_42/without_feedback/repeat_1/selection.json) | 24 | completed | 0.05128580 | 0.05154500 | 0.104 |
| [openml_1467_seed_42/without_feedback/repeat_2](sessions/openml_1467_seed_42/without_feedback/repeat_2/selection.json) | 24 | completed | 0.05078250 | 0.05078250 | 0.104 |
| [openml_1467_seed_42/with_feedback/repeat_2](sessions/openml_1467_seed_42/with_feedback/repeat_2/selection.json) | 24 | completed | 0.06549835 | 0.06731275 | 0.104 |
| [openml_1467_seed_137/without_feedback/repeat_1](sessions/openml_1467_seed_137/without_feedback/repeat_1/selection.json) | 24 | completed | 0.05001450 | 0.05001450 | 0.104 |
| [openml_1467_seed_137/with_feedback/repeat_1](sessions/openml_1467_seed_137/with_feedback/repeat_1/selection.json) | 24 | completed | 0.07782890 | 0.08019050 | 0.104 |
| [openml_1467_seed_137/with_feedback/repeat_2](sessions/openml_1467_seed_137/with_feedback/repeat_2/selection.json) | 24 | completed | 0.07400990 | 0.07910750 | 0.104 |
| [openml_1467_seed_137/without_feedback/repeat_2](sessions/openml_1467_seed_137/without_feedback/repeat_2/selection.json) | 24 | completed | 0.05036715 | 0.05071275 | 0.104 |
| [openml_1467_seed_2026/with_feedback/repeat_1](sessions/openml_1467_seed_2026/with_feedback/repeat_1/selection.json) | 24 | completed | 0.08101040 | 0.08495600 | 0.104 |
| [openml_1467_seed_2026/without_feedback/repeat_1](sessions/openml_1467_seed_2026/without_feedback/repeat_1/selection.json) | 24 | completed | 0.05055415 | 0.05089975 | 0.104 |
| [openml_1467_seed_2026/without_feedback/repeat_2](sessions/openml_1467_seed_2026/without_feedback/repeat_2/selection.json) | 24 | completed | 0.05151665 | 0.05186225 | 0.104 |
| [openml_1467_seed_2026/with_feedback/repeat_2](sessions/openml_1467_seed_2026/with_feedback/repeat_2/selection.json) | 24 | completed | 0.06697155 | 0.06823875 | 0.104 |

## Bằng chứng

- [Kết quả và kiểm tra](comparison.json), [phân tích từng case](analysis.json), [khóa cấu hình trước audit](audit_selection_lock.json).
- [Sáu ví dụ quyết định cố định](fixed_decision_examples.json): minh họa lý do/hành động và lỗi diễn giải; không phải điểm rubric đại diện toàn bộ ma trận.
- [Protocol](../../docs/QUALITY_REPLICATION_STUDY.md).
