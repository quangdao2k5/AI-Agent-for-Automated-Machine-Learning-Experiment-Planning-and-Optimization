# Bổ sung phản hồi cache cho cấu hình TPE trùng

Ngày 14/11/2026; chốt trước khi mở bất kỳ test nào. Thay lựa chọn primary ở amendment 01 bằng toàn bộ chín phiên `local_tpe_v3`.

Chỉ tăng số lần lấy mẫu ở bản v2 chưa đủ: KC2 seed 137 vẫn dừng ở 9 kết quả và Blood Transfusion seed 42 ở 6. Nguyên nhân là adapter báo cấu hình trùng thành trial FAIL; sampler bỏ qua các trial FAIL nên không nhận thông tin về những lần thử lại. Hành vi bỏ qua FAIL được nêu trong [tài liệu chính thức Optuna](https://optuna.readthedocs.io/en/stable/reference/samplers/generated/optuna.samplers.BaseSampler.html).

Sửa adapter: khi TPE hỏi đúng cấu hình đã đo trên cùng dataset/split/seed, trả lại chính score đã đo qua ask/tell, lưu `cached_duplicate`, ID kết quả gốc và score trong journal. Không train lại, không thêm kết quả ML mới. Sau đó lấy mẫu tiếp, tối đa 100 ask cho mỗi kết quả ML mới. Đây là lựa chọn triển khai cache của dự án; không coi số 100 là khuyến nghị của Optuna.

Giữ TPESampler, seed, startup, không gian hành động và ngân sách 24 kết quả ML. Không random fallback, không dùng test, không thêm API. Báo số cache hit riêng để không gọi cached trial là lần train mới. Cache chỉ tái sử dụng kết quả đúng cấu hình, cùng fold/seed; resume kiểm tra liên kết đó.

Tất cả chín phiên TPE chạy lại bằng cùng bản v3, không chọn giữa các bản theo điểm. Kiểm tra prefix trước lần trùng đầu tiên phải khớp bản gốc; sau lần trùng, quỹ đạo được phép khác vì đã sửa feedback. Các bản v1/v2 giữ nguyên làm lịch sử chẩn đoán, không dùng trong bảng so sánh primary.

Primary vẫn 45 phiên: 9 TPE v3 và 36 phiên gốc của bốn phương pháp khác. Chỉ refit/test sau khi search kết thúc toàn bộ; không mở test của TPE bị thay thế. Baseline được sửa sau khi thấy lỗi vận hành trên CV, nên báo rõ điều chỉnh sau khi bắt đầu benchmark; không mô tả như giao thức hoàn toàn bất biến từ đầu.
