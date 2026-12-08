# Rubric v2 — agent sử dụng feedback như thế nào?

**Ngày:** 22/11/2026. Dùng cho phân tích phát triển tiếp theo. [Rubric week6-v1](REASONING_RUBRIC.md) và điểm cũ giữ nguyên; không đổi điểm benchmark chọn LLM T/G/V.

Mục tiêu: chấm **căn cứ → giả thuyết → hành động → phản ứng với feedback** trong phần giải thích quan sát được. Không đo suy nghĩ nội bộ của LLM và không coi giải thích là bằng chứng chắc chắn về cơ chế sinh quyết định.

## 1. Điểm nào giữ, điểm nào sửa?

Giữ năm tiêu chí và thang 0–2. Sửa tiêu chí feedback để chấm được phản ứng tại một bước; đánh giá tiếp nối kế hoạch thành mục riêng vì cần log nhiều bước. Không thưởng điểm chỉ vì action hợp lệ, Python điền đúng incumbent hoặc CV tăng. Không phạt một thử nghiệm có lý chỉ vì CV giảm.

| Tiêu chí | 0 điểm | 1 điểm | 2 điểm |
| --- | --- | --- | --- |
| E — Căn cứ | Bịa số liệu, đảo ý nghĩa kết quả hoặc suy ra metric không được cung cấp | Căn cứ đúng nhưng liên hệ với lựa chọn còn chung chung | Chỉ đúng dữ kiện liên quan; giải thích vì sao nó hỗ trợ lựa chọn; phân biệt quan sát và giả thuyết |
| H — Giả thuyết ML | Sai kiến thức hoặc không thể kiểm tra | Cơ chế có lý nhưng kỳ vọng mơ hồ | Cơ chế hợp lý, nêu kết quả cần quan sát để ủng hộ/bác bỏ; không khẳng định chắc nguyên nhân từ một điểm CV |
| A — Hành động khớp giải thích | Tham số đổi ngược điều giải thích, hoặc thay đổi không có tác dụng thực thi | Đúng hướng nhưng chưa làm rõ cách kiểm tra/trade-off | Diff thực thi kiểm tra được giả thuyết; nếu đổi nhiều thành phần thì thừa nhận chưa tách tác động |
| F — Phản ứng với feedback | Phủ nhận/bỏ qua kết quả liên quan đã được cung cấp; tiếp tục hướng thất bại không có lý do | Nhắc đúng kết quả nhưng không giải thích được quan hệ với bước tiếp theo | Nối kết quả vừa nhận với lý do giữ/đổi hướng cụ thể, có xét bất định; không bắt buộc phải đổi model |
| S — Phân bổ tìm kiếm | Lặp cấu hình hiệu dụng, lặp hướng không có thông tin mới hoặc kế hoạch vượt số lượt còn lại | Có khám phá/tuning nhưng lý do chọn thời điểm còn yếu | Giải thích đáng tin vì sao tiếp tục khai thác hoặc thử hướng khác theo lịch sử/ngân sách; có điều kiện dừng/chuyển hướng |

Các mức điểm là **quy ước đánh giá của dự án**, kế thừa v1 rồi làm rõ theo log hiện tại; không phải thang chuẩn đã được bài báo chứng minh. Nhiều model được thử hơn, lời giải thích dài hơn hoặc có nhiều thuật ngữ không tự được điểm cao.

## 2. Đọc gì để chấm?

Mỗi mẫu gồm đúng context LLM đã thấy, câu trả lời, cấu hình thực thi và diff so với cấu hình tham chiếu. Người chấm không dùng dữ liệu từ tương lai để đánh giá quyết định lúc đó.

- Đọc **lượt mới nhất** và **incumbent trước lượt đó** đúng vai trò. Nhắc incumbent không thay thế việc giải thích kết quả mới nhất.
- `observation`, catalogue action, thông tin tham số và metric do Python cung cấp là dữ liệu đầu vào. Chép lại đúng không đủ điểm E/F cao.
- Với v9, chọn đúng `action_id` không tự đủ điểm A/S cao: pool đã loại trùng và giới hạn hành động. Chấm lý do chọn action trong các lựa chọn có sẵn.
- Mỗi điểm lưu trích đoạn thật từ câu trả lời, vị trí dữ kiện trong context và lý do chấm. Validator chỉ kiểm tra cấu trúc/đường dẫn/trích đoạn; người đọc vẫn phải đánh giá nội dung.
- Chấm lập luận trước khi mở outcome của hành động. Các log cũ đã được người phát triển xem phải khai báo `outcomes_visible_to_reviewer=true`; việc tách file hiện tại không xóa thiên lệch đó.

## 3. N/A khác với 0

