# 052 — Kết quả LLM chọn action có cấu trúc

**Ngày:** 2026-11-21  
**Liên quan roadmap:** lựa chọn hành động sau kiểm tra khả năng cải thiện 051  
**Trạng thái:** hoàn tất bản v9 và probe 24 quyết định; **chưa đạt điều kiện mở rộng benchmark cả phiên**.

## Kết quả chính

Đã chuyển từ việc LLM viết toàn bộ config sang chọn một action có tham chiếu và thay đổi cụ thể. **24/24 quyết định hợp lệ ngay lần đầu, 24/24 cấu hình ML thành công**, không gọi lại để sửa đầu ra.

Feedback đã chọn được một số action cải thiện thật, nhưng **mức cải thiện trung bình vẫn thấp hơn nhánh không feedback**. Không thay bảng benchmark chính hoặc tuyên bố đã chứng minh tác dụng feedback.

| Chỉ số | Có feedback | Không feedback |
|---|---:|---:|
| Quyết định hợp lệ response đầu | 12/12 | 12/12 |
| Cấu hình ML thành công | 12/12 | 12/12 |
| Quyết định vượt incumbent | **3/12** | 2/12 |
| Mức tăng incumbent trung bình | **0,000136** | **0,000474** |
| Điểm giữ lại trung bình: max(incumbent, đề xuất) | 0,654323 | 0,654660 |
| CV trung bình của cấu hình vừa đề xuất | 0,631618 | 0,623041 |

Điểm đề xuất trung bình cao hơn không đủ để kết luận tốt hơn: nếu cấu hình mới vẫn dưới incumbent thì nó chưa cải thiện kết quả được giữ lại. So theo mức tăng incumbent trên 12 cặp cùng trạng thái/lần lặp, feedback **thắng 1, hòa 9, thua 2**. Chênh lệch rất nhỏ và bộ thử nhỏ; chưa có kết luận về ý nghĩa thống kê.

## Công việc và quyết định

### 1. Action được dựng và kiểm chứng bằng Python

- LLM trả `action_id`, lý do/giả thuyết/kế hoạch, `observation` và ID bằng chứng. Python dựng config từ action đã tạo sẵn, kiểm tra registry, cấu hình tương đương và gắn đúng diff thực thi.
- Action từ lịch sử có `reference_id` và danh sách trường trước/sau; action template mang cấu hình mặc định của một họ model. Không cho LLM chọn ID này rồi thực thi một config khác.
- Tích hợp nhận diện số v2: `C=10` và `C=10.0` là cùng giá trị liên tục, không coi là hành động mới; không làm tròn các giá trị thực sự khác nhau.
- Giữ quyền đổi họ model. Phần văn bản giải thích vẫn ghi `free_text_verified=False`: action đúng không bảo đảm giả thuyết ML đúng.

### 2. Hai nhánh nhận cùng pool, không dựa vào điểm witness để lọc

Pool được tạo từ **tất cả cấu hình trong prefix**, không chỉ incumbent; dùng thông tin cấu hình và metadata, không dùng metric hoặc trạng thái thành công/thất bại để chọn mốc/xếp hạng. Thử thay một trường và thêm template mặc định các họ khác theo quy tắc đã khóa.

Pool của sáu trạng thái có 102, 211, 102, 215, 99 và 171 action. Cả bốn cấu hình witness cải thiện của báo cáo 051 đều hiện diện, nhưng **điểm của những action đó không được gửi cho LLM**.

Kiểm thử và replay xác nhận: thay toàn bộ metric/trạng thái lịch sử không làm đổi pool hoặc đầu vào nhánh mù. Hai nhánh có cùng schema, prompt nền và danh sách action. Nhánh feedback được thêm kết quả đo/chẩn đoán; nhánh mù không nhận chúng.

### 3. Chạy đủ ma trận đã khóa

