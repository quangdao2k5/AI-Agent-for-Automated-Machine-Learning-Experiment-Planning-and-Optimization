# 081 — Feedback có giúp GPT sửa tám lượt cuối tốt hơn?

**10/12/2026 · Kết quả phát triển: chưa đạt tiêu chí đưa lên Studio.** Nhìn thấy điểm của 16 lượt đầu giúp GPT thay một cấu hình bằng phương án tốt hơn trên validation ở **10/15 lần đổi**. Nhánh ẩn feedback làm được điều đó ở **5/15 lần đổi**. Tuy vậy, xét **cấu hình cuối cùng giao cho người dùng**, nhánh có feedback hòa 8 ca và thua 1 ca. [Kết quả chín cặp](../artifacts/feedback_plan_revision/results.json) · [Đối chiếu từng lần thay](../artifacts/feedback_plan_revision/swap_diagnosis/summary.json)

## Đã so sánh thế nào?

1. Lấy chín ca phát triển của báo cáo 080, gồm Rice, HTRU2 và Electrical Grid, mỗi bộ ba seed. Với mỗi ca, lấy đúng **16 lượt đầu và kế hoạch tám lượt cuối** do GPT ẩn feedback đã lập. Kế hoạch ban đầu là mốc đối chiếu thứ ba. [Bối cảnh nghiên cứu 080](080-direct-feedback-development.md)
2. Hai nhánh đều dùng GPT-5 mini, cùng danh sách 56 cấu hình, cùng ngân sách và một lần gọi để sửa tối đa hai vị trí. Chỉ nhánh có feedback thấy điểm CV, mức dao động qua các lần chia và recall từng lớp của 16 lượt đã chạy. Hệ thống kiểm tra ID của đề xuất và đối chiếu điểm GPT trích với log. Mỗi nhánh kết thúc với 24 cấu hình, dùng chung quy tắc chọn cấu hình và ngưỡng phân loại theo CV. [Bộ chạy](../scripts/study_feedback_plan_revision.py) · [Giao thức khóa trước](../artifacts/feedback_plan_revision/protocol.json)
3. Khóa lựa chọn của tất cả các nhánh rồi chấm macro-F1 trên phần dữ liệu để riêng. Đây là **validation phát triển đã dùng ở 080**. Không dùng kết quả này để tuyên bố hiệu năng trên dataset mới. Tiêu chí đặt trước là hơn nhánh ẩn ít nhất 0,002 điểm trung bình, có lợi trên ít nhất hai bộ và đủ 18 quyết định hợp lệ. [Khóa lựa chọn](../artifacts/feedback_plan_revision/selection_lock.json)

## Kết quả cuối phiên

| Macro-F1 trên validation, trung bình ba seed | Giữ kế hoạch ban đầu | GPT sửa, ẩn feedback | GPT sửa, có feedback | Có trừ ẩn |
|---|---:|---:|---:|---:|
| Rice | 0,941668 | 0,941668 | 0,941668 | 0 |
| HTRU2 | 0,919218 | 0,922407 | 0,919218 | −0,003188 |
| Electrical Grid | 0,902173 | 0,902173 | 0,902173 | 0 |
| **Trung bình** | **0,921020** | **0,922083** | **0,921020** | **−0,001063** |

Nhánh có feedback sửa **15 vị trí trong 9/9 ca**. Cả chín cấu hình thắng theo CV vẫn trùng với kế hoạch ban đầu. Nhánh ẩn cũng sửa 15 vị trí, đổi được cấu hình thắng ở một ca. Cả hai nhánh chọn 14/15 phương án thay thế từ 16 cấu hình bổ sung. [Kiểm tra 27 điểm từ dự đoán đã lưu](../artifacts/feedback_plan_revision/audit.json)

## Feedback có ích ở đâu, và điểm cuối mất ở đâu?

