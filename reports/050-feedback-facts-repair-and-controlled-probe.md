# 050 — Sửa cách biểu diễn feedback và thử nghiệm quyết định tiếp theo

**Ngày:** 2026-11-20  
**Liên quan roadmap:** cải thiện chất lượng sau chẩn đoán 049  
**Trạng thái:** hoàn tất kiểm tra baseline, bản sửa v8 và probe 18 quyết định; **chưa đạt điều kiện mở rộng thành benchmark cả phiên**.

## Kết quả chính

Đã sửa các điểm cụ thể về nhận diện kết quả mới nhất/incumbent và phản hồi lỗi cấu hình trùng. Chạy cùng sáu lịch sử cố định cho ba nhánh, thu được 18 cấu hình ML thành công.

Bản v8 có feedback đề xuất cấu hình đạt CV trung bình cao hơn hai đối chứng, nhưng **chưa cấu hình nào vượt incumbent đã có trong lịch sử**. Không thay bảng benchmark chính hoặc tuyên bố đã giải quyết được lợi ích feedback.

| Chỉ số trên 6 trạng thái/nhánh | v7 có feedback | v8 có feedback | v8 không feedback |
|---|---:|---:|---:|
| Hợp lệ ngay response đầu | 6/6 | 3/6 | 6/6 |
| Hợp lệ trong tối đa 2 response | 6/6 | 6/6 | 6/6 |
| Cấu hình ML chạy thành công | 6/6 | 6/6 | 6/6 |
| CV macro-F1 trung bình của **cấu hình vừa đề xuất** | 0,593985 | **0,634383** | 0,620325 |
| Số bước vượt incumbent | 0/6 | 0/6 | 0/6 |
| Mức tăng incumbent trung bình | 0 | 0 | 0 |

Điểm trong bảng là chất lượng **một đề xuất tiếp theo**, không phải điểm cuối của một phiên 24 lượt. v8 có feedback thắng/hòa/thua v7 **3/1/2**, và thắng/thua nhánh v8 không feedback **4/2**. Chỉ có sáu trạng thái trên ba dataset đã dùng phát triển; chưa suy rộng hoặc kết luận khác biệt có ý nghĩa thống kê.

## Công việc và quyết định

### 1. Kiểm tra đối chứng trước khi sửa Agent

- Tái hiện **27/27 phiên CPU** từ proposal và kết quả đã lưu: Random, TPE, theo luật; cấu hình đề xuất và kết quả đưa lại khớp log. Không train lại hoặc gọi API cho kiểm tra này.
- Xác nhận TPE thực sự dùng Optuna 4.9.0, startup của dự án là 5, mặc định thư viện là 10. Xác nhận 36 quan sát cache được nối đúng vào trial; không thấy lỗi ánh xạ trong các log đã kiểm tra.
- Dùng `optuna.samplers.RandomSampler` chính thức với cùng bộ ánh xạ không gian cấu hình, lấy **512 cấu hình hợp lệ**. Đây là kiểm tra tích hợp/miền tham số, chưa phải so sánh hiệu năng hoặc chứng minh hai bộ lấy mẫu có phân phối thực nghiệm giống hệt.

**Kết luận:** chưa có bằng chứng để đổ kết quả TPE thấp cho lỗi nối dữ liệu. Startup và chính sách ghi nhận cấu hình trùng vẫn là lựa chọn thiết kế cần kiểm tra độ nhạy riêng; lần này chưa chạy benchmark startup 5/10 và không đổi baseline cũ.

### 2. Bản sửa v8

- Python cung cấp riêng `latest_result`, `incumbent`, `previous_incumbent`, chênh lệch CV từng lần chia và precision/recall tính từ confusion matrix. LLM không phải tự suy lại vai trò của các ID từ cả lịch sử.
- Output thêm `observation`: ID mới nhất, incumbent trước lượt đó và kết quả so sánh. Validator kiểm tra đúng các trường này; **không nhận là đã kiểm chứng toàn bộ văn bản reasoning**.
- Khi cấu hình trùng, trả ID thí nghiệm đã thử và cấu hình hiệu dụng sau chuẩn hóa. Không chỉ báo chung “hãy đổi tham số”.
- Prompt thêm hướng dẫn về chiều regularization, phân biệt train–CV gap với bằng chứng underfitting, và phân biệt quan sát với giả thuyết. Giữ cùng model GPT-5 mini, đủ tám họ ML và trần hiện hành.