Sáu trạng thái Haberman/PC1/Climate, seed 42, prefix 9 và 19; hai nhánh × hai lần lặp = **24 quyết định**. Giữ cả hai trạng thái chưa tìm được witness cải thiện, không chọn riêng case thuận lợi. Dùng GPT-5 mini, cùng chín fold tìm kiếm; tối đa hai response mỗi quyết định nhưng thực tế đều chỉ cần một.

Không truyền các đoạn kế hoạch cũ vào hai nhánh. Thứ tự gọi được đổi giữa các trạng thái/lần lặp. Cache CPU chỉ dùng lại khi khớp cấu hình, dataset/seed và folds, có checksum nguồn.

## Kết quả cụ thể

Mức tăng incumbent trung bình hai lần lặp tại từng trạng thái:

| Trạng thái | Có feedback | Không feedback |
|---|---:|---:|
| Haberman, prefix 9 | 0 | 0 |
| Haberman, prefix 19 | +0,000339 | **+0,002841** |
| PC1, prefix 9 | 0 | 0 |
| PC1, prefix 19 | **+0,000477** | 0 |
| Climate, prefix 9 | 0 | 0 |
| Climate, prefix 19 | 0 | 0 |

**Có một lựa chọn đúng witness:** PC1 prefix 19/lần lặp 1, feedback chọn đổi HGB `max_leaf_nodes: 31 → 15`, đạt **0,650917**, cao hơn incumbent 0,649963. Đây là action đã được CPU xác nhận ở 051; model không được xem điểm mới này trước khi chọn. Lần lặp 2 chọn action khác và không cải thiện, nên chưa ổn định.

**Haberman prefix 19:** feedback ở cả hai lần tăng HGB L2 từ 0,1 lên 1, đạt 0,651879, chỉ tăng 0,000339. Nhánh mù ở cả hai lần chọn LR `class_weight: None → balanced`, đạt 0,654381, tăng 0,002841 — lớn hơn.

**Haberman prefix 9:** feedback vẫn chọn tăng số cây ExtraTrees 200 → 400, đạt 0,632637, thấp hơn incumbent 0,640968. Trong cùng pool có action đổi `min_samples_leaf: 2 → 20` đạt 0,661602, nhưng model không chọn. Vậy lỗi trước đó không chỉ do không biết viết đúng cấu hình hoặc pool thiếu phương án tốt.

**Climate:** feedback chọn giảm SVC `gamma: 0,01 → 0,001` ở cả hai prefix, với giả thuyết giảm overfitting. Điểm lần lượt 0,612008 và 0,620324, thấp hơn incumbent. Đây là giả thuyết không thành công trong phép thử, không tự động chứng minh mọi suy luận về regularization là sai.

## Vấn đề được làm rõ hơn

Nhánh feedback chọn action tham chiếu **incumbent trong cả 12/12 quyết định**; nhánh mù không có lựa chọn tham chiếu đúng incumbent trong 12 quyết định này. Pool không ép phải chọn incumbent và có các họ/model khác.

Đây là dấu hiệu đáng kiểm tra về việc quá tập trung tinh chỉnh cấu hình tốt nhất đã thấy, thay vì so sánh những hướng còn chưa được thử đủ. Chưa phải bằng chứng nhân quả hoặc lý do để cấm tinh chỉnh incumbent: một số lựa chọn trong nhóm này vẫn tạo cải thiện. Không kết luận chỉ cần đảo thứ tự pool hoặc thêm một câu prompt sẽ giải quyết được.

Đã khắc phục rào cản biểu diễn/validation trong probe, nhưng **lựa chọn thay đổi nào đáng thử vẫn là phần yếu**. Không dùng tỷ lệ hợp lệ 100% để thay cho chỉ số chất lượng tối ưu.

## Kiểm tra và bằng chứng

