# Kiểm tra target ghép cặp trên log có sẵn

Hai target cùng dataset/seed/folds, lấy từ cấu hình tham chiếu công khai đã đo lại. Chi phí bên dưới là mức cần để guard cho chạy tới mốc trên cùng quỹ đạo Maximize; không phải phiên biết target từ đầu.

| Dataset | Seed | Target thấp / cao | USD tới thấp / cao | Khác nhóm cũ? | Quỹ đạo |
| --- | ---: | --- | --- | --- | --- |
| openml_1120 | 42 | 0.795991 / 0.858100 | 0.00934550 / 0.00934550 | True | completed |
| openml_1120 | 137 | 0.795338 / 0.858943 | chưa quan sát đạt / chưa quan sát đạt | True | not_available |
| openml_1120 | 2026 | 0.788803 / 0.857665 | chưa quan sát đạt / chưa quan sát đạt | True | not_available |
| openml_1464 | 42 | 0.596890 / 0.604324 | 0.00933200 / 0.00933200 | False | completed |
| openml_1464 | 137 | 0.635219 / 0.665100 | chưa quan sát đạt / chưa quan sát đạt | False | not_available |
| openml_1464 | 2026 | 0.598433 / 0.606786 | chưa quan sát đạt / chưa quan sát đạt | False | not_available |
| openml_1489 | 42 | 0.828218 / 0.879555 | chưa quan sát đạt / chưa quan sát đạt | False | not_available |
| openml_1489 | 137 | 0.826657 / 0.873300 | 0.01998900 / chưa quan sát đạt | False | completed |
| openml_1489 | 2026 | 0.817048 / 0.866606 | chưa quan sát đạt / chưa quan sát đạt | False | not_available |
| openml_15 | 42 | 0.970163 / 0.972395 | 0.01254750 / 0.04039350 | False | completed |

Chưa quan sát đạt có thể do không có quỹ đạo, phiên chưa hoàn tất hoặc agent chưa chạm target; phân biệt bằng `trajectory_status` trong audit. Không thay bằng chi phí 0, không loại khỏi mẫu để tính tỷ lệ đẹp hơn.

Các dữ liệu cũ đã dùng phát triển, không đổi tên thành tập xác nhận mới. Chưa tạo trần v3.

[Bằng chứng và hash nguồn](audit.json)
