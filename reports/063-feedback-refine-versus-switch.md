# 063 — Đối chiếu tinh chỉnh và đổi họ model sau feedback

**Ngày:** 29/11/2026  
**Liên quan roadmap:** Kiểm tra cách chọn hướng sau báo cáo 062  
**Trạng thái:** Hoàn tất sáu cặp phát triển và đối chiếu CV. Chi phí API 0 USD.

## Kết quả chính

**Đổi họ có ích ở Haberman sau 19 lượt.** Thử Extra Trees thay cho tinh chỉnh HistGradientBoosting đưa macro-F1 của cấu hình được giữ lại từ **0,647021 lên 0,655744** trên CV kiểm tra. Extra Trees cũng cao hơn ở cả hai lần chia kiểm tra, lần lượt **+0,007990** và **+0,009455**.

Ở mốc 9 lượt trên cùng bộ dữ liệu, tinh chỉnh Extra Trees hiệu quả hơn đổi sang Random Forest. Trên PC1 và Climate, cả hai hướng đều giữ lại cấu hình cũ vì đề xuất mới không vượt điểm CV dùng trong tìm kiếm.

| Dataset | Lượt đã có | Tinh chỉnh | Đổi họ | Chọn theo gợi ý |
| --- | ---: | ---: | ---: | ---: |
| Haberman | 9 | 0,655744 | 0,640268 | Tinh chỉnh |
| Haberman | 19 | 0,647021 | 0,655744 | Đổi họ |
| PC1 | 9 | 0,655819 | 0,655819 | Tinh chỉnh |
| PC1 | 19 | 0,647718 | 0,647718 | Tinh chỉnh |
| Climate | 9 | 0,679102 | 0,679102 | Tinh chỉnh |
| Climate | 19 | 0,649134 | 0,649134 | Tinh chỉnh |
| **Trung bình** | | **0,655756** | **0,654631** | **0,657210** |

Hai cột điểm ghi macro-F1 kiểm tra của cấu hình được giữ lại nếu chỉ thử một lượt theo hướng tương ứng. Các hàng bằng điểm có thể do cùng quay về cấu hình cũ, dù hai đề xuất khác nhau. Cột cuối áp quy tắc dùng gợi ý đổi họ từ báo cáo 062. Quy tắc đổi họ ở đúng một trạng thái và cao hơn luôn tinh chỉnh trung bình **0,001454**.

## Công việc và quyết định

- Giữ cả sáu lịch sử từ báo cáo 062. Lượt tinh chỉnh được lấy từ quyết định GPT-5 mini đã lưu. Lượt đổi họ xuất phát từ cấu hình từng đo có CV trung bình cao nhất ngoài họ đang dẫn đầu.
- Chọn đúng một hành động hợp lệ trong danh sách đã có cho họ cạnh tranh, ưu tiên cùng trường và giá trị với lượt tinh chỉnh khi khả thi. Nếu hai họ dùng tham số khác nhau, dùng quy tắc cố định cho lần thử này. Hai cặp dùng cùng thay đổi kích thước lá và bốn cặp dùng thay đổi theo họ. Khóa lựa chọn trước khi đọc kết quả của lượt đổi họ, giữ mọi trạng thái đã định.
- Chấm hai hướng trên cùng chín fold tìm kiếm. Mỗi hướng chỉ thay cấu hình đang dẫn đầu nếu CV tìm kiếm tăng. Sau đó tính điểm trên hai lần chia CV kiểm tra của nghiên cứu trước, cùng lần chia cho hai hướng. Tài liệu lưu cả điểm thô của đề xuất lẫn điểm của cấu hình giữ lại.

## Kiểm tra và bằng chứng

- Xác minh hai hành động của mỗi cặp khác họ và chưa được thử trong lịch sử tương ứng. Cả sáu lượt đổi họ chạy thành công. Có năm cấu hình đổi họ khác nhau vì Climate dùng cùng một cấu hình ở hai mốc. Tái lập đúng sáu điểm của nhánh tinh chỉnh đã công bố ở báo cáo 062.
- Kiểm tra lại macro-F1 từ confusion matrix của 30 khối CV kiểm tra, tương ứng 18 hàng điểm logic. Phần CV tìm kiếm cho phương án đổi họ có sáu khối dùng lại và chín khối chạy CPU mới. Phần CV kiểm tra dùng lại hai khối và chạy CPU 28 khối mới.
- Cả hai phương án ở Haberman sau 19 lượt đều tăng CV tìm kiếm trung bình, nhưng phương án đổi họ chỉ cao hơn cấu hình cũ ở **2/3** lần chia tìm kiếm. Kết quả ở hai lần chia CV kiểm tra bổ sung thêm bằng chứng phát triển cho trường hợp này.

## Đầu ra

- [Cách chọn hai phương án và danh sách khóa trước khi đo](../artifacts/feedback_direction_comparison/contract.json)
- [Điểm từng hành động, điểm theo lần chia và kết quả giữ lại](../artifacts/feedback_direction_comparison/comparison.json)
- [Biên bản kiểm tra nguồn và số đo](../artifacts/feedback_direction_comparison/verification.json)
- [Bộ chạy đối chiếu](../scripts/compare_feedback_directions.py) và [báo cáo 062](062-feedback-direction-probe.md)

## Hạn chế và bước tiếp theo

Đây là sáu trạng thái đã dùng để phát triển Agent, với hai mốc cùng quỹ đạo trên mỗi dataset. Cấu hình Extra Trees thắng khi đổi họ ở mốc 19 cũng là cấu hình được chọn để tinh chỉnh ở mốc 9. Bộ chọn đối chiếu chỉ dùng thông tin trong lịch sử ở mốc tương ứng, nhưng kết quả không được tính thành hai cấu hình thành công độc lập. Phép đo này kiểm tra giá trị của hai phương án cụ thể. Để đo chất lượng chọn hướng của LLM, cần cho LLM thực sự chọn từ hai phương án trong một phép thử riêng.

Ưu tiên kiểm tra cùng quy tắc trên các lịch sử phát triển khác có thể dùng lại, chọn mốc trước khi xem kết quả của hành động và giữ cả trường hợp gợi ý không bật. Kết quả hiện tại chỉ ghi nhận lợi ích đổi họ ở Haberman nên chưa đủ căn cứ để thay chính sách của cả phiên.
