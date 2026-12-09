# Giao thức so sánh năm phương pháp sau bản sửa feedback

Khóa ngày 09/12/2026 trước khi chạy 45 phiên. Câu hỏi chính là liệu thông tin từ các lượt CV trước có giúp Agent tìm được **cấu hình ML cho điểm test tốt hơn** khi mọi phương pháp đều có quyền chọn ngưỡng như nhau. Câu hỏi phụ là điểm thay đổi thế nào khi để GPT chọn ngưỡng cuối theo quy trình của Studio. [Giao thức đóng băng, mã băm và toàn bộ cấu hình](../artifacts/studio_five_methods/protocol.json)

## Dữ liệu và điều kiện chung

| Nguồn | Bài toán | Đầu vào dùng trong phép thử |
|---|---|---|
| [Mammographic Mass](https://archive.ics.uci.edu/dataset/161/mammographic+mass) | Khối lành hay ác tính | 961 hàng. Dùng tuổi và ba thuộc tính hình ảnh. Bỏ cột đánh giá tổng thể BI-RADS của người đọc phim. |
| [Indian Liver Patient](https://archive.ics.uci.edu/dataset/225/ilpd+indian+liver+patient+dataset) | Phân biệt hai nhóm theo nhãn gốc | 583 hàng. Dùng chín cột số và bỏ cột giới tính dạng chữ. |
| [Chess, King–Rook vs King–Pawn](https://archive.ics.uci.edu/dataset/22/chess+king+rook+vs+king+pawn) | Quân trắng có thể thắng thế cờ đã cho hay không | 3.196 thế cờ. Mã hóa 36 thuộc tính gốc thành 37 cột chỉ báo bằng bảng mã cố định. |

Cả ba bộ đều mới đối với quá trình phát triển Agent trong repo. Mỗi bộ dùng ba seed 42, 137 và 2026. Mỗi seed giữ riêng một trong năm phần làm test. Các hàng có cùng vector đầu vào luôn nằm trong cùng nhóm khi chia. Trên phần phát triển, mỗi cấu hình được đo bằng ba lần CV, mỗi lần ba fold. Điểm được tính từ dự đoán ngoài fold rồi lấy trung bình ba lần. Mỗi nhánh có 24 lượt, bắt đầu bằng cùng tám họ, trong đó lượt 1 là Logistic Regression. Mỗi ca có danh sách cố định 40 cấu hình hợp lệ. [Mã chuẩn bị dữ liệu và chia tập](../scripts/studio_comparison_protocol.py)

## Khác nhau ở bước nào?

| Phương pháp | Cách chọn 16 lượt còn lại |
|---|---|
| Random Search | Dùng ParameterSampler của scikit-learn để lấy mẫu đều các cấu hình còn lại, mỗi cấu hình chỉ thử một lần. |
| Optuna TPE | Sau tám lượt chung và hai lượt ngẫu nhiên, dùng mật độ TPE đa biến của Optuna 4.9 để chấm tất cả cặp họ–biến thể chưa thử. Lấy cặp có điểm thu nhận cao nhất. Đây là cách áp TPE cho danh sách hữu hạn của dự án. [Optuna TPESampler](https://optuna.readthedocs.io/en/v4.9.0/reference/samplers/generated/optuna.samplers.TPESampler.html) |
| Theo luật | Sau lượt 8 và 16, luôn chọn cấu hình có CV tốt nhất còn biến thể để thử. Python phân bổ nhóm tám lượt tiếp theo bằng cùng hàm với Studio. Đây là đối chứng xem việc hỏi GPT có mang thêm giá trị so với quy tắc đơn giản này hay không. |
| GPT ẩn feedback | GPT thấy ID các phương án đã thử và kế hoạch trước. Khi phân bổ các họ tiếp theo, Python dùng thứ tự đã chạy. Sau khi kết thúc tìm kiếm, bộ đánh giá chọn cấu hình và ngưỡng cuối theo CV như các nhánh khác. |
| GPT có feedback | Dùng quy trình Studio sau bản sửa 078. GPT nhận số đo CV, cấu hình dẫn đầu, biến thể mới tốt nhất và kết quả dự báo trước. Python dùng mốc do GPT chọn cùng thứ hạng CV để phân bổ lượt tiếp theo. |

## Chấm điểm và mở test

- **Bảng chính** dùng cùng 18 ngưỡng và cùng quy tắc chọn cấu hình–ngưỡng theo macro-F1 CV cho cả năm phương pháp. Điểm test là macro-F1 trên phần giữ riêng. Mốc so sánh thêm là LR ban đầu ở ngưỡng 0,50.
- **Hai phép đối chiếu** gồm giữ nguyên cấu hình thắng của từng nhánh rồi áp ngưỡng 0,50 và cho riêng GPT có feedback chọn ngưỡng cuối từ danh sách sát điểm CV tốt nhất theo chính sách Studio. Cả hai lựa chọn đều được ấn định trước khi mở test.
- **Tiêu chí điểm** kế thừa nghiên cứu 070. Có feedback cần hơn nhánh ẩn trung bình ít nhất 0,002 macro-F1 và có chênh lệch dương trên ít nhất hai bộ dữ liệu. **Tiêu chí truy vết** yêu cầu đủ hai đề xuất tìm kiếm hợp lệ cho từng phiên feedback. Ta cũng phát lại việc phân bổ khi giữ nguyên mốc của GPT nhưng bỏ xếp hạng theo CV.
- Hai nhánh GPT dùng cùng snapshot và trần nhóm 0,066 USD/phiên trên chín ca này. Mỗi mốc chỉ gọi một lần. Lỗi đề xuất được ghi vào kết quả cùng số lượt thực hiện. Tất cả 45 lựa chọn phải được khóa trước khi tính điểm test. Ba seed của cùng một bộ có thể dùng chung một số hàng test.

## Kiểm tra lại từ kết quả đã lưu

Dùng Python 3.11 với các phiên bản thư viện ghi trong giao thức. Ba lệnh sau lần lượt phát lại các lựa chọn từ log, tính lại điểm từ các lựa chọn đã khóa và lập bảng tổng hợp.

```sh
.venv/bin/python -m scripts.studio_five_methods seal
.venv/bin/python -m scripts.score_studio_comparison
.venv/bin/python -m scripts.summarize_studio_comparison
```

Lệnh chấm riêng bổ sung bước nhập hàm kiểm tra mã băm. Lệnh chấm ban đầu dừng tại bước này, trước khi đọc dự đoán test. Giao thức và tệp khóa 45 lựa chọn được giữ nguyên mã băm; cả hai lệnh chấm dùng cùng hàm fit và chấm từng ca đã khóa từ đầu.
