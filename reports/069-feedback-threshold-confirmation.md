# 069 — Xác nhận feedback cải thiện lựa chọn ngưỡng phân loại

**Ngày** 2026-12-03  
**Liên quan roadmap** Kiểm chứng tác dụng của feedback với điểm test và truy vết quyết định  
**Trạng thái** Đạt hai tiêu chí đăng ký trước ở bước chọn ngưỡng. Chạy độc lập với benchmark năm phương pháp.

## Kết quả chính

Trên ba bộ dữ liệu mới, nhánh chọn ngưỡng có feedback đạt **0,634728 macro-F1 test**, hơn nhánh không feedback **0,009795**. Có **5 cặp thắng, 1 hòa, 0 thua**. Trung bình cả ba bộ đều tăng. Mỗi cặp dùng chung mô hình ML đã fit, dữ liệu và xác suất dự đoán trên test.

| Dataset | Mặc định 0,50 | Không feedback | Có feedback | Chênh so với không feedback |
|---|---:|---:|---:|---:|
| Taiwanese Bankruptcy | 0,642221 | 0,736393 | 0,744702 | +0,008309 |
| Student Dropout | 0,605471 | 0,613471 | 0,625696 | +0,012225 |
| Online News Popularity | 0,504154 | 0,524932 | 0,533785 | +0,008852 |
| Trung bình | 0,583948 | 0,624932 | **0,634728** | **+0,009795** |

Mỗi hàng là trung bình seed 42 và 137. Mặc định 0,50 là mốc tham chiếu của cùng mô hình. Đối chứng chính là GPT‑5 mini low được chọn ngưỡng với metadata và danh sách ngưỡng, ẩn điểm và ma trận nhầm lẫn.

## Công việc và quyết định

