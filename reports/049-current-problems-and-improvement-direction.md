# 049 — Vấn đề hiện tại và thứ tự cải thiện

**Ngày:** 2026-11-19  
**Liên quan roadmap:** chất lượng tối ưu và tác dụng feedback  
**Trạng thái:** hoàn thành chẩn đoán từ kết quả hiện có; chưa triển khai hoặc chạy phiên bản cải thiện tiếp theo.

## Kết quả chính

Hệ thống đã chạy ổn định hơn và vượt LR khởi tạo, nhưng **chưa chứng minh rằng feedback giúp chọn cấu hình tốt hơn**. Không nên quy toàn bộ kết quả cho dataset, model LLM hoặc ngân sách; đã có lỗi cụ thể trong cách sử dụng lịch sử cần sửa trước.

Điểm dưới đây là macro-F1 trên CV kiểm tra của bộ **development**, sau khi khóa cấu hình. Không phải test độc lập mới; không trộn với bảng test cũ trong báo cáo 048.

| Phương pháp | Trung bình |
|---|---:|
| LLM không feedback | 0,672038 |
| Random Search | 0,670002 |
| LLM có feedback | 0,669681 |
| Theo luật | 0,669047 |
| Optuna TPE | 0,665779 |
| LR khởi tạo | 0,585836 |

Feedback hơn LR trên cả 9 cặp dataset/seed, nhưng so với không feedback chỉ thắng/hòa/thua **3/2/4**, chênh trung bình **−0,002357**. Khoảng cách giữa các phương pháp tìm kiếm nhỏ; chưa có bằng chứng về khác biệt có ý nghĩa thống kê. Có thể nói đã vượt cấu hình khởi tạo; chưa thể nói đã vượt baseline tìm kiếm cơ bản.

## Công việc và quyết định

### 1. Đã có feedback, nhưng chưa chuyển thành quyết định hiệu quả

**Bằng chứng:** ở Haberman lượt 10, LLM dùng train–CV gap khoảng 0,204 làm căn cứ cho khả năng underfitting rồi tăng capacity; gap này không chứng minh underfitting. Điểm cấu hình mới là 0,534685, thấp hơn incumbent 0,640968. Lượt tiếp theo có phản ánh thất bại nhưng vẫn chỉ đạt 0,553232. Ở PC1 lượt 20, văn bản reflection gọi lượt 17 là kết quả mới nhất, trong khi kết quả mới nhất là lượt 19; lượt 17 là incumbent.

**Vấn đề:** validator kiểm tra được cấu hình và ID, nhưng chưa kiểm tra đúng nghĩa lời giải thích. Mã hiện hành ghi rõ `free_text_verified=False`. Dẫn đúng bằng chứng không bảo đảm diễn giải đúng; một giả thuyết ML thất bại cũng không tự động là lỗi reasoning.

**Hướng sửa:** tách rõ `latest_result`, `incumbent` và so sánh trước/sau; Python tính các sự kiện như tăng/giảm điểm, chiều thay đổi tham số, precision/recall và FP/FN. LLM chịu trách nhiệm đưa giả thuyết và kế hoạch thử, không tự tính hoặc viết lại sự kiện. Kiểm tra các khẳng định có thể kiểm chứng; không hứa validator chứng minh được toàn bộ lập luận ML.

### 2. Đề xuất trùng là lỗi còn tồn tại, nhưng không giải thích hết F1 thấp

**Bằng chứng:** feedback có 51 cấu hình tương đương đã thử bị từ chối; không feedback có 1. Tổng 53 response bị từ chối của feedback tốn 0,15716640 USD theo usage. Hiện thông báo lỗi chỉ yêu cầu chung “change an effective setting”, không chỉ ra thí nghiệm trùng.

**Hướng sửa:** trả lại ID cấu hình trùng, các giá trị sau chuẩn hóa và lý do tương đương. Ghi rõ tham số nào thay đổi trên JSON nhưng không thay đổi pipeline thực thi. Kiểm tra các tình huống này bằng log có sẵn trước khi gọi API.

**Giới hạn:** 17/18 phiên feedback đã chạy đủ 24 cấu hình; chỉ một phiên dừng ở 22 vì ngân sách. Vì vậy giảm lời gọi trùng chủ yếu cải thiện chi phí và độ tin cậy; chưa đủ để kết luận F1 sẽ tăng. Pilot v6 trước đó cũng đã hết lỗi đầu ra nhưng chưa tạo ưu thế feedback.

