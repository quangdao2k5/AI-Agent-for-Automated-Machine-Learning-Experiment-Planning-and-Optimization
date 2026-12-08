# 066 — Đo tác dụng của feedback với tập xác nhận riêng

**Ngày** 2026-12-03  
**Liên quan roadmap** Đánh giá chất lượng quyết định dựa trên feedback  
**Trạng thái** Hoàn tất 12 phiên. Đạt tiêu chí truy vết. Chưa đạt tiêu chí điểm test.

## Kết quả chính

Feedback đổi các cấu hình vào vòng xác nhận ở **6/6 cặp**. Với tập xác nhận riêng, điểm test trung bình là **0,811967** có feedback và **0,812437** không feedback. Có một cặp thắng, một cặp thua và bốn cặp hòa do cùng chọn một cấu hình.

| Dataset | Có feedback | Không feedback | Chênh lệch macro-F1 test |
|---|---:|---:|---:|
| Skin Segmentation | 0,991152 | 0,992563 | −0,001411 |
| Australian Credit Approval | 0,724787 | 0,724787 | 0,000000 |
| Diabetic Retinopathy Debrecen | 0,719962 | 0,719962 | 0,000000 |

## Công việc và quyết định

- Khóa ba phần theo seed. Hai khối CV sàng lọc chỉ dùng phần thứ nhất. Cấu hình vào vòng xác nhận được fit trên phần thứ nhất và đo trên phần thứ hai. Tập test thuộc phần thứ ba, chỉ mở sau khi khóa lựa chọn. Hàng có feature trùng được giữ cùng phía. Metadata định tuyến tính trên toàn bộ development.
- Hai nhánh cùng sàng lọc 24 cấu hình, cùng có 5 vị trí xác nhận và 149 lượt fit theo giao thức. LR và RF mặc định là hai cấu hình chung. Hai lựa chọn theo điểm hoặc theo thứ tự cố định và một lựa chọn từ GPT‑5 mini low chiếm ba vị trí còn lại. Cấu hình mới phải vượt cấu hình chung tốt nhất ở cả hai khối sàng lọc, đồng thời hơn ít nhất 0,002 trên xác nhận.
- Dùng tối đa 2.500 hàng lấy mẫu cố định với Skin. Australian Credit dùng sáu cột liên tục theo mô tả nguồn. Debrecen bỏ cột chứa kết quả phân loại AM/FM. Nguồn Skin và Debrecen thiếu mã người để đánh giá khả năng tổng quát sang người mới. [Skin Segmentation](https://archive.ics.uci.edu/dataset/229/skin+segmentation) · [Australian Credit Approval](https://archive.ics.uci.edu/dataset/143/statlog+australian+credit+approval) · [Debrecen](https://archive.ics.uci.edu/dataset/329/diabetic+retinopathy+debrecen+data+set)

## Đầu ra

- [Bộ chạy](../scripts/feedback_confirm_split.py), [giao thức khóa](../artifacts/feedback_confirm_split/contract.json), [khóa trước test](../artifacts/feedback_confirm_split/test_lock.json) và [kết quả từng seed](../artifacts/feedback_confirm_split/results.json).

## Kiểm tra và bằng chứng

- Skin seed 42 là ca feedback đổi quyết định và tăng test. Extra Trees mặc định đo được 0,996063 và 0,993101 ở hai khối sàng lọc, trên RF mặc định (0,992106 và 0,988221). Feedback đưa Extra Trees vào vòng xác nhận. Điểm xác nhận Extra Trees 0,994055 vượt RF 0,985286 đủ để đổi cấu hình. Test tăng từ 0,991112 lên 0,997017. [Điểm sàng lọc](../artifacts/feedback_confirm_split/screen/skin_42.json) · [Quyết định sau xác nhận](../artifacts/feedback_confirm_split/sessions/skin_42/feedback/complete.json)
- Skin seed 137 chọn SVC và Extra Trees ở hai nhánh. Hai cấu hình cùng đạt 0,997017 trên tập xác nhận. Thứ tự chọn quyết định khi bằng điểm, và SVC giảm 0,008728 trên test so với Extra Trees. [Phiên feedback](../artifacts/feedback_confirm_split/sessions/skin_137/feedback/complete.json) · [Phiên đối chứng](../artifacts/feedback_confirm_split/sessions/skin_137/blind/complete.json)
- 12/12 phản hồi qua kiểm tra schema, ID và so sánh điểm với LR. Chạy lại cùng input với điểm bị thay đổi xác nhận prompt nhánh không feedback bất biến. Chi phí theo usage và tính vào ngân sách đều **0,01599725 USD**.

## Hạn chế và việc chưa làm

Feedback có thể thay đổi hành động theo mốc, nhưng ở bốn cặp chỉ thay đổi ứng viên vào xác nhận rồi quay về cùng cấu hình cuối. Kiểm tra tự động đối chiếu trường nhận định định lượng và hành động. Lời giải thích tự do có phạm vi kiểm tra hẹp hơn.

## Bước tiếp theo

Dùng feedback ở mốc sớm hơn để chọn nhóm siêu tham số cần thử, với cùng số cấu hình ML giữa hai nhánh. Giữ việc kiểm tra các hành động từ log và khóa cấu hình trước test.
