# 070 — Đối chứng đầu cuối Agent có feedback qua 24 lượt ML

**Ngày** 2026-12-04  
**Liên quan roadmap** Xác nhận lợi ích của feedback qua một phiên tối ưu hoàn chỉnh  
**Trạng thái** Hoàn tất 18 phiên. Đạt tiêu chí điểm test và truy vết đã khóa.

## Kết quả chính

**Agent có feedback đạt 0,834095 macro-F1 test, so với 0,755722 của Agent ẩn feedback.** Mức tăng là **0,078373**, với **8 cặp thắng, 1 cặp thua**. Cả ba bộ dữ liệu đều tăng trung bình qua ba seed. Hai nhánh đã thực hiện đủ **24 cấu hình ML mỗi phiên**, tính cả Logistic Regression khởi tạo, rồi mới khóa cấu hình và ngưỡng để chấm test.

| Bộ dữ liệu | Không feedback | Có feedback | Chênh lệch |
|---|---:|---:|---:|
| Polish Companies Bankruptcy | 0,732936 | 0,827903 | +0,094967 |
| AI4I Predictive Maintenance | 0,666517 | 0,780879 | +0,114363 |
| Maternal Health Risk | 0,867715 | 0,893504 | +0,025789 |
| Trung bình | 0,755722 | **0,834095** | **+0,078373** |

Chênh lệch lớn chủ yếu đến từ **chọn ngưỡng theo số đo**. Hai nhánh chọn cùng cấu hình ML ở **8/9 cặp**. Hai phép so sánh bổ sung cho biết mức lợi khi dùng mốc đối chứng mạnh hơn.

| Phép so sánh trên cùng các cấu hình đã khóa | Điểm nhánh đối chứng | Điểm nhánh feedback | Chênh lệch |
|---|---:|---:|---:|
| Đối chứng dùng ngưỡng 0,50, feedback giữ ngưỡng đã chọn | 0,829011 | 0,834095 | +0,005084 |
| Cả hai dùng ngưỡng 0,50 | 0,829011 | 0,832414 | +0,003402 |
| Cả hai chọn ngưỡng theo cùng quy tắc CV của Python | 0,826717 | 0,829305 | +0,002588 |

Hai hàng cuối đo phần chênh do **cấu hình ML đã được chọn** khi áp cùng cách chọn ngưỡng. Chênh lệch ở cả hai hàng đến từ Polish seed 2026. Lợi ích của feedback trong tìm cấu hình riêng vẫn cần kiểm chứng thêm trên nhiều bộ.

## Công việc và quyết định

