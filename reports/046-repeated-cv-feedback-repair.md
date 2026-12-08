# 046 — CV lặp và sửa đề xuất trùng của Agent

**Ngày:** 18/11/2026  
**Liên quan roadmap:** cải thiện chất lượng và kiểm chứng feedback sau tuần 8  
**Trạng thái:** hoàn thành pilot development, chưa thay benchmark test chính.

## Kết quả chính

Sau sửa, feedback đạt audit CV trung bình **0,647958**, không feedback **0,646486**; hơn ở 2/3 dataset. Chênh lệch nhỏ này là tín hiệu để kiểm tra tiếp, chưa đủ khẳng định Agent đạt mục tiêu chất lượng.

| Phương pháp | Audit CV macro-F1 trung bình |
|---|---:|
| LLM có feedback | 0.647958 |
| LLM không feedback | 0.646486 |
| Random Search | 0.646747 |
| Optuna TPE | 0.646575 |
| Theo luật | 0.638882 |

## Công việc và quyết định

- Chạy 15 phiên: Haberman, PC1, Climate × seed 42 × năm phương pháp, một lần lặp. Mỗi cấu hình được đánh giá bằng ba bộ CV ba fold (42, 731, 991), lấy trung bình chín fold. Tất cả phương pháp dùng cùng phép đo.
- V7 cho LLM chọn toàn bộ cấu hình hợp lệ trong registry; Python nối ID bằng chứng với kết quả thật. Context feedback bổ sung điểm từng lần chia, kết quả theo họ mô hình, độ chênh train/CV và mức cải thiện. Chỉ làm tròn metric gửi LLM, không làm tròn cấu hình.
- Phiên feedback Haberman ban đầu dừng ở 22 cấu hình do bốn đề xuất trùng liên tiếp. Đã nối tiếp bằng menu cấu hình hợp lệ, dùng hai lượt và phần tiền còn lại, không tăng trần. Bản trước sửa được giữ riêng: feedback trung bình **0,643732**, thấp hơn không feedback.
- Sau nối tiếp, 15/15 phiên đủ 24 cấu hình, bao gồm LR khởi tạo. Lựa chọn cuối dựa trên điểm chín fold; khóa lựa chọn rồi đo audit CV seed 1103/2207. Không dùng audit để đổi cấu hình.

## Kiểm tra và bằng chứng

- Kiểm tra 12 unit test cho candidate menu, shortlist, repeated CV và nối tiếp lỗi; đã đạt. Replay đối chiếu context, schema, phản hồi, cấu hình chạy và receipt API.
- Pilot v7 có 143 response; nối tiếp thêm 2 response, thêm **0,00718150 USD**. Tổng usage **0,37234545 USD**, số tiền dùng trong guard **0,38144625 USD**. Mọi phiên trong trần 0,089 hoặc 0,104 USD.
- Riêng Haberman nối tiếp: ngân sách tính vào guard **0,08181925/0,089 USD**. Không mở một phiên mới với trần mới để chạy tiếp.

## Đầu ra

- [Kết quả v7 trước sửa](../artifacts/planning_v7_development/comparison.json); [kết quả sau nối tiếp](../artifacts/planning_v7_repair/comparison.json).
- [Runner v7](../scripts/run_planning_v7.py), [CV lặp](../scripts/planning_v7/repeated.py), [nối tiếp phiên lỗi](../scripts/repair_planning_v7.py), [đối chiếu sau sửa](../scripts/evaluate_planning_v7_repair.py).

## Căn cứ và giới hạn

Việc kiểm tra tín hiệu đánh giá trên nhiều lần chia dựa trên nguyên tắc [cross-validation của scikit-learn](https://scikit-learn.org/stable/modules/cross_validation.html) và rủi ro quá khớp tiêu chí chọn model được [Cawley & Talbot (2010)](https://www.jmlr.org/beta/papers/v11/cawley10a.html) phân tích. Các số 24 cấu hình, ba lần chia và seed cụ thể là thiết kế của dự án, không phải mức tối ưu do tài liệu bảo đảm.

Chín fold có dữ liệu chồng lấp, không phải chín phép đo độc lập. Bộ dữ liệu đã dùng để sửa Agent nên toàn bộ số trên là development; không thay vào bảng test cũ. Chưa chấm tự động đúng/sai toàn bộ lời giải thích tự do, chưa chứng minh cải thiện trên dữ liệu mới. Không phải mọi sửa đổi đều có lợi: báo cáo 045 giữ lại kết quả v6 và shortlist không cải thiện đồng đều.

## Bước tiếp theo

Mở rộng theo [ma trận cố định](../docs/QUALITY_REPLICATION_STUDY.md): ba dataset, ba seed, hai lần lặp LLM, giữ nguyên trần và nhập toàn bộ pilot. So sánh đầy đủ trước khi quyết định có đưa phiên bản này vào hệ thống chính.
