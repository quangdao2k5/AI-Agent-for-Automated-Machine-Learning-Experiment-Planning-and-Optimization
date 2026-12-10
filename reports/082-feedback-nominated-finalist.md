# 082 — Cho Agent một suất đề cử ở vòng chọn cuối

**10/12/2026 · Đạt tiêu chí kiểm chứng đã khóa cho mục tiêu tối đa hóa macro-F1.** Trên ba bộ dữ liệu khác với các lần sửa gần đây, Agent có feedback đạt **0,79565** macro-F1 test, nhánh ẩn feedback đạt **0,79043**. Chênh lệch **+0,00522**, cao hơn mức yêu cầu +0,002. Có feedback dẫn ở **2/3 bộ**; tính từng cặp có **4 thắng, 2 hòa, 3 thua**. Đây là kết quả của phiên bản nghiên cứu 082. Studio hiện dùng phiên bản được đánh giá ở 079. [Tiêu chí chốt trước khi chấm](../artifacts/feedback_nominated_finalist/protocol.json) · [Kết quả đủ chín cặp](../artifacts/feedback_nominated_finalist/results.json)

## Từ vấn đề ở 081 đến thay đổi lần này

Ở 081, GPT đã thử được những cấu hình sau đó đạt điểm tốt trên dữ liệu để riêng. Bước lấy hai ứng viên đứng đầu CV đã loại cả năm cấu hình mới tốt hơn kết quả được trả về. Lần này Agent được **đề cử một cấu hình trước khi biết điểm của nó**. Cấu hình này chắc chắn được so trực tiếp với cấu hình dẫn đầu CV. Cả hai nhánh đều được quyền đề cử. [Phân tích 081](081-matched-feedback-plan-revision.md)

1. Chạy tám cấu hình đầu giống nhau, gồm LR và cấu hình mặc định của bảy họ còn lại. Ở lượt 8, 12, 16 và 20, cùng một phiên bản GPT-5 mini chọn bốn cấu hình tiếp theo từ danh sách 56 cấu hình hợp lệ. Nhánh có feedback thấy macro-F1 qua ba lần CV, recall của từng lớp và kết quả dự báo trước. Nhánh ẩn biết thông tin dữ liệu, các cấu hình đã thử và kế hoạch trước của chính nó. [Mã lập kế hoạch](../scripts/nominated_finalist_planner.py)
2. Tại lượt 20, GPT chọn một trong bốn cấu hình sắp chạy làm ứng viên cuối, đồng thời đề xuất ngưỡng phân loại. Sau đủ 24 lượt, Python so tối đa ba phương án trên phần dữ liệu dành riêng cho việc chọn cuối: cấu hình dẫn đầu tại ngưỡng CV, cấu hình được đề cử tại ngưỡng CV của nó, và chính cấu hình đó tại ngưỡng GPT đề xuất. Đồng điểm thì giữ cấu hình dẫn đầu CV. [Bộ chạy và quy tắc chọn](../scripts/study_nominated_finalist.py)
3. Khóa cấu hình và ngưỡng của **cả 18 phiên**. Sau đó mới huấn luyện lại trên phần tìm kiếm cộng phần chọn cuối, rồi đo trên test. Mỗi bộ có ba fold test rời nhau. Toàn bộ phép thử có 4.040 hàng test riêng biệt, mỗi hàng được cả hai nhánh dự đoán đúng một lần. [Khóa trước test](../artifacts/feedback_nominated_finalist/selection_lock.json) · [Đối chiếu lại từ 8.080 dự đoán](../artifacts/feedback_nominated_finalist/audit.json)

## Điểm cuối trên dữ liệu chưa dùng để chọn

Mỗi ô là macro-F1 test trung bình của ba fold. Hàng cuối lấy trung bình ba bộ với trọng số bằng nhau. LR là Logistic Regression khởi tạo với ngưỡng 0,50.

| Bộ dữ liệu | Có feedback | Ẩn feedback | Có trừ ẩn | LR |
|---|---:|---:|---:|---:|
| German Credit | **0,70839** | 0,69899 | +0,00940 | 0,70070 |
| Climate Simulation Crashes | **0,79439** | 0,77747 | +0,01692 | 0,83835 |
| MiniBooNE | 0,88417 | **0,89483** | −0,01066 | 0,83867 |
| **Trung bình** | **0,79565** | **0,79043** | **+0,00522** | **0,79258** |

Climate có 46 lần mô phỏng bị lỗi. Agent có feedback phát hiện đúng **34/46**, nhánh ẩn phát hiện **26/46**. Đổi lại, số lần cảnh báo nhầm tăng từ **14 lên 28**. LR vẫn có macro-F1 trung bình cao nhất trên bộ này. Trên MiniBooNE, nhánh có feedback nhận ra 592 sự kiện tín hiệu, nhánh ẩn nhận ra 613. [Ma trận nhầm lẫn và các dự đoán thay đổi](../artifacts/feedback_nominated_finalist/audit.json)