1. **Chuẩn bị tập test mới.** Khóa ba nguồn UCI và ba seed 42, 137, 2026 trước khi chạy. Lấy mẫu cố định 3.000 hàng cho mỗi bộ Polish và AI4I để giới hạn khối lượng fit CV của 432 lượt, dùng đủ 1.013 hàng Maternal. Polish dùng phân tập 1year với 64 cột tài chính. AI4I là dữ liệu bảo trì mô phỏng, bỏ ID và các cột ghi loại sự cố vì chúng xác định nhãn. Giữ các khối liên tiếp theo thứ tự nguồn trong cùng một phần chia ở AI4I. Maternal dùng sáu đặc trưng số và gộp nhãn thành rủi ro cao hoặc còn lại. Polish và Maternal giữ hàng có feature giống hệt nhau cùng phía. [Polish Companies Bankruptcy](https://archive.ics.uci.edu/dataset/365/polish+companies+bankruptcy+data) · [AI4I](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset) · [Maternal Health Risk](https://archive.ics.uci.edu/dataset/863/maternal+health+risk)
2. **Chạy cùng quy mô.** Mỗi nhánh có catalogue 40 cấu hình thuộc tám họ model. Cùng tám cấu hình đầu và cùng số lượt ở từng mốc 8, 16, 24. GPT‑5 mini low đề xuất hướng thử ở mốc 8 và 16. Nhánh feedback nhận điểm macro-F1 CV và bộ điều phối dùng điểm để ưu tiên biến thể. Nhánh đối chứng nhận metadata và danh sách cấu hình nhưng bị ẩn điểm. Cuối phần tìm kiếm, cả hai chọn cấu hình từ các ứng viên đã đo trên development.
3. **Chọn ngưỡng và khóa trước test.** Với cấu hình đã chọn, lấy dự đoán ngoài fold trên hai lần CV. Dùng cùng danh sách 18 ngưỡng. Nhánh feedback nhận macro-F1 và ma trận nhầm lẫn, Python giới hạn các ngưỡng theo tính ổn định điểm CV và GPT chọn từ danh sách đó. Nhánh đối chứng chọn ngưỡng theo metadata. Các ngưỡng được chấm trên đầu ra mô hình đã refit sau khi khóa lựa chọn của toàn bộ 18 phiên.

## Ca minh chứng để mở khi báo cáo

**Maternal Health Risk, seed 42.** Hai nhánh tự chọn cùng Random Forest sau 24 cấu hình. Ở ngưỡng mặc định 0,50, hai lần CV đạt **0,844476** và **0,853570**. Tăng ngưỡng lên **0,55** giảm số dương tính giả từ **57 xuống 49** và từ **58 xuống 56**, đưa điểm lên **0,849870** và **0,856236**. GPT có feedback trích đúng số đo và chọn 0,55. GPT chỉ biết tỷ lệ lớp chọn 0,20 để ưu tiên recall.

Trên cùng **203** dự đoán test, ngưỡng 0,55 đạt **0,899812**, ngưỡng 0,20 đạt **0,846212**, và ngưỡng 0,50 đạt **0,895253**. Vì cấu hình và dự đoán được dùng chung, chênh lệch trong cặp này xuất phát từ quyết định ngưỡng. [24 cấu hình và quá trình chọn RF](../artifacts/feedback_full_session/sessions/maternal_42/feedback/search_lock.json) · [Feedback và phản hồi GPT](../artifacts/feedback_full_session/sessions/maternal_42/feedback/threshold.json) · [Quyết định đối chứng](../artifacts/feedback_full_session/sessions/maternal_42/blind/threshold.json) · [Dự đoán test dùng chung](../artifacts/feedback_full_session/test/maternal_42/feedback.json)

## Kiểm tra và bằng chứng

| Dataset và seed | Không feedback | Có feedback | Chênh lệch |
|---|---:|---:|---:|
| Polish 42 | 0,702115 | 0,846622 | +0,144507 |
| Polish 137 | 0,718750 | 0,835855 | +0,117105 |
| Polish 2026 | 0,777942 | 0,801232 | +0,023290 |
| AI4I 42 | 0,746803 | 0,735394 | −0,011409 |
| AI4I 137 | 0,580324 | 0,810602 | +0,230278 |
| AI4I 2026 | 0,672423 | 0,796642 | +0,124219 |
| Maternal 42 | 0,846212 | 0,899812 | +0,053600 |
| Maternal 137 | 0,878898 | 0,879547 | +0,000649 |
| Maternal 2026 | 0,878034 | 0,901152 | +0,023118 |

- **Tiêu chí khóa trước.** Tăng trung bình ít nhất 0,002, dương trên ít nhất hai bộ, 18/18 quyết định ngưỡng hợp lệ và ít nhất sáu cặp khác quyết định cuối. Thực đo +0,078373, ba bộ tăng, 18/18 quyết định ngưỡng hợp lệ và chín cặp khác quyết định cuối. Bộ điều phối thay đổi tập cấu hình sẽ thử ở 9/9 phiên feedback khi phát lại cùng gợi ý LLM và ẩn điểm.
- **Kiểm tra tái lập.** Phát lại 18 lịch sử, đối chiếu 432 lượt cấu hình và tính lại macro-F1 từ từng tệp dự đoán bị khóa. 12 kiểm thử feedback hiện có đạt. Kiểm tra trên chín cặp xác nhận việc thay đổi điểm CV không làm thay đổi đầu vào của nhánh không feedback.
- **Chi phí và lỗi.** 54 request, 53 có usage đã biết. 35/36 đề xuất tìm kiếm hợp lệ. Request lỗi máy chủ ở mốc 8 của Maternal seed 137 được giữ lại 0,003114 USD. Phiên tiếp tục theo quy tắc đã khóa và đủ 24 cấu hình. Chi phí theo usage **0,06351550 USD**, tính vào ngân sách **0,06662950 USD**. Mỗi phiên trong trần 0,036 hoặc 0,066 USD. [Lỗi API](../artifacts/feedback_full_session/sessions/maternal_137/feedback/last_api_error.json) · [Ledger của request](../artifacts/feedback_full_session/sessions/maternal_137/feedback/search_after_8.jsonl)

## Đầu ra

- [Mã chạy và chấm](../scripts/feedback_full_session.py) · [Giao thức và trần từng case](../artifacts/feedback_full_session/contract.json) · [Khóa cấu hình và ngưỡng trước test](../artifacts/feedback_full_session/test_lock.json) · [Kết quả từng cặp](../artifacts/feedback_full_session/results.json).

## Hạn chế và việc chưa làm

- Tập mới gồm ba bộ, trong đó AI4I là mô phỏng. Các seed cùng bộ có thể dùng dữ liệu chồng lấp. Kết quả là đối chứng của hai nhánh trong giao thức đã khóa. Kiểm chứng năm phương pháp đồng thời cần áp cùng quy tắc chọn ngưỡng.
- **Có một ca thua.** Ở AI4I seed 42, ngưỡng 0,55 có CV tốt hơn 0,10 nhưng test giảm 0,011409. Lời giải thích của GPT nói số dương tính thật tăng so với 0,50, trong khi giảm từ 37 xuống 36 ở cả hai khối. Trường so sánh macro-F1 vẫn đúng. Bộ kiểm tra đối chiếu quyết định và claim có cấu trúc, phần văn bản tự do cần đọc cùng số đo. [Feedback của ca AI4I 42](../artifacts/feedback_full_session/sessions/ai4i_42/feedback/threshold.json)

## Bước tiếp theo

Khi cập nhật benchmark năm phương pháp, dùng cùng giao thức ngưỡng và giữ mục đối chiếu cấu hình riêng. Trình bày đồng thời bảng test, bảng so sánh khi chuẩn hóa cách chọn ngưỡng và ca truy vết từ điểm CV đến quyết định.