### 3. Tín hiệu CV và cách chọn cấu hình có dấu hiệu chưa ổn định

**Bằng chứng:** sau tám cấu hình đầu, feedback tăng best-CV ở 15/18 phiên, còn không feedback là 11/18. Tuy nhiên điểm CV tìm kiếm cao hơn CV kiểm tra trung bình 0,007049 ở feedback, so với 0,003088 ở không feedback.

**Giả thuyết:** feedback có thể đang bám vào dao động của điểm đã quan sát, thay vì cải thiện đủ ổn định để giữ được lợi thế khi đổi cách chia. Đây chưa phải kết luận nhân quả. Nguy cơ tối ưu quá mức tiêu chí CV đã được nghiên cứu trong [Cawley & Talbot, JMLR 2010](https://jmlr.org/papers/v11/cawley10a.html); bài báo không chứng minh nguyên nhân cụ thể trong repo.

**Hướng kiểm tra:** tận dụng điểm từng lần chia đã lưu để xem thứ hạng cấu hình và các quyết định sau kết quả tăng/giảm có ổn định không. Nếu cần một bước xác nhận shortlist, phải áp cùng quy tắc và tính cả chi phí ML cho các phương pháp. Không thử nhiều cách chọn rồi báo cách thắng trên chính bộ kiểm tra hiện tại. Không mặc định thêm fold sẽ giải quyết được — bản hiện tại đã dùng chín fold.

### 4. Cần làm rõ và kiểm tra đối chứng Random/TPE

Random Search hiện tự viết bộ lấy mẫu; TPE dùng **Optuna TPESampler thật**, với `n_startup_trials=5`, khác mặc định 10 của Optuna 4.9.0. Khác mặc định không tự động là sai hoặc yếu hơn. Các phương pháp cùng không gian cấu hình và phép đo; đây chưa phải so sánh với toàn bộ một sản phẩm AutoML.

Đếm lại từ log 63 phiên:

| Phương pháp | Số họ model trung bình trong 8 cấu hình đầu | Số họ model trung bình cả phiên |
|---|---:|---:|
| LLM có/không feedback | 8,00 | 8,00 |
| Random Search | 5,00 | 7,33 |
| TPE | 5,22 | 8,00 |
| Theo luật | 4,33 | 8,00 |

LLM được quy định khám phá đủ tám họ trước, rồi phải đổi họ sau ba lượt liên tiếp. Đây là một phần chiến lược của hệ thống, nên kết quả hơn Random/TPE không thể quy riêng cho reasoning. Hai nhánh LLM cùng chiến lược này, do đó nó không giải thích việc feedback thua không feedback.

TPE còn nhận **36 quan sát từ cache** trên chín phiên: cấu hình trùng được `tell` lại điểm cũ, không tốn thêm lượt ML. Random có ba đề xuất trùng bị loại và lấy lại mẫu. Cơ chế này cần công bố và kiểm tra độ nhạy, nhưng chưa có bằng chứng nó làm TPE kém; không nên tự kết luận hoặc xóa lịch sử để cải thiện bảng điểm.

**Hướng kiểm tra:** dùng `RandomSampler` chính thức làm đối chứng triển khai, giữ phân phối và miền tham số tương đương; kiểm tra ánh xạ `ask/tell`, cấu hình điều kiện và cách tính lượt trùng của TPE. So sánh cấu hình TPE hiện hành với mặc định trên development theo protocol định trước. Không chọn mặc định chỉ vì “có sẵn”, cũng không giữ cấu hình yếu để Agent dễ thắng.

Tham khảo chính thức đúng phiên bản: [TPESampler 4.9.0](https://optuna.readthedocs.io/en/v4.9.0/reference/samplers/generated/optuna.samplers.TPESampler.html), [RandomSampler 4.9.0](https://optuna.readthedocs.io/en/v4.9.0/reference/samplers/generated/optuna.samplers.RandomSampler.html). Các phép kiểm tra cụ thể bên trên là đề xuất của dự án, không phải quy trình được những tài liệu này bắt buộc.

### 5. Chưa có phép đo đủ mạnh về lợi ích của feedback

Ba dataset hiện tại đã dùng để chẩn đoán và sửa hệ thống. Các seed/fold trên cùng dataset có chồng lấp; 18 cặp lặp không tương đương 18 dataset độc lập. Sáu ví dụ reasoning chỉ chứng minh có lỗi cụ thể, chưa cho biết tỷ lệ lỗi toàn bộ.

**Hướng sửa đánh giá:** ngoài điểm cuối, ghi mức tăng sau giai đoạn khám phá, tỷ lệ đề xuất trùng, tỷ lệ phản ánh đúng kết quả mới nhất, tính đúng của bằng chứng và thay đổi kế hoạch sau thất bại. Kiểm tra ghép cặp hai nhánh cùng metadata/cấu hình đã thử; khi đánh giá quyết định tại cùng trạng thái thì cố định cả lịch sử đầu vào. Các điểm giải thích không được dùng để bù cho kết quả ML kém. Chấm văn bản bằng tiêu chí cố định, ẩn tên nhánh khi có người chấm.

## Bước tiếp theo theo thứ tự

| Bước | Việc cần làm | Điều kiện để đi tiếp |
|---|---|---|
| 1. Kiểm tra offline và đối chứng | Kiểm tra baseline, ánh xạ tham số, cache; dựng các tình huống latest/incumbent, trùng cấu hình và diễn giải sai từ log | Có kết quả kiểm tra tái lập; biết điểm nào là lỗi, điểm nào chỉ là lựa chọn thiết kế |
| 2. Sửa feedback ở phiên bản mới | Context rõ sự kiện, lỗi trùng có chỉ dẫn, giả thuyết tách khỏi quan sát; giữ nguyên bản cũ | Qua kiểm thử cấu hình/ID/sự kiện và không rò rỉ metric sang nhánh không feedback |
| 3. Thử nghiệm ghép cặp có giới hạn | Khóa trước case, seed, tiêu chí; thay một nhóm yếu tố mỗi lần, giữ trần từng case | Báo đủ cả kết quả tốt/xấu; xem đồng thời F1 và lỗi reasoning, không mở rộng chỉ vì có vài ví dụ tốt |
| 4. Xác nhận sau khóa phiên bản | Chạy ma trận đủ trên dữ liệu chưa dùng sửa; cùng điều kiện cho baseline | Mới kết luận lợi ích feedback và khả năng vượt baseline cơ bản; nếu kết quả chưa đạt thì báo đúng giới hạn |

Ưu tiên đầu tiên là **kiểm tra đối chứng và sửa cách dùng feedback**. Chưa có bằng chứng cần tăng trần, đổi sang LLM đắt hơn hoặc thu hẹp tập hành động. Không tiếp tục chạy lại toàn bộ ma trận chỉ với kỳ vọng điểm sẽ tự tăng.

## Đầu ra, kiểm tra và bằng chứng

- [Kết quả đầy đủ 047](047-expanded-feedback-quality-results.md), [tổng hợp 048](048-comprehensive-budget-model-and-system-results.md).
- [Phân tích điểm, chi phí và lỗi](../artifacts/quality_study_v1/analysis.json), [sáu ví dụ quyết định](../artifacts/quality_study_v1/fixed_decision_examples.json).
- [Đếm mới về khám phá model và cache](../artifacts/quality_diagnosis_v1/search_mechanics.json): đọc state của 63 phiên, ưu tiên continuation đã hoàn tất; lưu đường dẫn và SHA-256 nguồn. Đếm họ model từ `config.model_id` trong tám kết quả đầu/cả phiên, đếm trạng thái event; lượt LR khởi tạo không có event đề xuất.
- Đối chiếu mã [context/validation v7](../scripts/planning_v7/decision.py), [Random](../src/proposers/random_search.py), [TPE](../src/proposers/optuna_search.py), [vòng chạy baseline](../scripts/run_matched_baselines.py).
- Lần này chỉ đọc, tổng hợp log và đối chiếu tài liệu nguồn; **không gọi API, không train ML mới, không sửa thuật toán hoặc kết quả cũ**.

## Hạn chế

Đã xác định được lỗi trùng, nhầm latest/incumbent và giới hạn đối chứng. Chưa xác định được tỷ trọng đóng góp của từng nguyên nhân vào chênh lệch F1; chưa chứng minh các hướng sửa đề xuất sẽ cải thiện điểm. Các kiểm tra tiếp theo cần trả lời điều đó trước khi mở rộng thực nghiệm.
