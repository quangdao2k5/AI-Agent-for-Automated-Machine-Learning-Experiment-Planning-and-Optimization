# Kết quả benchmark và minh chứng reasoning

> **Lưu ý 16/11/2026:** các kết quả trên trang này dùng trần v1. Bộ trần v2 đã chốt trong [báo cáo 036](../reports/036-expanded-budget-confirmation.md); chưa chạy lại benchmark hệ thống này dưới v2. Phần chọn LLM đã được đối chiếu lại trong [benchmark chọn model](LLM_SELECTION_BENCHMARK.md); điều đó không xác nhận lại các test score hệ thống bên dưới.

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

[Báo cáo đầy đủ từ phân nhóm, căn cứ nghiên cứu và xác định trần đến benchmark](../reports/031-end-to-end-budget-and-benchmark.md).

Ngày tổng hợp: 15/11/2026. Đã hoàn tất đánh giá 45 cấu hình cuối: ba dataset × ba seed × năm phương pháp. LLM là GPT-5 mini low đã chọn ở bước trước; tối đa 24 kết quả ML/phiên, cùng LR khởi tạo, cùng split và không gian tám model. Cấu hình cuối chọn bằng CV; test giữ riêng đến cuối.

## 1. Kết quả thực tế

Macro-F1 test trung bình trên ba seed (cao hơn tốt hơn):

| Phương pháp | KC2 | Blood Transfusion | QSAR |
| --- | ---: | ---: | ---: |
| Random Search | 0,644529 | 0,610456 | 0,846874 |
| Optuna TPE | **0,698302** | 0,619320 | 0,835801 |
| Theo luật | 0,663978 | 0,590957 | **0,859808** |
| Agent có feedback | 0,691827 | 0,571557 | 0,843593 |
| LLM không feedback | 0,678844 | **0,629642** | 0,839252 |

Agent có feedback hơn TPE trung bình 0,006499 trên CV nhưng thấp hơn 0,015482 trên test; thắng/hòa/thua test là 2/1/6. So với bản không feedback, chênh lệch test là −0,013587 (3/1/5). Chưa chứng minh Agent hay feedback giúp kết quả test tốt hơn. Khi loại các cặp gián đoạn hạ tầng, chênh lệch test vẫn âm: −0,011047 với TPE và −0,016027 với bản không feedback.

[Bảng đầy đủ: độ lệch chuẩn, từng phiên, CV/test và liên kết log](../artifacts/main_benchmark_v1/RESULTS.md).

## 2. Show quá trình Agent sử dụng feedback

Ví dụ Blood Transfusion, seed 42:

| Bước | Giả thuyết / cập nhật | Kết quả CV |
| --- | --- | ---: |
| Lượt 4 | Tiếp tục giảm C xuống 0,01, kỳ vọng regularization mạnh hơn sẽ cải thiện | 0,615492; thấp hơn incumbent 0,639016 |
| Lượt 5 | Nhận feedback không cải thiện, đổi sang C=0,2 | 0,639567; vượt incumbent một lượng nhỏ |

Đây là minh chứng có liên kết **quyết định trước train → đo kết quả → quyết định tiếp theo**, không phải lời giải thích viết lại sau khi biết kết quả. Có thể mở [quyết định và kết quả nguyên văn](../artifacts/main_benchmark_v1/presentation_evidence.json). Ví dụ được chọn sau chạy để minh họa; không thay cho thống kê toàn bộ mẫu.

Cũng cần show lỗi: ở seed 2026, lượt 4, Agent tăng C lên 10 nhưng giải thích là tăng regularization — sai chiều ý nghĩa C của Logistic Regression. CV vẫn tăng từ 0,631292 lên 0,634150. **Điểm số tăng không chứng minh reasoning đúng; schema hợp lệ cũng không bảo đảm kiến thức ML đúng.** Ví dụ này nằm trong cùng file minh chứng.

## 3. Kiểm chứng được những gì?

[Audit toàn bộ](../artifacts/main_benchmark_v1/verification.json) xác nhận 45 kết quả test, 353 lượt ML do LLM đề xuất đã thực thi, 682 claim có cấu trúc khớp lịch sử, 165 request không feedback đúng giới hạn thông tin và toàn bộ phiên trong trần tiền. Ba output sai nhãn hành động so với cấu hình bị chặn trước train. Các kiểm tra này không xác nhận mọi câu giải thích tự do là đúng.

[Rà soát 64 mẫu reasoning cố định](../artifacts/main_benchmark_v1/REASONING_REVIEW.md): Agent có feedback đạt 1,846/2 về cập nhật kế hoạch trên 26 mẫu áp dụng, nhưng giả thuyết ML chỉ 1,457/2. Đây là trợ lý AI đọc và chấm khi đã thấy outcome, **chưa có người chấm độc lập**, không phải phép đo suy nghĩ nội tại của LLM.

## 4. Chi phí và giới hạn cần nói rõ

- Benchmark mới: 1,11838025 USD theo usage; tính vào ngân sách 1,25672825 USD. Cả đợt nghiên cứu: **3,59981980/5 USD**, còn 1,40018020 USD. Đây là quy đổi theo giá khóa, chưa đối soát hóa đơn; không bao gồm định giá CPU.
- Có ba phiên gián đoạn hạ tầng và ba phiên Agent dừng vì không đủ dự phòng cho request tiếp theo. Vẫn giữ cấu hình tốt nhất của các phiên này trong kết quả, không chỉ lấy các phiên đủ 24 lượt.
- TPE đã sửa cách xử lý đề xuất trùng trước khi mở test; toàn bộ chín phiên TPE chính dùng cùng bản sửa, không chọn bản nào điểm cao hơn. [Biên bản](MAIN_BENCHMARK_AMENDMENT_02.md).
- Chỉ ba dataset, mỗi dataset ba split; CV đã được dùng ở bước hiệu chỉnh ngân sách. Benchmark này là yêu cầu maximize, không đại diện kết quả của cả sáu nhóm ngân sách. Ablation thay cả gói feedback/prompt/schema nên chưa tách riêng tác động nhân quả của từng thành phần.

**Kết luận trình bày:** hệ thống đã tạo được quá trình quyết định có thể truy vết và kiểm tra, có minh chứng cập nhật kế hoạch và có khả năng phát hiện lỗi lập luận qua đối chiếu. Kết quả hiện tại không chứng minh ưu thế về test score hoặc tính mới của việc hiển thị reasoning so với mọi Agent đã có.
