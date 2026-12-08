# 073 — ML Studio cho dữ liệu và mục tiêu của người dùng

**Ngày 05/12/2026.** Đã chạy hai phiên từ trình duyệt, gồm một phiên 24 cấu hình có gọi GPT và một phiên đạt mục tiêu ngay ở lượt đầu. [Mở ML Studio](http://127.0.0.1:8765)

## Dùng thử

1. Chọn **Dùng thử dữ liệu Breast Cancer** hoặc tải một tệp CSV UTF-8 có tiêu đề, phân cách bằng dấu phẩy. Chọn cột nhãn nhị phân, lớp dương và các cột cần bỏ. Đặc trưng dùng để train phải là số.
2. Chọn Macro-F1, Recall, Precision hoặc Accuracy. Chọn tìm điểm cao nhất hoặc dừng ở một mức CV cụ thể. Có thể thêm một mức tối thiểu cho chỉ số thứ hai.
3. Chọn **Chạy thực nghiệm**. Trang cập nhật điểm LR ban đầu, trần API, số lượt, chi phí và từng quyết định. Mở một lượt để xem cấu hình, điểm từng lần CV và số đếm TP/FP/FN/TN. Vào **Lịch sử phiên** để xem lại.
4. Khi cần mở lại máy chủ, chạy `.venv/bin/python -m scripts.studio_web` tại thư mục repo. Dữ liệu CSV, yêu cầu, ledger và kết quả nằm trên máy ở `results/studio/`. Máy chủ phục vụ một phiên huấn luyện tại một thời điểm. Đóng tab vẫn có thể mở lại phiên khi máy chủ đang chạy.

## Cách web ra quyết định

- Mã hóa lớp dương theo lựa chọn của người dùng. Tách test theo nhóm hàng trùng đặc trưng trước khi tìm cấu hình. Trên phần phát triển, đo ba lần CV ba fold. Ở mỗi lần, ghép dự đoán ngoài fold để tính điểm. Dùng trung bình ba lần để so cấu hình và ngưỡng. Precision được tính bằng 0 khi không có mẫu nào được dự đoán dương.
- Xếp các phương án đạt điều kiện phụ lên trước, sau đó so chỉ số chính. Nếu mọi phương án đều trượt điều kiện phụ, ưu tiên phương án đến gần mức tối thiểu nhất và báo rõ tình trạng. Target được xét trên CV. Khi LR ở ngưỡng 0,50 đủ điều kiện, phiên có thể kết thúc ở lượt đầu.
- Phiên dài đo tối đa 24 cấu hình. GPT chọn cấu hình làm mốc để Python phân bổ lượt thử biến thể sau lượt 8 và 16. Ở cuối phiên tìm kiếm đủ lượt, GPT chọn ngưỡng trong tập ứng viên cùng mức đáp ứng điều kiện phụ và sát điểm CV tốt nhất. Lưu lời giải thích, ID bằng chứng, số đo, kỳ vọng và các biến thể thực tế. Chọn được ngưỡng và mô hình mới refit rồi đánh giá test.
- Dùng chung sáu trần v4 và GPT-5 mini đã chọn. Với target, khoảng cải thiện được tính trên chỉ số người dùng chọn, so với điểm LR ở ngưỡng 0,50. Khi LR đã đạt điểm chính nhưng thiếu điều kiện phụ, khoảng cải thiện chỉ số chính bằng 0. Giới hạn tiền áp dụng cho cả phiên, kể cả khoản giữ lại cho request chưa rõ usage. Quyết định dùng chung trần cho các chỉ số là yêu cầu phạm vi của đồ án. Tỷ lệ hoàn thành đã đo trước đây thuộc giao thức macro-F1. [Chính sách chi phí](../configs/grounded_cost_policy_v4.json)

## Kiểm tra và kết quả thực tế

| Kiểm tra qua Chrome | Kết quả |
|---|---|
| Dữ liệu mẫu, lớp dương malignant, tối đa Recall với Precision ≥ 0,90 | 24 cấu hình, ba quyết định GPT, chọn SVC ở ngưỡng 0,40. CV đạt recall 0,9745 và precision 0,9103. Trên 114 mẫu test, recall 0,9524 và precision 0,8696. Điều kiện precision đạt trên CV và hụt trên test. |
| Tải CSV qua ô chọn tệp, target Accuracy ≥ 0,80 | LR đạt 0,9751 trên CV, dừng sau một cấu hình. Accuracy test 1,0000 trên 114 mẫu ở lần chia này. Chi phí API 0 USD. |
| Chi phí phiên Recall | 0,00305350 USD theo usage và tính vào ngân sách. Trần nhóm Maximize A là 0,036 USD. |
| Giao diện và phép tính | Kiểm tra trang trên Chrome ở chiều rộng 1.365 và 390 px, mở lịch sử qua giao diện. Bốn kiểm thử tự động đối chiếu chỉ số với scikit-learn, thay tiêu chí xếp hạng, áp sáu trần và kiểm tra đầu vào sai. |

[Bằng chứng hai phiên và usage](../artifacts/studio_acceptance/results.json) · [Bộ chạy](../scripts/studio_engine.py) · [Máy chủ](../scripts/studio_web.py) · [Kiểm thử](../tests/test_studio_engine.py)

## Phạm vi và bước tiếp theo

Bản chạy web giới hạn ở phân loại nhị phân, đặc trưng số và CSV tối đa 12 MiB. Bộ đo web chấm cả 18 ngưỡng cho mỗi cấu hình để xử lý điều kiện phụ. Đây là giao thức ứng dụng riêng với nhánh benchmark lịch sử. Hai phiên trên kiểm tra sản phẩm và không dùng để xếp hạng lại năm phương pháp. Bước tiếp theo là ghi nhận phản hồi khi người dùng thử CSV và yêu cầu thực tế.
