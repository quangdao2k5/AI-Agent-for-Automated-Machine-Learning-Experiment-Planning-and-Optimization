# Kiểm chứng chất lượng và tác dụng feedback trên dữ liệu mới

Ngày chuẩn bị: 17/11/2026. **Hoàn tất đánh giá ngày 18/11/2026:** 63 phiên theo điều kiện dừng đã khóa, 72/72 test hợp lệ; có feedback 0,642065, không feedback 0,652790. 13/18 phiên có feedback dừng sớm, không phải tất cả phiên đều đạt 24 lượt. [Bảng kết quả, lỗi và bản sửa offline](../reports/044-independent-feedback-benchmark-results.md). Các phần dưới lưu thiết kế đã áp dụng; benchmark cũ giữ nguyên.

## Câu hỏi cần trả lời

Agent có feedback có cải thiện macro-F1 test so với cùng Agent không nhận feedback không? Agent có tốt hơn LR khởi tạo, Random Search và baseline theo luật không? TPE là đối chứng mạnh; không bắt buộc Agent thắng TPE để công nhận một phần kết quả có ích.

## Quy mô đã khóa trước khi xem kết quả

| Dữ liệu mới | Mẫu / biến dùng | Mục đích đa dạng hóa | Trần mỗi phiên LLM | Số phiên LLM | Tổng hạn mức |
|---|---:|---|---:|---:|---:|
| Haberman, OpenML 43 | 306 / 3 | Y tế, ít đặc trưng, dữ liệu nhỏ | 0,089 USD | 12 | 1,068 USD |
| PC1, OpenML 1068 | 1.109 / 21 | Lỗi phần mềm, lớp thiểu số ít | 0,104 USD | 12 | 1,248 USD |
| Climate crashes, OpenML 1467 | 540 / 18 | Mô phỏng khoa học, lớp thiểu số ít | 0,104 USD | 12 | 1,248 USD |
| **Tổng** | | | | **36** | **3,564 USD** |

Mỗi dataset có 3 seed chia dữ liệu: 42, 137, 2026. Mỗi seed có 2 lần chạy độc lập cho từng nhánh có/không feedback: 3 × 3 × 2 × 2 = 36 phiên. Lần lặp API không phải seed xác định của nhà cung cấp; dùng để quan sát dao động giữa các lần chạy.

Random Search, TPE và theo luật chạy mỗi phương pháp trên cùng 9 cặp dataset/seed: thêm 27 phiên CPU. Tổng là **63 phiên tìm kiếm**, cộng 9 kết quả LR khởi tạo dùng chung. LR vẫn tính vào 24 lượt của từng phiên, không phải thêm một lượt miễn phí vào ngân sách tìm kiếm.

Số lượng 3 dataset, 3 seed, 2 lần lặp là thiết kế của dự án để kiểm tra nhiều miền dữ liệu, ảnh hưởng cách chia và dao động LLM. Đây không phải ngưỡng cỡ mẫu do một bài báo bảo đảm. Ba dataset chưa đủ để khẳng định ưu thế trên mọi bài toán; các seed có tập dữ liệu chồng lấn nên không tính thành 18 dataset độc lập.

## Những gì giữ giống nhau trong hai nhánh

- GPT-5 mini snapshot 2025-08-07, reasoning effort low; cùng prompt, schema, registry 8 model, validator, trần USD và tối đa 24 thí nghiệm ML.
- Cùng LR khởi tạo, tập development/test, CV và seed ML. Cùng quy tắc khám phá đủ các nhóm model trước khi quay lại tinh chỉnh; cùng kiểm tra cấu hình tương đương.
- Cùng nhận metadata development, cấu hình đã thử và kế hoạch trước của chính phiên đó. Chỉ nhánh có feedback nhận trạng thái/metric/CV của thí nghiệm trước. Nhánh không feedback không nhận incumbent, điểm hoặc chẩn đoán suy từ điểm.
- Cùng chọn shortlist tối đa 3 cấu hình: incumbent, LR khởi tạo, cấu hình tốt nhất thuộc một họ model khác; bù theo CV nếu cần. Chọn cuối bằng trung bình hai lần CV development mới, seed 731 và 991. Mọi phương pháp đều được thêm tối đa 6 thí nghiệm CV này và phải báo cáo riêng phần CPU tăng thêm.

Đối chứng này đo **tác dụng của việc cung cấp feedback trong cùng cơ chế Agent**. Số lời gọi thực tế có thể khác vì chi phí context, lỗi đầu ra hoặc chạm trần. Vì vậy báo cáo cả số lượt và quỹ đạo CV theo lượt để giải thích tác động, không quy mọi chênh lệch điểm cuối thành chất lượng lập luận.

## Dữ liệu và chống rò rỉ

