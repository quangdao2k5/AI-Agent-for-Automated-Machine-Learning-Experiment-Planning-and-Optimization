# 068 — Kiểm chứng tìm kiếm theo feedback trên dữ liệu khách hàng mới

**Ngày** 2026-12-03  
**Liên quan roadmap** Xác nhận lại kết quả Bank Marketing trên dữ liệu mới  
**Trạng thái** Hoàn tất 12 phiên. Đạt tiêu chí truy vết. Chưa đạt tiêu chí điểm test.

## Kết quả chính

Hai nhánh chọn **cùng cấu hình cuối ở cả 6/6 cặp**. Macro-F1 test trung bình của mỗi nhánh là **0,767526**. Feedback thay đổi cấu hình được đưa vào tìm kiếm ở sáu phiên, nhưng mức tăng quan sát ở Bank Marketing chưa lặp lại.

| Dataset | Có feedback | Không feedback |
|---|---:|---:|
| Iranian Churn | 0,903085 | 0,903085 |
| Online Shoppers | 0,631966 | 0,631966 |

## Công việc và quyết định

- Dùng cùng lịch 8 + 8 + 8 cấu hình và hai mốc GPT‑5 mini low trên mỗi nhánh. Khóa ba seed 42, 137, 2026 cho mỗi bộ. Đổi giới hạn output từ 750 lên 1.400 token sau lần bị cắt ở đợt trước và rút gọn yêu cầu giải thích. Trần API từng phiên là 0,066 USD.
- Iranian Churn bỏ trạng thái tài khoản và cột giá trị khách hàng. Online Shoppers dùng chín cột hoạt động dạng số, bỏ PageValues vì biến này liên quan đến giao dịch. [Iranian Churn](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset) · [Online Shoppers](https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset)

## Đầu ra

- [Bộ chạy](../scripts/feedback_adaptive_confirmation.py), [giao thức khóa](../artifacts/feedback_adaptive_confirmation/contract.json), [khóa trước test](../artifacts/feedback_adaptive_confirmation/test_lock.json), [kết quả](../artifacts/feedback_adaptive_confirmation/results.json).

## Kiểm tra và bằng chứng

- 24/24 đề xuất hợp lệ, sáu phiên feedback có ít nhất một thay đổi khi phát lại với điểm bị ẩn và giữ nguyên gợi ý họ model. Toàn bộ sáu cặp khóa cùng lựa chọn cuối trước khi đo test.
- Chi phí theo usage và tính vào ngân sách đều **0,02669825 USD**. Không có request chưa rõ usage.

## Hạn chế và việc chưa làm

Feedback có tác động lên việc dùng lượt thử. Với không gian cấu hình hiện tại, thay đổi lịch tìm kiếm chưa đủ để thay đổi cấu hình thắng ở nhóm này. Kết quả điểm test chưa xác nhận lợi ích đầu cuối của cách phân bổ lượt.

## Bước tiếp theo

Kiểm tra một quyết định tối ưu khác có liên hệ trực tiếp với điểm đầu ra. Cùng mô hình đã huấn luyện, dùng feedback về lỗi dự đoán và macro-F1 để chọn ngưỡng phân loại từ danh sách giới hạn.