| Dataset — chia sẻ giữa hai prefix, hai nhánh và hai lần lặp | USD usage | USD tính vào ngân sách | Trần |
|---|---:|---:|---:|
| Haberman | 0,02120520 | 0,03073800 | 0,089 |
| PC1 | 0,02308300 | 0,03273100 | 0,104 |
| Climate | 0,02159710 | 0,03032350 | 0,104 |
| **Tổng** | **0,06588530** | **0,09379250** | **0,297** |

Có 24 response, không request chưa rõ usage, không vượt trần và không dừng ngân sách. Usage có giảm giá cached input; số tính vào ngân sách không trừ giảm giá này. Đây là số tính từ usage/bảng giá đã khóa, chưa đối soát hóa đơn; không tính quy đổi chi phí CPU.

- **18 kiểm thử đạt:** 6 kiểm thử policy v9, 3 kiểm thử resume/ngân sách của bộ chạy và 9 kiểm thử guard ngân sách. Kiểm tra pool độc lập metric, action hợp lệ/duy nhất, compile đúng config, reference bắt buộc, không gọi lại response đã lưu hoặc request chưa rõ kết quả.
- Replay xác nhận **24/24 quyết định và receipt**, các config/diff, metric chín fold và checksum **73 file nguồn**. Kiểm tra độc lập metric trên **6/6 trạng thái**.
- Đo 51 khối ba fold khác nhau cho các cấu hình đã chọn: 36 khối dùng lại, 15 khối mới. Hai lần chọn cùng cấu hình dùng lại cùng phép đo, không giả định tạo thêm bằng chứng ML độc lập.

## Đầu ra

- [Kết quả](../artifacts/feedback_v9_probe/results.json), [phân tích ghép cặp và tham chiếu incumbent](../artifacts/feedback_v9_probe/analysis.json), [replay](../artifacts/feedback_v9_probe/verification.json).
- [Contract](../artifacts/feedback_v9_probe/contract.json), [kiểm tra bốn witness đều có trong pool](../artifacts/feedback_v9_probe/witness_availability.json).
- [Protocol](../docs/FEEDBACK_V9_DIAGNOSTIC.md), [policy v9](../scripts/planning_v9/decision.py), [bộ chạy](../scripts/run_feedback_v9_probe.py), [bộ kiểm chứng](../scripts/verify_feedback_v9_probe.py).

## Hạn chế và việc chưa làm

Đây là development probe tại các trạng thái cố định, không phải sáu phiên tối ưu mới. Chuỗi cấu hình nguồn do v7 có feedback tạo ra; nhánh mù được thấy chuỗi đó nhưng không thấy metric. Phép thử đo lợi ích thêm của metric **tại cùng trạng thái**, chưa tách tác dụng feedback trên cả quỹ đạo tự chạy. Hai lần lặp không tạo thêm dataset độc lập.

Thiết kế v9/pool/điều kiện mở rộng là của dự án; chưa có bảo đảm từ tài liệu nguồn rằng chọn action thay vì viết config sẽ tăng F1. So với v8 còn thay đổi cách biểu diễn và số lần lặp, nên không trừ trực tiếp trung bình hai probe để tuyên bố mức cải thiện nhân quả.

**Không đạt điều kiện mở rộng đã khóa** vì mức tăng incumbent của feedback thấp hơn nhánh mù. Giữ v9 ở nhánh thử nghiệm, không chạy lại để lấy điểm đẹp hoặc thay bảng benchmark chính.

## Bước tiếp theo

Bước cần kiểm tra tiếp là **quyết định chọn mốc và hướng thử**, thay vì tiếp tục sửa schema: so sánh việc chỉ bám incumbent với lập kế hoạch đối chiếu giữa tinh chỉnh và một hướng khác có căn cứ. Phải giữ cùng pool, model, số cấu hình ML và trần cho các nhánh; không ép chọn riêng action đã biết thắng từ 051. Chỉ sau khi có lợi ích ổn định trên development mới khóa phiên bản để đánh giá cả quỹ đạo và dữ liệu chưa dùng sửa.