Snapshot gốc và metadata lấy từ OpenML: [Haberman](https://www.openml.org/d/43), [PC1](https://www.openml.org/d/1068), [Climate](https://www.openml.org/d/1467). Đã đối chiếu MD5 với metadata, lưu SHA-256 để khóa nội dung.

Mô tả Haberman ghi năm phẫu thuật là số (năm trừ 1900), dù ARFF khai báo nominal: chuyển đúng cột này sang số, không tự biến mọi categorical thành số. Mô tả Climate chỉ định V1/V2 là ID nghiên cứu/lần chạy: loại hai cột, giữ V3–V20. Các quyết định này dựa vào mô tả nguồn, trước khi đo baseline. Không dùng điểm công bố ở các nguồn này làm target; đợt này đánh giá Maximize, không tạo target mới.

Chia development/test khoảng 80/20 bằng StratifiedGroupKFold; các hàng trùng toàn bộ đặc trưng nằm cùng nhóm, không đi qua hai phía. CV tìm kiếm và hai bộ CV xác nhận chỉ dùng development. Climate đánh giá mô phỏng mới trong cùng hỗn hợp nghiên cứu, không phải dự đoán một ensemble hoàn toàn chưa từng thấy.

Khóa toàn bộ cấu hình cuối của **63 phiên** trước khi tính bất kỳ điểm test nào. Không loại dataset, seed hoặc phiên thất bại vì kết quả thấp. Nếu đổi thuật toán sau khi xem test, phải ghi là nghiên cứu tiếp theo, không thay bảng của phiên bản này.

## Cách báo cáo và điều kiện kết luận

Chỉ số chính: chênh lệch macro-F1 test giữa hai nhánh. Tính trung bình 2 lần lặp trong mỗi seed, rồi trung bình 3 seed trong từng dataset; tổng hợp với trọng số bằng nhau cho ba dataset. Kèm từng kết quả, số thắng/hòa/thua và độ dao động; không chỉ đưa một trung bình đẹp.

Đối chiếu LR/Random/theo luật/TPE trên cùng seed và cùng cách chọn cuối. Bổ sung quỹ đạo CV, số model đã thử, lỗi cấu hình/evidence, số lượt thành công, số phiên chạm trần và chi phí theo usage. Chấm giải thích có bám bằng chứng và cập nhật kế hoạch hợp lý bằng mẫu cố định ở cả hai nhánh; nhánh không feedback không bị phạt chỉ vì không được cấp metric. Điểm rubric không bù cho việc chất lượng ML kém. Văn bản giải thích không chứng minh trực tiếp cơ chế suy luận bên trong LLM.

Nếu một nhánh lỗi hoặc chạm trần, vẫn giữ phiên và đánh giá cấu hình cuối hợp lệ còn lại, kể cả LR. Nếu không có cấu hình hợp lệ, báo thất bại; không im lặng bỏ cặp khỏi trung bình. Không kết luận có lợi ích feedback nếu chỉ một dataset hoặc một lần lặp tốt lên.

## Chi phí và thứ tự thực hiện

3,564 USD = 12 × 0,089 + 24 × 0,104, lấy từ policy v2 đang áp dụng. Không cộng khoản dự phòng giả định vào trần nhóm. Đây là tổng hạn mức tính vào ngân sách của 36 phiên; chi phí theo usage được ghi riêng. Chạy theo giai đoạn: cặp đầu kiểm tra kỹ thuật (nằm trong 36 phiên), sau đó hoàn tất phần còn lại. Không mở rộng vì thích kết quả của cặp đầu, không loại cặp đầu nếu hợp lệ.

Đợt cũ đã ghi 4,71180360 USD. Đợt mới có ledger riêng; người dùng đã xác nhận chạy ma trận trong trần của từng case; không tăng hạn mức 5 USD của đợt cũ. Đã khóa nguồn runner, kiểm thử resume/validator và kiểm tra đơn giá trước API. Kết thúc đợt: 735 response, chi phí usage 1,87795280 USD, chi phí tính vào ngân sách 1,92198800 USD; không phiên nào vượt trần. [Kiểm chứng và ledger](../artifacts/matched_feedback_v1/verification.json).

Đầu ra hiện có: [ma trận](../artifacts/matched_feedback_v1/matrix.json), [dữ liệu gốc](../artifacts/matched_feedback_v1/sources/), [9 LR development](../artifacts/matched_feedback_v1/initial/), [bộ dựng và kiểm tra quyết định](../scripts/matched_v1/decision.py).

Đơn giá đã kiểm tra ngày 17/11/2026 theo [OpenAI Pricing](https://developers.openai.com/api/docs/pricing): GPT-5 mini input 0,25; cached input 0,025; output 2,00 USD/triệu token. Đây là giá niêm yết để quy đổi usage, chưa phải đối soát hóa đơn nhà cung cấp.

Các phiên sau cặp đầu có thể chạy đồng thời theo các case riêng. Mỗi phiên chỉ thuộc một ledger; tổng hạn mức các phần đúng bằng 3,564 USD. Không tăng số phiên, không đổi trần hoặc thuật toán. Mẫu xem xét giải thích khóa ở seed 42, lần lặp 1, lượt 9 và 13 của cả hai nhánh trên cả ba dataset (12 vị trí); thiếu lượt phải báo thiếu, không thay bằng mẫu đẹp hơn. Đánh giá theo thông tin từng nhánh thực sự được cấp.
