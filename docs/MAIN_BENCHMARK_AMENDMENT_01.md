# Sửa tích hợp baseline TPE trước khi mở test

Ngày 14/11/2026. Áp dụng cho cả chín phiên Optuna TPE, không chọn phiên theo điểm số.

Kiểm tra log đang chạy phát hiện TPE bị dừng sau hai đề xuất trùng liên tiếp: KC2 seed 137 dừng ở 9 kết quả, seed 2026 ở 11, Blood Transfusion seed 42 ở 6. Hai lần thử là giới hạn hợp lý cho sửa output LLM có phí, nhưng không phải ngân sách tìm kiếm của bộ lấy mẫu local. Đây là lỗi tích hợp runner, không chứng minh TPE kém hơn Agent.

Sửa duy nhất: TPE được lấy mẫu lại tối đa 100 lần cho mỗi lượt ML để bỏ cấu hình trùng/không hợp lệ. Vẫn dùng đúng TPESampler, seed, startup, ask/tell, cách reject, registry và tối đa 24 kết quả ML kể cả LR khởi tạo. Không bổ sung fallback random, không dùng test, không đổi prompt hoặc LLM. Mức 100 là chốt bảo vệ vòng lặp local, không phải trần tiền hay tham số được chọn từ điểm test.

Chạy lại toàn bộ chín TPE dưới `artifacts/main_benchmark_v1/local_tpe_v2/`, lưu nguồn/contract riêng. Kết quả primary lấy chín TPE mới và 36 phiên còn lại của v1. Kết quả TPE cũ giữ nguyên để truy vết, không trộn phiên cũ/mới theo điểm cao hơn. Kiểm tra prefix của từng phiên mới khớp cấu hình và CV của phiên cũ trước điểm dừng.

Chỉ mở test sau khi cả ma trận search gốc và chín TPE sửa đã kết thúc. Refit/test một cấu hình được chọn bằng CV cho từng phiên trong ma trận primary 45 phiên; không cần mở test của TPE bị thay thế. Sửa này chỉ dùng CPU, không gọi thêm API. Thời gian thực thi bị ảnh hưởng bởi chạy local song song; không dùng thời gian wall clock để khẳng định phương pháp nhanh hơn.

Các phiên gián đoạn mạng vẫn được giữ trong primary với incumbent đã có; bảng độ nhạy bỏ cặp gián đoạn được báo riêng. Không sửa hoặc gửi lại request API chưa rõ usage.