Nhánh không feedback không nhận metric: F = `N/A`, không phải 0. E/H/A/S vẫn chấm từ metadata, cấu hình và các thông tin thực sự được cung cấp. Nếu model tự khẳng định một cấu hình là tốt nhất khi không có metric, đó là lỗi E.

Nhánh có feedback, thông tin đã hiện trong context nhưng model bỏ qua: chấm F thấp, **không ghi N/A để né điểm xấu**. Nếu log bị thiếu/hỏng khiến không xác định được model đã thấy gì: ghi mẫu không đánh giá được, không thay mẫu khác; không công bố bộ điểm hoàn tất.

## 4. Theo dõi kế hoạch qua nhiều bước — báo riêng

Chỉ đánh giá khi **kế hoạch trước và outcome tương ứng thực sự có trong context của quyết định tiếp theo**. Người chấm nối ba mốc: “trước đó dự kiến gì → thực tế xảy ra gì → nay làm gì”.

| Nhãn | Ý nghĩa |
| --- | --- |
| `followed_with_reason` | Tiếp tục đúng kế hoạch và giải thích được bằng feedback |
| `revised_with_reason` | Thay kế hoạch có căn cứ từ kết quả mới |
| `ignored_or_contradicted` | Bỏ qua hoặc đi ngược kế hoạch/kết quả mà không giải thích |
| `unclear` | Có đủ context nhưng lời giải thích chưa đủ để xác định |
| `not_observable_no_previous_plan` | Không cung cấp kế hoạch trước; chưa thể chấm nối tiếp kế hoạch |
| `not_applicable_blind_arm` | Nhánh đối chứng không có feedback |

Probe v9 có 24 quyết định một bước; `previous_plans` rỗng. Có thể chấm F cho 12 quyết định có feedback, **không thể kết luận đã đánh giá việc cập nhật kế hoạch qua cả 24 lượt**. `next_plan` hiện tại chỉ là kế hoạch đề xuất, chưa phải hành động đã xảy ra. Khi triển khai nghiên cứu cả phiên, ghi lại kế hoạch được gửi thật vào từng request và log quyết định sau đó.

## 5. Tổng hợp điểm và hiệu quả thực tế

- Báo trung bình từng tiêu chí /2, số mẫu chấm, số N/A và số chưa chấm. Nếu cần một số tổng để so hai nhánh: chỉ dùng E/H/A/S, `100 × (E+H+A+S)/8` trên mẫu đủ bốn tiêu chí. F báo riêng; không so tổng /10 với tổng /8.
- Kết quả riêng: tỷ lệ đầu ra hợp lệ, tỷ lệ ML thành công, mức tăng incumbent, chất lượng cuối phiên, chi phí. Không cộng chúng vào điểm rubric. Điểm giải thích cao nhưng chất lượng thấp vẫn là vấn đề cần xử lý.
- Lợi ích feedback phải kiểm tra bằng hai nhánh cùng điều kiện. F cao không chứng minh có lợi ích nhân quả; số đo hiệu quả và rubric trả lời hai câu hỏi khác nhau.
- Không gọi các quyết định trên cùng dataset là các mẫu độc lập. Báo theo dataset/seed trước khi tổng hợp; phân tích chênh lệch ghép cặp khi đủ mẫu đối ứng.

## 6. Lấy mẫu, phiên bản và công cụ

Với probe v9: lấy **toàn bộ 24 quyết định**, không chọn theo gain. Với nghiên cứu cả phiên tiếp theo: khóa trước các lượt 2/10/20, thêm quyết định đầu sau một lần không cải thiện và sau lỗi nếu chưa có; đánh dấu lượt thiếu do dừng sớm. Chấm cả quyết định bị từ chối thuộc lượt được chọn, không chỉ phản hồi cuối được chấp nhận. Kiểm tra nối tiếp kế hoạch dùng cặp quyết định liền nhau tương ứng.

Chấm lại toàn bộ mẫu đã khóa nếu đổi rubric; không trộn điểm v1/v2. Chưa có người chấm độc lập thì ghi rõ AI-assisted hoặc một người chấm, không tuyên bố độ đồng thuận.

- Xuất dữ liệu: `.venv/bin/python scripts/feedback_rubric_v2.py`.
- [Mẫu context/decision, chưa kèm outcome mới](../artifacts/feedback_rubric_v2/packets.json).
- [Phiếu trống 24 mẫu](../artifacts/feedback_rubric_v2/review_template.json), [outcome tách riêng](../artifacts/feedback_rubric_v2/outcomes.json).
- Kiểm tra phiếu: `.venv/bin/python scripts/feedback_rubric_v2.py --reviews <file.json>`.

Script không tự chấm đúng/sai nội dung. Phiếu `pending` không được tính điểm, báo cáo thiếu mẫu không được gọi là kết quả toàn bộ.