### 3. Probe có kiểm soát

Ba dataset Haberman, PC1, Climate, seed 42; prefix 9 và 19 của lịch sử v7 feedback lần lặp 1. Cả ba nhánh nhận cùng cấu hình đã thử; nhánh không feedback không nhận metric hoặc incumbent. Không truyền đoạn kế hoạch cũ sang bất kỳ nhánh nào, tránh rò rỉ kết quả vào nhánh không feedback.

Khóa contract, mã nguồn và checksum lịch sử trước khi chạy. Mỗi nhánh có tối đa hai response cho một đề xuất; xoay thứ tự gọi. Đo cấu hình hợp lệ bằng cùng ba lần CV ba fold. Không chọn lại case hoặc response để lấy điểm tốt hơn.

| Dataset, số kết quả có trong prefix | Incumbent sẵn có | v7 feedback | v8 feedback | v8 không feedback |
|---|---:|---:|---:|---:|
| Haberman, 9 | 0,640968 | 0,602604 | 0,632637 | 0,587953 |
| Haberman, 19 | 0,651540 | 0,568073 | 0,643207 | 0,607734 |
| PC1, 9 | 0,645231 | 0,636887 | 0,630092 | 0,636887 |
| PC1, 19 | 0,649963 | 0,632817 | 0,625524 | 0,624690 |
| Climate, 9 | 0,667998 | 0,495918 | 0,647225 | 0,634432 |
| Climate, 19 | 0,669421 | 0,627613 | 0,627613 | 0,630257 |

Điều kiện mở rộng đã khóa trước: v8 feedback phải tăng incumbent trung bình dương, cao hơn cả hai đối chứng và không giảm số quyết định được chấp nhận. **Không đạt**, nên không tự chạy cả ma trận hoặc tăng chi phí. Đây là điều kiện sàng lọc của dự án, không phải một định lý hay kiểm định thống kê.

## Vấn đề còn lại đã thấy trong lần chạy

**Ba response đầu của v8 feedback bị từ chối đều vì cấu hình trùng**, không phải sai trường `observation`. Cả ba sửa được ở response kế tiếp sau khi nhận lỗi cụ thể: Haberman prefix 19 trùng lượt 16; PC1 prefix 19 trùng lượt 18; Climate prefix 9 trùng lượt 9. Không thể nói đã giảm tỷ lệ trùng — trong probe này v7 không trùng, v8 trùng 3/6 lần đầu.

Các observation của 12 quyết định v8 được chấp nhận đều khớp dữ kiện. Nhưng đó là thành công về ràng buộc sự kiện, không chứng minh giả thuyết ML hữu ích:

- PC1 prefix 19: v8 đề xuất giảm L2 từ 10 xuống 0,1 và đổi learning rate, với giả thuyết giúp minority recall dù train–CV gap lớn. Kết quả 0,625524, thấp hơn incumbent 0,649963. Chưa có controlled comparison để quy tác động cho riêng L2.
- Climate prefix 19: v8 tăng SVC C lên 50, điểm 0,627613 so với incumbent 0,669421. Hiểu đúng chiều regularization vẫn không bảo đảm ngoại suy theo chiều đó có lợi.
- Haberman prefix 9: tăng riêng số cây ExtraTrees cho điểm 0,632637, khá hơn đề xuất v7 nhưng chưa hơn incumbent 0,640968. Không nên đánh đồng “ít tệ hơn đối chứng tại một bước” với cải thiện kết quả cuối.

Đếm thêm từ 63 phiên cũ cho thấy cấu hình thắng theo trung bình chín fold của feedback có thứ hạng trung bình **3,96** khi xét riêng từng lần chia ba fold, so với **3,37** của không feedback. Đây là mô tả dao động thứ hạng trong chính tập cấu hình từng phiên; không phải kiểm định, không chứng minh nhân quả hoặc cho phép đổi quy tắc chọn để tối ưu lại điểm đã xem.

## Chi phí

| Phạm vi | Response | USD theo usage | USD tính vào ngân sách | Trần chia sẻ giữa các nhánh |
|---|---:|---:|---:|---:|
| Haberman | 7 | 0,01982615 | 0,02218775 | 0,089 |
| PC1 | 7 | 0,02000165 | 0,02236325 | 0,104 |
| Climate | 7 | 0,01887225 | 0,02031225 | 0,104 |
| **Tổng** | **21** | **0,05870005** | **0,06486325** | **0,297** |