- **Chất lượng từng lần thay.** Đã đo lại mọi cặp cấu hình bỏ ra và đưa vào trên cùng validation, giữ nguyên ngưỡng của mỗi cấu hình đã chọn bằng CV. Nhánh có feedback có **10 tốt hơn, 5 kém hơn**. Nhánh ẩn có **5 tốt hơn, 2 hòa, 8 kém hơn**. Con số này mô tả 15 lần đổi của mỗi nhánh trên chín ca. Hai nhánh đều có năm cấu hình thêm vào đạt validation cao hơn cấu hình giao cuối, trải trên bốn ca mỗi nhánh. Phép kiểm tra thực hiện sau khi khóa kết quả. [Mã đối chiếu](../scripts/diagnose_feedback_swaps.py) · [Kết quả](../artifacts/feedback_plan_revision/swap_diagnosis/summary.json)
- **Ví dụ HTRU2, seed 137.** GPT có feedback thay Gaussian NB bằng một cấu hình SVC. Giữa hai cấu hình SVC dẫn đầu và vừa thêm, quy tắc chọn cuối giữ cấu hình cũ vì CV **0,93504** cao hơn **0,93465**. Trên validation, cấu hình mới đạt **0,94590**, cấu hình được trả về đạt **0,93217**. Agent đã tìm được phương án có ích trong 24 lượt, nhưng thứ hạng CV đảo chiều trên dữ liệu để riêng. [Đề xuất GPT](../artifacts/feedback_plan_revision/htru2_137/feedback/search_after_8.json) · [Điểm của từng cấu hình](../artifacts/feedback_plan_revision/swap_diagnosis/htru2_137.json)
- **Ca duy nhất hai nhánh khác điểm cuối, HTRU2 seed 2026.** Nhánh ẩn bỏ Logistic Regression khỏi kế hoạch cuối. Extra Trees đã có từ trước trở thành cấu hình thắng và đạt **0,92465** trên validation. Nhánh có feedback giữ Logistic Regression đạt **0,91508**. Cấu hình Random Forest mới do nhánh này thêm thực tế đạt **0,93738** trên validation, nhưng có CV thấp hơn Logistic Regression. Chỉ có thể thấy điều này sau khi chấm. [Lựa chọn của ba nhánh](../artifacts/feedback_plan_revision/htru2_2026/selection.json) · [Số đo đối chiếu](../artifacts/feedback_plan_revision/swap_diagnosis/htru2_2026.json)

## Đã thử sửa bước chọn cuối bằng CPU

Tách phần validation phát triển thành hai nửa, giữ các hàng cùng nhóm trong cùng một nửa. Lấy hai cấu hình có CV cao nhất của mỗi nhánh. Dùng nửa thứ nhất chọn một trong hai rồi chấm trên nửa thứ hai, sau đó đổi vai. Mỗi hàng đóng góp một lần vào điểm cuối và cấu hình dự đoán hàng đó do nửa còn lại chọn. Các cấu hình, 24 lượt và ngưỡng dự đoán đều đã khóa từ trước. Đây vẫn là phân tích trên các bộ phát triển đã biết. [Giao thức và cách chia](../artifacts/feedback_plan_revision/selection_partition/protocol.json) · [Mã kiểm tra](../scripts/check_feedback_selection_partition.py)

Điểm của nhánh có feedback tăng **0,00135** so với tự chọn bằng CV, nhưng kế hoạch ban đầu cũng tăng đúng mức đó. So với nhánh ẩn dùng cùng cách chọn cuối, chênh lệch chỉ **+0,00012**, với **1 thắng, 7 hòa, 1 thua**. Chỉ Grid có chênh lệch dương. Cả năm cấu hình bổ sung đạt validation cao hơn cấu hình được giao ở phép thử chính đều nằm ngoài hai vị trí đầu theo CV của chính nhánh có feedback (hạng 3, 9, 10, 12 và 12). Vì vậy, giữ hai vị trí đó đã loại cả năm trước khi so trên phần dữ liệu để riêng. [Điểm từng cặp](../artifacts/feedback_plan_revision/selection_partition/results.json) · [Danh sách hai ứng viên từng phiên](../artifacts/feedback_plan_revision/selection_partition/protocol.json)

## Chi phí, quyết định và bước tiếp theo

- 18/18 quyết định hợp lệ. Tổng phát sinh **0,03194170 USD theo usage**, **0,03945850 USD tính vào ngân sách**. Đã tính chi phí hai lượt GPT tái sử dụng khi kiểm tra trần mỗi phiên. Phiên cao nhất gồm cả phần tái sử dụng là **0,006023 USD**. Bộ kiểm thử phần mềm đạt 449/449. [Kết quả và chi phí theo ca](../artifacts/feedback_plan_revision/results.json)
- Giữ Studio ở bản hiện hành. **Mục tiêu có feedback cho kết quả cuối tốt hơn vẫn chưa đạt.** Trên test độc lập gần nhất, bản đang dùng đạt 0,7912 so với 0,7965 của nhánh ẩn. [Đối chứng độc lập 079](079-five-methods-studio-holdout.md)
- Lần thử tiếp theo cần kiểm tra **ứng viên nào được vào vòng chốt**. Giả thuyết cụ thể là giữ một chỗ cho cấu hình dẫn đầu CV và một chỗ cho cấu hình mà Agent đã dự báo sẽ cải thiện trước khi chạy nó. Nhánh ẩn được cùng quyền đề cử. Hai ứng viên được so trên phần dữ liệu chưa dùng lúc tìm kiếm. Cần khóa tiêu chí trước và thử trên dữ liệu phát triển khác. Các ca nêu ở trên chỉ dùng để giải thích cơ chế và xây giả thuyết.
