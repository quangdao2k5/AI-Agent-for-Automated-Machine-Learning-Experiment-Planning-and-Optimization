# 079 — Feedback giúp Agent tìm cấu hình tốt hơn đến đâu?

Ngày 09/12/2026. **Khi cả năm phương pháp chọn ngưỡng theo cùng một quy tắc, Agent có feedback đạt macro-F1 test 0,7912.** Điểm này cao hơn LR khởi tạo (0,7700) và Random Search (0,7870), bằng phương pháp theo luật, thấp hơn Optuna TPE (0,7923) và GPT ẩn feedback (0,7965). So trực tiếp với nhánh ẩn, Agent hòa 6 ca, thua 3 ca và không thắng ca nào. Cả ba ca thua đều thuộc Mammographic Mass.

## Đã so sánh như thế nào?

Ba bộ dữ liệu mới, mỗi bộ ba seed, mỗi seed chạy năm phương pháp. Cả **45/45 phiên** hoàn tất 24 cấu hình, với cùng tám cấu hình khởi đầu, cùng danh sách 40 ứng viên, cùng fold và cùng 18 ngưỡng. Mỗi phương pháp chọn cấu hình và ngưỡng bằng macro-F1 trung bình trên ba lần CV ba fold. Sau khi khóa toàn bộ 45 lựa chọn mới huấn luyện lại trên tập phát triển và mở test. Ba bộ đều thuộc nhóm Maximize B, trần 0,066 USD/phiên GPT. [Giao thức, nguồn và cách chạy](../docs/STUDIO_FIVE_METHODS.md) · [Tệp khóa trước test](../artifacts/studio_five_methods/selection_lock.json)

Hai nhánh GPT dùng cùng GPT-5 mini và quyết định sau lượt 8 và 16. Nhánh có feedback thấy số đo, nhận xét về dự báo cũ và dùng thứ hạng CV để phân bổ lượt. Nhánh ẩn chỉ thấy ID đã thử và kế hoạch cũ, Python phân bổ các họ còn lại theo thứ tự đã thử. Bước chọn người thắng cuối dùng CV giống nhau. **Theo luật** trong bảng này luôn lấy cấu hình dẫn đầu CV còn biến thể. Đây là đối chứng trực tiếp cho giá trị của quyết định GPT so với một quy tắc đơn giản.

## Kết quả test

Macro-F1 trung bình trên ba seed mỗi bộ. Điểm tổng là trung bình đều trên chín ca. Dòng LR là mốc tham chiếu ở ngưỡng 0,50.

| Phương pháp | Mammographic Mass | Indian Liver Patient | Chess | Tổng |
|---|---:|---:|---:|---:|
| LR khởi tạo | 0,7968 | 0,5461 | 0,9671 | 0,7700 |
| Random Search | 0,7964 | 0,5725 | **0,9922** | 0,7870 |
| Optuna TPE | 0,7983 | 0,5869 | 0,9916 | 0,7923 |
| Theo luật | 0,7893 | **0,5926** | 0,9916 | 0,7912 |
| GPT ẩn feedback | **0,8053** | **0,5926** | 0,9916 | **0,7965** |
| GPT có feedback | 0,7893 | **0,5926** | 0,9916 | 0,7912 |

Agent có feedback hơn LR **0,02117** trung bình (6 thắng, 1 hòa, 2 thua). So với nhánh ẩn, chênh lệch là **−0,00535**. Tiêu chí khóa trước yêu cầu tăng ít nhất 0,002 và có chênh lệch dương trên ít nhất hai bộ. Kết quả đạt 0/3 bộ. Ba seed của một bộ có thể dùng chung một số hàng test nên các số đếm này chỉ mô tả chín cặp đã chạy. [Kết quả từng seed](../artifacts/studio_five_methods/results.json) · [Tổng hợp so cặp](../artifacts/studio_five_methods/analysis.json)

**Ảnh hưởng của ngưỡng.** Nếu giữ các cấu hình thắng và dùng ngưỡng 0,50 cho tất cả, feedback đạt 0,7895 và nhánh ẩn đạt 0,7966. Khi chạy thêm bước chọn ngưỡng cuối đúng như sản phẩm, GPT chọn cùng ngưỡng với quy tắc CV ở cả 9/9 phiên feedback, nên điểm vẫn là 0,7912. Trong năm phiên GPT chỉ có một ngưỡng hợp lệ. Bốn phiên còn lại có từ 2 đến 12 lựa chọn. Chênh lệch trong bảng chính đến từ các cấu hình đã thử và chọn. [Ví dụ 12 ngưỡng hợp lệ trên Chess](../artifacts/studio_five_methods/cases/chess_42/feedback/threshold.json)