1. **Mở thêm một hành động có quy tắc kiểm tra.** Dùng HistGradientBoosting mặc định trong registry cho cả hai nhánh. Phân loại dương nếu xác suất đạt ngưỡng. Khóa 18 ngưỡng hợp lệ từ 0,03 tới 0,70. Hành động ở đây là chọn ngưỡng sau huấn luyện.
2. **Biến kết quả đo thành bước kế tiếp.** Dùng hai lần CV 3 fold trên development. Từ dự đoán ngoài fold, tính macro-F1 và ma trận nhầm lẫn ở các ngưỡng. Python giới hạn nhánh feedback vào các ngưỡng cách điểm tốt nhất tối đa 0,002, theo điểm thấp hơn giữa hai lần CV. GPT chọn một ngưỡng và giải thích. Validator kiểm tra ID ngưỡng và nhận định cao hơn, thấp hơn hoặc bằng ngưỡng mặc định. Nhánh không feedback giữ danh sách 18 ngưỡng để lựa chọn và không nhận số đo.
3. **Khóa quyết định trước test.** Khóa nguồn, mẫu 4.000 dòng, seed, tỷ lệ chia, model và các ngưỡng. Nhóm hàng có feature giống hệt nằm cùng một phía của mỗi phép chia. Student Dropout dùng sáu đặc trưng có trước kỳ học và gộp nhãn thành bỏ học hoặc còn lại. Online News dự đoán bài đạt ít nhất 10.000 lượt chia sẻ, bỏ URL và tuổi bài tại thời điểm thu thập. [Taiwanese Bankruptcy](https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction) · [Student Dropout](https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success) · [Online News Popularity](https://archive.ics.uci.edu/dataset/332/online+news+popularity)

## Đầu ra

- [Bộ chạy và evaluator](../scripts/feedback_threshold.py), [giao thức khóa trước thực nghiệm](../artifacts/feedback_threshold/contract.json), [quyết định khóa trước test](../artifacts/feedback_threshold/test_lock.json), [kết quả từng cặp](../artifacts/feedback_threshold/results.json).
- [Điểm CV và ma trận lỗi Student Dropout seed 137](../artifacts/feedback_threshold/cv/dropout_137.json), [quyết định có feedback](../artifacts/feedback_threshold/sessions/dropout_137/feedback/decision.json), [quyết định đối chứng](../artifacts/feedback_threshold/sessions/dropout_137/blind/decision.json), [dự đoán test chung](../artifacts/feedback_threshold/test/dropout_137.json).

## Kiểm tra và bằng chứng

**Ví dụ Student Dropout, seed 137.** Ngưỡng mặc định 0,50 bỏ sót 685 và 687 ca bỏ học ở hai lần CV. Tại ngưỡng 0,40, số bỏ sót giảm còn 582 và 576. Số dương tính giả tăng, nhưng macro-F1 tăng từ 0,595094 và 0,584856 lên 0,595762 và 0,598623. GPT đọc được hai kết quả này, chọn 0,40 và trường so sánh với mặc định vượt kiểm tra. Nhánh ẩn số đo chọn 0,32. Trên cùng các dự đoán test, kết quả lần lượt là **0,648997** và **0,627067**. Chuỗi minh chứng từ CV qua quyết định tới test có ở các tệp trên.

- Tiêu chí khóa trước yêu cầu tăng trung bình từ 0,002, dương trên ít nhất hai dataset, quyết định hợp lệ ở toàn bộ 12 phiên và đổi ngưỡng ở ít nhất bốn cặp. Quan sát thực tế là **+0,009795**, ba dataset dương, **12/12 hợp lệ**, ngưỡng khác ở **5/6 cặp**.
- Kiểm tra input có kiểm soát trên sáu cặp. Thay đổi điểm CV làm prompt có feedback thay đổi. Prompt đối chứng giữ nguyên. Chạy lại evaluator từ artefact kiểm tra được toàn bộ lựa chọn, dự đoán test đã lưu và mức phí trong trần từng phiên.
- Đợt chọn ngưỡng dùng **0,00702775 USD** theo usage và tính vào ngân sách. Các đợt 064–069 cộng lại dùng **0,15779475 USD** theo usage và **0,16062525 USD** tính vào ngân sách. Khác biệt là một request chưa rõ usage ở báo cáo 065.
- 12 kiểm thử feedback hiện có đạt. Chạy cả suite cùng tiến trình có 5 lỗi ở các kiểm thử resume cũ khi dùng chung module runtime. Ba nhóm bị ảnh hưởng đạt khi chạy riêng, lần lượt 13, 21 và 19 kiểm thử.

## Hạn chế và việc chưa làm

- Kết quả xác nhận giá trị của feedback **ở quyết định chọn ngưỡng** trên ba nguồn và mô hình dùng chung. Benchmark năm phương pháp hiện có dùng giao thức chọn cấu hình khác. Việc áp dụng bước chọn ngưỡng vào giao thức đó cần điều kiện chung cho cả năm phương pháp.
- Validator kiểm tra cấu trúc, ngưỡng và trường so sánh điểm với mặc định. Lý do dạng văn bản cần đọc cùng số đo. Chẳng hạn câu giải thích của bankruptcy seed 137 gọi 0,03 là điểm cao nhất, trong khi 0,03 dẫn theo điểm thấp hơn giữa hai lần chia và 0,05 cao hơn nếu lấy trung bình. Giao thức chọn theo cách lấy điểm thấp hơn đã khóa trước. 
- Đối chứng đo lợi ích của cả luồng dùng feedback, gồm phép lọc của Python và quyết định dựa trên quan sát từ LLM. Chưa tách riêng mức đóng góp của LLM so với chọn ngưỡng hoàn toàn bằng Python.

## Bước tiếp theo

Gắn quyết định chọn ngưỡng sau khi Agent khóa cấu hình ML. Khi đánh giá đầu cuối, đối chứng tất cả phương pháp với cùng quy tắc về ngưỡng và tập test riêng. Lưu dãy quan sát, hành động được chấp nhận và thay đổi macro-F1 để dùng trong phần trình bày.