Dữ liệu gồm 1.000 hồ sơ German Credit ở bản 24 cột số, 540 mô phỏng Climate và mẫu ngẫu nhiên cố định 2.500 sự kiện MiniBooNE. Climate giữ nguyên cả một nhóm nghiên cứu làm test mỗi lần, bỏ hai cột Study và Run. Hai bộ còn lại giữ các hàng trùng đặc trưng trong cùng fold. [Mẫu, mã băm và cách chia](../docs/DATASETS.md) · [UCI German Credit](https://archive.ics.uci.edu/dataset/144/statloggermancreditdata) · [UCI Climate](https://archive.ics.uci.edu/dataset/252/climate+model+simulation+crashes) · [UCI MiniBooNE](https://archive.ics.uci.edu/dataset/199/miniboone+particle+identification)

## Điểm tăng đến từ đâu?

Nếu trả ngay cấu hình đứng đầu CV của từng phiên, có feedback đạt **0,79178**, nhánh ẩn **0,79417**. Khi cho ứng viên được đề cử vào vòng chọn cuối, điểm của nhánh có feedback **tăng 0,00387** còn nhánh ẩn **giảm 0,00374**. Kết quả dương áp dụng cho **toàn bộ quy trình tìm kiếm và chọn cuối**. Riêng phần tìm cấu hình dẫn đầu CV vẫn có chênh lệch **−0,00239** trên test. [Đối chứng cùng phiên, cùng test](../artifacts/feedback_nominated_finalist/results.json)

**Một quyết định có thể trình bày với thầy.** Trên German Credit seed 2026, ở lượt 20, GPT thấy Extra Trees và Random Forest là hai họ cạnh tranh nhất trên CV. Nó đề cử Random Forest có cây sâu tối đa 5, ít nhất 2 mẫu mỗi lá và cân bằng trọng số lớp. Trên phần chọn cuối, phương án này đạt **0,70129**, cao hơn Extra Trees dẫn đầu CV (**0,60216**). Python giữ ngưỡng **0,55** do CV chọn cho Random Forest. Ngưỡng **0,40** do GPT đề xuất chỉ đạt **0,56678**. Trên test, phiên có feedback đạt **0,72036**, nhánh ẩn đạt **0,70143**. Hai nhánh có cùng cấu hình và ngưỡng dẫn đầu CV trong ca này. [Đề cử trước khi chạy](../artifacts/feedback_nominated_finalist/german_2026/feedback/after_20/search_after_8.json) · [Điểm ba phương án](../artifacts/feedback_nominated_finalist/german_2026/feedback/selection.json) · [Quyết định nhánh ẩn](../artifacts/feedback_nominated_finalist/german_2026/blind/selection.json)

## Vì sao có ca thua lớn trên MiniBooNE?

Ở seed 2026, nhánh có feedback chọn SVC. SVC đạt **0,92441** ở vòng chọn cuối, sau khi huấn luyện lại chỉ còn **0,80265** trên test. Nhánh ẩn dùng Random Forest đạt **0,87487**. Trong mẫu có 15 hàng mà cả 50 đặc trưng đều bằng −999. Cả 15 nằm ở phần chọn cuối của fold này, nên chúng chỉ đi vào huấn luyện khi refit. Độ lệch chuẩn của riêng cột đầu tăng từ **1,17 lên 94,83**. SVC đang dùng chuẩn hóa theo độ lệch chuẩn. [Lựa chọn và ngưỡng đã khóa](../artifacts/feedback_nominated_finalist/miniboone_2026/feedback/selection.json)

Tôi kiểm tra riêng ảnh hưởng của 15 hàng này bằng CPU, giữ nguyên cấu hình, ngưỡng, seed và toàn bộ hàng test. Khi bỏ đúng 15 hàng khỏi phần huấn luyện lại, SVC đạt **0,90232**; Random Forest đạt **0,87880**. Đây là phép kiểm tra nguyên nhân *sau khi mở test*. Bảng chính phía trên giữ số đo theo giao thức ban đầu. Chưa có căn cứ để gán ý nghĩa “dữ liệu thiếu” cho mọi giá trị −999 người dùng tải lên. [Đối chiếu cả ba fold MiniBooNE](../artifacts/feedback_nominated_finalist/refit_diagnosis.json) · [Mã tái lập](../scripts/diagnose_miniboone_refit.py)

## Phạm vi kết luận và bước tiếp theo

- Đủ **18/18 phiên**, **432 lượt cấu hình theo phiên**, **72/72 quyết định GPT hợp lệ**. Chi phí API theo usage **0,15269185 USD**, chi phí tính vào ngân sách **0,15724225 USD**. Phiên cao nhất **0,01044425 USD**, trong trần tương ứng 0,036 hoặc 0,066 USD. Bộ kiểm thử đạt **452/452**. Các quyết định hợp lệ ở đây được kiểm về cấu trúc, ứng viên cho phép và kết quả dự báo trước. Chất lượng diễn giải tự do cần chấm riêng. [Log và điểm](../artifacts/feedback_nominated_finalist/results.json)
- Có thể báo cáo rằng **feedback cải thiện macro-F1 test trung bình trong phép so sánh đã khóa trên ba bộ này**. Có hai bộ cải thiện và một bộ giảm; chín fold có các phần huấn luyện giao nhau. Kết quả chưa đo mức biến động nếu gọi lại GPT với cùng một fold. Các mục tiêu Recall, Precision, Accuracy, đạt target và điều kiện phụ thuộc phạm vi nghiên cứu khác.
- Khi đưa cách chọn mới vào Studio, ưu tiên chế độ tối đa hóa macro-F1. Kiểm tra sự thay đổi phân phối đặc trưng giữa phần tìm kiếm và phần refit; có thể cho hai nhánh cùng thử cách chuẩn hóa ít nhạy với giá trị cực đoan đã có trong registry. Cần đánh giá thay đổi đó trên dữ liệu khác trước khi dùng số liệu để kết luận.
