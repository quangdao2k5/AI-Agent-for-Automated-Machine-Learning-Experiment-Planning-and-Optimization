# 044 — Kết quả kiểm chứng feedback trên dữ liệu mới

**Ngày:** 18/11/2026  
**Liên quan roadmap:** đánh giá chất lượng ML và tác dụng feedback  
**Trạng thái:** hoàn tất ma trận đã khóa và đánh giá test; kết quả chưa đạt yêu cầu chất lượng. Có bản sửa kỹ thuật đã kiểm thử offline, chưa chạy benchmark lại.

## Kết quả chính

**Agent có feedback chưa tốt hơn các baseline cơ bản một cách đầy đủ và chưa chứng minh được lợi ích feedback.** Điểm trung bình cao hơn LR khởi tạo và nhỉnh hơn theo luật, nhưng thấp hơn Random Search, TPE và Agent không feedback. Không thay kết luận này bằng điểm giải thích hoặc bằng một vài ca thắng.

Macro-F1 trên test; trung bình 2 lần lặp trong từng seed đối với LLM, rồi 3 seed trong mỗi dataset. Cột cuối cho ba dataset trọng số bằng nhau; không chọn best repeat.

| Phương pháp | Haberman | PC1 | Climate crashes | Trung bình |
|---|---:|---:|---:|---:|
| LR khởi tạo | 0,543601 | 0,515685 | 0,644888 | 0,568058 |
| Random Search | 0,650154 | 0,619187 | 0,695916 | 0,655086 |
| Optuna TPE | 0,652984 | 0,641073 | 0,704447 | **0,666168** |
| Theo luật | 0,636580 | 0,632355 | 0,649082 | 0,639339 |
| **LLM có feedback** | **0,629694** | **0,627579** | **0,668921** | **0,642065** |
| LLM không feedback | 0,654048 | 0,630477 | 0,673845 | 0,652790 |

So với không feedback: **7 thắng, 2 hòa, 9 thua** trong 18 cặp dataset/seed/lần lặp; chênh lệch trung bình **−0,010725 macro-F1**. Trung bình của nhánh có feedback thấp hơn ở cả ba dataset. Đây là kết quả của phiên bản cụ thể đang thử, không chứng minh mọi Agent có feedback đều vô ích.

## Công việc và quyết định

Đã chạy 36 phiên LLM và 27 phiên baseline trên dữ liệu mới, giữ nguyên GPT-5 mini low, registry, prompt, schema, cách khám phá và trần từng case. Chỉ nhánh có feedback được cấp kết quả các thí nghiệm trước. Hai nhánh có cùng cơ chế chọn cuối; nhánh không feedback vẫn được evaluator chọn cấu hình bằng CV, nhưng LLM không nhận điểm để lên bước tiếp theo.

Có **1.361 kết quả ML tìm kiếm**, tất cả thành công; đây là số lượt logic trong các phiên, bao gồm các bản dùng chung của 9 LR khởi tạo. Bước xác nhận shortlist có 378 lượt CV logic, tương ứng **240 lượt chạy thực** nhờ cache cấu hình giống nhau. Đã khóa toàn bộ 63 lựa chọn và 9 LR trước khi mở test; **72/72 kết quả test hợp lệ**, tương ứng 68 lần refit thực.

Chi phí API theo usage: **1,87795280 USD**; chi phí tính vào ngân sách: **1,92198800 USD**. Cả 36 phiên đều trong trần riêng, tổng dưới 3,564 USD của ma trận. Có **735 response**, không có request chưa xác định usage. Không cộng chi phí đợt cũ vào ledger này và không tăng trần để ép phiên chạy tiếp.

### Vấn đề đã xác định bằng log

| Chỉ số | Có feedback | Không feedback |
|---|---:|---:|
| Phiên đạt đủ 24 lượt ML | 1/18 | 18/18 |
| Dừng khi không còn đủ trần cho request tiếp | 4/18 | 0/18 |
| Dừng sau hai đầu ra liên tiếp bị từ chối | **13/18** | 0/18 |
| Lượt ML trung bình/phiên, tính LR | **15,61** | **24,00** |
| Đầu ra bị từ chối | 56 | 2 |
| Chi phí theo usage toàn nhánh | 1,03331420 USD | 0,84463860 USD |

56 lỗi của nhánh có feedback gồm: **30 sai ID lượt cần reflection**, **21 cấu hình trùng/tương đương**, 4 thiếu evidence và 1 đầu ra không hoàn chỉnh/bị từ chối. Trong 21 cấu hình trùng, **12 là alias của max_features** cho cùng số đặc trưng thực, 9 là cấu hình trùng hẳn. Các đầu ra bị chặn không được đem đi train; không có lỗi train ML trong ma trận.

Đây là điểm yếu của **bộ điều phối và cách ràng buộc đầu ra**, không phải bằng chứng dataset bị lỗi. Nhánh feedback tốn thêm lời gọi sửa đầu ra và thường kết thúc trước khi dùng hết số lượt cho phép. Audit “passed” nghĩa là log/điểm/cấu hình/chi phí nhất quán, không có nghĩa Agent đạt chất lượng mong muốn.

