# 080 — Feedback có giúp Agent chọn cấu hình tốt hơn?

Ngày 09/12/2026. **Mục tiêu chính vẫn chưa đạt.** Trên test độc lập của bản 079, Agent có feedback thua nhánh ẩn feedback 0,00535 macro-F1, với 0 thắng, 6 hòa và 3 thua. Bản thử mới cho GPT chọn trực tiếp từng cấu hình. Trên chín ca **phát triển**, chênh lệch là **+0,00043**, có 2 thắng, 5 hòa, 2 thua và chỉ một trong ba bộ có chênh lệch dương. Điều kiện chốt trước là tăng ít nhất 0,002 và dương trên ít nhất hai bộ. Bản thử được giữ ở nhánh thực nghiệm; Studio vẫn dùng phiên bản đã ghi trong 079. [Kết quả test 079](079-five-methods-studio-holdout.md) · [Tiêu chí và giao thức 080](../artifacts/direct_feedback_development/protocol.json)

## Chỗ thiết kế cũ gặp vấn đề

Trong 079, GPT được chọn **một cấu hình làm mốc** sau lượt 8 và 16. Python lấy họ của mốc, bổ sung tối đa ba họ theo thứ hạng, rồi lần lượt thử các biến thể theo thứ tự định sẵn. GPT có thể giải thích rằng kết quả vừa đo đáng để đổi hướng, nhưng không thể chỉ định ngay một biến thể cụ thể ở cuối danh sách. Thực tế, GPT chọn cấu hình dẫn đầu CV ở 18/18 quyết định. Đáng chú ý hơn, trong sáu phiên hụt dự báo ở lượt 8 còn một quyết định tìm kiếm tiếp theo, năm phiên chọn lại **đúng cấu hình cũ** ở lượt 16. Cả chín phiên cuối cùng chọn cùng cấu hình thắng như phương pháp theo luật. [Lịch, dự báo và kết quả từng lượt](../artifacts/studio_five_methods/analysis.json)

## Đã sửa và đối chứng thế nào?

- Hai nhánh cùng dùng GPT-5 mini, cùng 40 ứng viên từ tám họ, cùng thông tin về dữ liệu, cùng lịch 8 + 8 + 8, cùng giới hạn và cùng quy tắc chọn ngưỡng. Sau tám cấu hình ban đầu, GPT tự chọn **tám ID cụ thể** mỗi lần. Nó có thể chọn trực tiếp một biến thể chưa thử ở bất kỳ vị trí nào. Cả hai nhánh đều được chọn ít nhất ba họ mỗi lượt quyết định và được hướng dẫn dành chỗ cho thăm dò.
- Nhánh có feedback nhận điểm từng lần CV, recall của mỗi lớp và dự báo trước đã đạt hay hụt. Nhánh ẩn thấy các ID đã thử cùng kế hoạch trước, chỉ biết dự báo của chính mình. Phép kiểm thử đảo số đo giữ nguyên đầu vào nhánh ẩn. Hai đối chứng CPU là luật bám họ dẫn đầu của 079 và luật ưu tiên ba họ có CV tốt nhất rồi dành lượt cho các họ ít được thử. [Mã chọn cấu hình và kiểm tra đầu ra](../scripts/feedback_direct_batch.py) · [Kiểm thử quyền chọn và ẩn điểm](../tests/test_feedback_direct_batch.py)
- Dùng Rice, HTRU2 và Electrical Grid, mỗi bộ ba seed. Với từng seed, bỏ phần test lịch sử rồi chia tiếp phần phát triển thành phần tìm kiếm và phần validation. Khóa lựa chọn của cả 36 phiên trước khi chấm validation. Ba bộ test của 079 không tham gia bước sửa này. Đây là phép thử phát triển trên nguồn dữ liệu dự án từng khảo sát. [Nguồn dữ liệu](064-feedback-allocation-and-racing.md) · [Khóa lựa chọn](../artifacts/direct_feedback_development/selection_lock.json)

## Kết quả

Macro-F1 trên validation, trung bình ba seed mỗi bộ. Chênh lệch lấy theo thứ tự có feedback trừ ẩn feedback.

| Bộ dữ liệu | GPT có feedback | GPT ẩn feedback | Chênh lệch | Luật bám họ dẫn đầu | Luật có thăm dò |
|---|---:|---:|---:|---:|---:|
| Rice | 0,93998 | 0,94167 | −0,00169 | 0,94081 | 0,94081 |
| HTRU2 | 0,91133 | 0,91922 | −0,00788 | 0,91133 | 0,91133 |
| Electrical Grid | 0,91304 | 0,90217 | +0,01087 | 0,91830 | 0,91830 |
| **Trung bình** | **0,92145** | **0,92102** | **+0,00043** | **0,92348** | **0,92348** |

Cả 36 phiên chạy đủ 24 cấu hình. Cả 36 đề xuất GPT hợp lệ. Chi phí theo usage là **0,05938830 USD**, chi phí tính vào ngân sách là **0,06223950 USD** theo mức giá chưa giảm do cache. Phiên cao nhất tính 0,00447125 USD. [Điểm đủ chín cặp](../artifacts/direct_feedback_development/results.json) · [Phân tích từng ca và chi phí](../artifacts/direct_feedback_development/diagnosis.json)