Mỗi trần áp chung cho cả ba nhánh và hai prefix của dataset tương ứng. Không có request chưa rõ usage hoặc vượt ước lượng. Tiền tính vào ngân sách không trừ giảm giá cached input; usage có tính khoản giảm giá này. Số liệu tính theo usage và bảng giá đã khóa, chưa đối soát hóa đơn; không tính chi phí CPU.

## Kiểm tra và đầu ra

- **22/22 unit test** đạt: `tests.test_planning_v8`, `tests.test_feedback_v8_probe`, `tests.test_planning_v7`, `tests.test_budget_v2`. Bao gồm không rò rỉ metric, chặn observation sai, precision/recall, resume response không gọi lại, chặn request chưa xác định và dừng theo trần.
- Replay sau chạy xác nhận **18/18 quyết định**, **3/3 response bị từ chối**, **21/21 receipt**, checksum **68 file nguồn và 3 state đầu vào**. Dựng lại metric từ các fold; kết quả tổng hợp giữ nguyên.
- [Kết quả máy đọc được](../artifacts/feedback_v8_probe/results.json), [kiểm chứng](../artifacts/feedback_v8_probe/verification.json), [contract](../artifacts/feedback_v8_probe/contract.json).
- [Protocol](../docs/FEEDBACK_V8_DIAGNOSTIC.md), [mã v8](../scripts/planning_v8/decision.py), [bộ chạy](../scripts/run_feedback_v8_probe.py), [bộ replay](../scripts/verify_feedback_v8_probe.py).
- [Kiểm tra baseline](../artifacts/quality_diagnosis_v1/baseline_integration_audit.json), [dao động thứ hạng](../artifacts/quality_diagnosis_v1/search_rank_stability.json).

## Căn cứ và phạm vi tự thiết kế

Tham khảo [OpenAI — Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) về đánh giá theo nhiệm vụ, khai thác log và kiểm tra từng bước. Tham khảo định nghĩa tham số trong [LogisticRegression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html), [HistGradientBoostingClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html), và giao diện [Optuna 4.9 TPESampler](https://optuna.readthedocs.io/en/v4.9.0/reference/samplers/generated/optuna.samplers.TPESampler.html).

Cấu trúc context v8, sáu trạng thái và điều kiện mở rộng là thiết kế của dự án. Không có nguồn nào bảo đảm những sửa đổi này sẽ làm Agent thắng baseline.

## Hạn chế và bước tiếp theo

Chưa thay bản chính. Probe chỉ đo một bước tại các trạng thái đã được xem trong phát triển; bước khám phá có thể hữu ích về sau dù điểm tức thời thấp. Chưa đo chất lượng cả quỹ đạo v8 hoặc xác nhận trên dataset mới; chưa chấm văn bản reasoning toàn bộ bằng người chấm độc lập.

Bước sửa cần tập trung hơn vào **cách hình thành thay đổi cấu hình**, vì chỉ bổ sung giải thích và sự kiện rõ ràng chưa tạo cải thiện incumbent:

1. Dựng quyết định thành “tham chiếu cấu hình nào → thay trường nào → kiểm tra giả thuyết gì”; Python hiển thị chênh lệch thực tế và loại thay đổi không hiệu dụng. Vẫn cho phép đổi họ model; không thu hẹp toàn bộ hệ thống thành chỉ tinh chỉnh incumbent.
2. Kiểm tra xem trong các lân cận được phép có cấu hình cải thiện thực sự không bằng một tập so sánh CPU khóa trước. Không tiếp tục yêu cầu LLM tìm cải thiện nếu bộ kiểm tra chưa cho thấy còn khả năng cải thiện tại những trạng thái đó.
3. Chỉ sau đó thử tác dụng feedback trong quyết định lựa chọn những thay đổi này. Không mặc định quay lại menu v6 là đủ: v6 trước đây đã hết lỗi đầu ra nhưng chưa chứng minh lợi ích feedback.

Các bước trên chưa triển khai trong báo cáo này. Giữ đầy đủ kết quả không đạt, không chạy lại để thay số.