Tuy nhiên **không thể quy toàn bộ thất bại cho dừng sớm**. Khi cắt hai nhánh về cùng số lượt ML trong mỗi cặp, best CV có feedback thắng 8, hòa 1, thua 9; chênh lệch trung bình chỉ +0,001885. Sau 8 lượt khám phá, một model chiếm trung bình 81,0% lượt còn lại của nhánh feedback, so với 47,7% ở nhánh không feedback trên cùng đoạn lịch sử (17 cặp có lượt sau 8). Đây là dấu hiệu tập trung sớm vào một model; số liệu mô tả chưa chứng minh quan hệ nhân quả.

### Lời giải thích cũng còn thiếu sót

Đã đọc đúng 12 vị trí định trước; có 11 quyết định thực thi và 1 vị trí thiếu vì phiên dừng sớm. Đây là nhận xét định tính của trợ lý, không phải chấm rubric đầy đủ bởi người đánh giá độc lập.

- Haberman, có feedback, lượt 9: nói giảm số đặc trưng mỗi split nhưng cấu hình chuyển sqrt (1 đặc trưng) sang 1.0 (3 đặc trưng). Số liệu evidence đúng vẫn không bảo đảm diễn giải đúng.
- PC1, có feedback, lượt 9: cấu hình thực thi hợp lệ nhưng next_plan đề nghị max_depth=7, ngoài registry. Validator hiện kiểm tra cấu hình thực thi, chưa xác minh toàn bộ kế hoạch viết tự do.
- PC1/Climate, không feedback, lượt 13: dùng từ “successful” cho các lượt trước dù không được cấp trạng thái/metric. Không bị phạt vì thiếu feedback, nhưng khẳng định kết quả không được cung cấp vẫn là thiếu căn cứ.

## Đầu ra

- [Toàn bộ kết quả từng seed/lần lặp](../artifacts/matched_feedback_v1/test_comparison.json), [lựa chọn khóa trước test](../artifacts/matched_feedback_v1/test_selections.json).
- [Kiểm chứng cuối](../artifacts/matched_feedback_v1/verification.json), [audit 36 phiên LLM](../artifacts/matched_feedback_v1/llm_audit.json), [chi phí toàn ma trận](../artifacts/matched_feedback_v1/cost.json).
- [So sánh CV cùng số lượt](../artifacts/matched_feedback_v1/common_prefix_cv.json), [12 vị trí đọc giải thích](../artifacts/matched_feedback_v1/reasoning_samples/index.json).
- [Thiết kế và cách chia dữ liệu](../docs/MATCHED_FEEDBACK_STUDY.md), [báo cáo chuẩn bị 043](043-independent-feedback-study-preparation.md).

## Kiểm tra và bản sửa kỹ thuật

Kiểm chứng lại điểm CV/test từ confusion matrix; replay journal của 27 baseline; đối chiếu raw response → cấu hình → kết quả của 36 phiên LLM; tính lại shortlist/winner và bảng tổng hợp; kiểm tra model hash, ledger và trần từng phiên. Không gọi API trong bước kiểm chứng.

Đã chuẩn bị [bản sửa đầu vào/schema v2](../scripts/matched_v2/decision.py), giữ riêng khỏi v1:

1. Đưa ID thí nghiệm mới nhất vào context và ràng buộc ID reflection bằng enum. ID là metadata đã biết, không cần LLM tự đoán; hai nhánh dùng cùng schema và không lộ metric.
2. Loại các giá trị max_features cho cùng số đặc trưng thực, giữ đủ mọi lựa chọn khác nhau về thực thi. Không nới validator để chấp nhận cấu hình trùng.

[Bộ kiểm thử mới](../tests/test_matched_v2_boundary.py) có 3 test đạt: đúng ID bằng schema; không rò rỉ feedback; giữ mọi số lượng đặc trưng thực khi loại alias. [Trạng thái bản sửa](../artifacts/matched_feedback_v1/boundary_repair_offline.json) ghi rõ **chưa tích hợp live/chưa đo cải thiện F1**. Không nói 42 lỗi lịch sử chắc chắn sẽ biến mất trong lần chạy khác, vì thay schema có thể làm thay đổi cả quỹ đạo.

## Hạn chế và việc chưa làm

Ba dataset nhỏ chưa đại diện toàn bộ dữ liệu bảng; các seed chồng lấn dữ liệu nên 18 cặp không phải 18 dataset độc lập. Đây là kiểm chứng mới đối với phiên bản v1; sau khi đã xem test, các dataset này không còn là test chưa xem để chỉnh v2 rồi tuyên bố xác nhận độc lập lại.

Đánh giá trong cùng trần USD đo tác dụng thực tế của feedback kèm chi phí/lỗi điều phối, không cô lập được chất lượng suy luận khi số lượt khác nhau. Chưa chứng minh bản sửa schema làm F1 tốt hơn; 9 cấu hình trùng hẳn và việc tập trung sớm vẫn cần xử lý. Không triển khai phiên bản này làm bản mặc định “đã cải thiện”.

## Bước tiếp theo

Tích hợp bản sửa schema, xử lý đề xuất trùng và điều kiện dừng trong một phiên bản mới, rồi kiểm tra trên development. Đánh giá riêng chiến lược giữ khám phá sau 8 model thay vì chỉ lặp quanh incumbent. Chỉ khi phiên bản đủ ổn mới khóa lại để kiểm chứng chất lượng; không thay số liệu v1 bằng vài lượt chạy đẹp hơn.