## Điều gì giải thích kết quả?

1. **Có ca feedback mang lại lợi ích thật trên validation.** Trên Grid seed 137, nhánh có feedback tìm được biến thể SVC tốt hơn cấu hình SVC ban đầu của nhánh ẩn. Chênh lệch CV là **+0,01981**, chênh lệch validation là **+0,03261**. Luật bám họ dẫn đầu cũng tìm được biến thể đó. [Quyết định có feedback](../artifacts/direct_feedback_development/grid_137/feedback/selection.json) · [Quyết định ẩn feedback](../artifacts/direct_feedback_development/grid_137/blind/selection.json)
2. **Xếp hạng CV không phải lúc nào cũng giữ được trên dữ liệu để riêng.** Trên HTRU2 seed 2026, Random Forest của nhánh feedback hơn Logistic Regression của nhánh ẩn **0,00141** trên CV nhưng kém **0,03043** trên validation. Trên Rice seed 2026, cả hai phương án cuối đều đã có trong danh sách nhánh feedback thử. Chênh lệch CV chỉ **0,00007**, còn validation đi theo chiều ngược lại. Riêng ca Rice cho thấy mở rộng quyền chọn hành động vẫn chưa giải quyết được lỗi chọn cuối. [Dự đoán HTRU2](../artifacts/direct_feedback_development/htru2_2026/validation.json) · [Dự đoán Rice](../artifacts/direct_feedback_development/rice_2026/validation.json)
3. **Trong danh sách 40 cấu hình, phần điểm CV còn có thể tìm thêm khá nhỏ.** Sau khi khóa các quyết định, đã đo nốt 53 cấu hình còn thiếu bằng CPU. Luật bám họ dẫn đầu đã chạm mức CV cao nhất của cả danh sách ở **8/9 ca**, GPT có feedback ở **5/9**, GPT ẩn ở **4/9**. Trung bình GPT có feedback chỉ cách cấu hình tốt nhất trong danh sách **0,00046 điểm CV**. Đây là khoảng cách đo trên phần tìm kiếm; điểm validation và test vẫn phải đo riêng. [Kết quả duyệt đủ 40 ứng viên từng ca](../artifacts/direct_feedback_development/coverage.json)

## Kiểm tra thêm bước chọn cuối

Sau khi thấy các ca chênh lệch CV rất nhỏ, tôi thử một cách chốt khác cho cả bốn nhánh trên chính bộ phát triển này. Giữ ba cấu hình có CV tốt nhất của mỗi phiên cùng ngưỡng đã chọn, đo lại bằng ba cách chia ba fold khác trên cùng phần huấn luyện, rồi khóa lựa chọn mới. Chênh lệch validation của GPT có feedback so với ẩn feedback là **−0,00052**, với 1 thắng, 7 hòa và 1 thua. Thay cách chia fold ở bước cuối cũng chưa xử lý được vấn đề. Phép thử bổ sung dùng CPU, không phát sinh lượt gọi GPT. [Giao thức bổ sung](../artifacts/direct_feedback_development/finalists/protocol.json) · [Kết quả](../artifacts/direct_feedback_development/finalists/results.json)

## Thêm 16 cấu hình ngoài danh sách cũ

Mỗi ca được lấy trước hai cấu hình mới cho mỗi họ trong registry. Sau khi đo bằng CPU, khóa cấu hình tốt nhất theo CV trong từng danh sách 40 và 56 ứng viên, rồi mới chấm lại trên validation phát triển. CV tăng ở 4/9 ca, trung bình **+0,00036**. Trên validation có **1 tăng, 6 hòa, 2 giảm**, trung bình **−0,00204**. Đây là kết quả khi đo hết danh sách. Phiên người dùng vẫn chỉ có 24 lượt. [Danh sách đã khóa](../artifacts/direct_feedback_development/registry_screen/protocol.json) · [Điểm từng ca](../artifacts/direct_feedback_development/registry_screen/results.json)

## Quyết định và bước tiếp theo

Giữ kết luận chất lượng ở trạng thái **chưa đạt**. Hoàn tất web, kiểm tra đúng schema, giải thích đúng và dự báo đúng một số ca đều không đủ để xác nhận feedback giúp tăng điểm trên dữ liệu mới. Bộ kiểm thử phần mềm đạt 447/447; phát lại các quyết định trước khi mở validation và chấm lại từ cấu hình đã khóa cho cùng kết quả.

Bước tiếp theo là giữ chung 16 lượt đầu và tám đề xuất cuối của nhánh ẩn, rồi đo xem khi được sửa tối đa hai đề xuất, GPT có feedback cải thiện được bao nhiêu so với GPT ẩn feedback có cùng quyền sửa. Chỉ chuyển sang xác nhận trên nguồn dữ liệu mới khi đạt tiêu chí phát triển.