## Vì sao có kết quả này?

- **Agent đọc đúng feedback nhưng luôn chọn phương án đang dẫn đầu.** Cả 18/18 đề xuất tìm kiếm hợp lệ. Trong 18 quyết định, GPT chọn cấu hình dẫn đầu 18 lần. Có 8 dự báo đạt và 10 dự báo hụt khi kiểm tra biến thể mới. Cả 9/9 phiên có feedback thử đúng cùng tập cấu hình và chọn đúng cùng cấu hình thắng như phương pháp theo luật. Khi giữ nguyên mốc GPT đã chọn và bỏ thứ hạng CV khỏi bước phân bổ của Python, tập cấu hình sắp thử đổi ở 18/18 mốc. Feedback có tác động đến việc phân bổ, nhưng riêng lựa chọn mốc của GPT chưa tạo ra giá trị tăng thêm so với luật ở lần đo này. [Các mốc và kết quả dự báo](../artifacts/studio_five_methods/analysis.json)
- **Ví dụ Mammographic, seed 137.** GPT có feedback chọn LR sau lượt 8, tiếp tục chọn LR sau lượt 16. Các lượt còn lại dành cho Logistic Regression, SVC, Gaussian NB và KNN. Phương án thắng vẫn là LR ban đầu, CV **0,8037**, test **0,7862**. Nhánh ẩn ưu tiên Random Forest hai lần, đi tới biến thể 4, CV **0,8055**, test **0,8021**. Cả ba seed của bộ này đều cho thấy nhánh ẩn thử được Random Forest 4, còn nhánh có feedback bỏ qua. [Lịch của nhánh có feedback](../artifacts/studio_five_methods/cases/mammographic_137/feedback/selection.json) · [Lịch của nhánh ẩn](../artifacts/studio_five_methods/cases/mammographic_137/blind/selection.json)
- **Indian Liver Patient và Chess.** Hai nhánh GPT thử các tập cấu hình khác nhau nhưng chọn cùng cấu hình cuối ở cả sáu ca. Vì thế sáu cặp hòa chính xác. Kết quả tốt hơn của nhánh ẩn trong bảng tổng tập trung ở một bộ dữ liệu.

## Chi phí, kiểm tra và bước tiếp theo

1. **45 lần gọi GPT**, chi phí theo usage và chi phí tính vào ngân sách đều **0,046565 USD cho toàn bộ đợt**. Phiên tốn nhất 0,00406925 USD. Tổng cộng 1.080 lượt cấu hình theo phiên, cần tính 335 kết quả CV riêng sau khi dùng lại đúng cấu hình trên cùng dataset, seed và fold. Phương pháp chỉ thấy kết quả những lượt chính nó đã chọn.
2. **444 kiểm thử đạt.** Đã phát lại các đề xuất và điểm dùng để khóa 45 lựa chọn, kiểm tra điểm test từ dự đoán và đối chiếu với hàm macro-F1 của scikit-learn. Lệnh mở test ban đầu thiếu một import và dừng ở bước xác minh tệp khóa. Lệnh chấm riêng gọi lại đúng bộ đánh giá từng ca đã khóa. Chạy lại cho kết quả trùng. [Mã chấm](../scripts/score_studio_comparison.py) · [Dự đoán từng ca](../artifacts/studio_five_methods/test) · [Mã tổng hợp](../scripts/summarize_studio_comparison.py)
3. **Việc nên thử tiếp theo trên dữ liệu phát triển** là so trực tiếp hai cách phân bổ cùng 24 lượt: luôn theo họ đang dẫn đầu, hoặc dành một phần lượt cho họ ít được thử khi dự báo cũ hụt hay lợi thế CV nhỏ. Cho cả GPT và luật cùng quyền thăm dò để đo được phần đóng góp riêng của GPT. Khóa quy tắc và mức cải thiện yêu cầu trước khi kiểm chứng trên dữ liệu khác. Ba bộ của báo cáo này đã mở test.
