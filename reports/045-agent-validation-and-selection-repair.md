# 045 — Sửa đầu ra Agent và kiểm tra lại cách chọn cấu hình

**Ngày:** 2026-11-18  
**Trạng thái:** hoàn tất thử nghiệm development; chưa đạt mục tiêu chứng minh lợi ích feedback. Không thay benchmark chính.

## Kết quả chính

- Bản v6 chạy đủ **6/6 phiên × 24 thí nghiệm**, **138 API response**, không có đầu ra bị từ chối. Chi phí **0,37128150 USD**, từng phiên dưới trần 0,089/0,104 USD. Bản cũ có nhiều phiên feedback dừng sớm.
- Sửa cơ chế chọn cấu hình cuối giúp v6 có feedback tăng **0,635981 → 0,643250** trên hai lần chia CV development dùng riêng để kiểm tra sau chọn. Tuy nhiên **không feedback cũng đạt 0,643250**: chưa chứng minh feedback tạo thêm lợi ích.
- Đây là kiểm tra sửa lỗi trên **3 dataset, seed 42, một lần chạy mỗi nhánh**; test của các dataset này đã được xem ở nghiên cứu trước. Không gọi đây là xác nhận khả năng tổng quát độc lập.

## Đã sửa gì, vì sao

### 1. Đầu ra và hành động

Python sinh danh sách tối đa 6 cấu hình/model: cấu hình mặc định, thay đổi một thành phần từ cấu hình cũ và cấu hình ngẫu nhiên. Tất cả qua registry/validator và loại cấu hình tương đương đã thử. LLM chọn ID, nêu căn cứ, giả thuyết, kỳ vọng và kế hoạch; Python nối ID với cấu hình/số liệu thật. Không bắt LLM chép lại ID reflection hoặc số metric đã biết.

Hai nhánh dùng cùng menu, prompt, schema, luật khám phá đủ 8 model và chuyển họ model sau 3 lượt liên tiếp cùng họ. Menu không đọc metric. Chỉ nhánh có feedback nhận kết quả. Mỗi lượt cho tối đa 4 đầu ra bị từ chối, giới hạn thêm 46 lời gọi/phiên và giữ trần USD cũ. Thực tế không cần retry: 23 lời gọi mới/phiên, cộng LR khởi tạo.

**Phần này do dự án thiết kế.** OpenAI [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) hỗ trợ ràng buộc enum/schema, nhưng không bảo đảm lý do bằng văn bản đúng. Audit chỉ xác nhận nguồn tham chiếu, cấu hình và phép thực thi; không cộng điểm reasoning cho dữ kiện Python cung cấp.

### 2. Shortlist cũ bỏ mất cấu hình tốt đã thử

Trên Climate, v6 có feedback đã thử SVC `C=1, gamma=scale` có điểm xác nhận **0,660479**. Shortlist cũ thay nó bằng SVC có CV tìm kiếm nhỉnh hơn nhưng điểm xác nhận chỉ **0,630944**. Chỉ giữ một cấu hình mỗi họ model làm mất lựa chọn hữu ích.

Bản thử nghiệm shortlist mới giữ nguyên 3 ứng viên cũ, bổ sung tối đa 3 ứng viên có quỹ đạo điểm fold khác nhau. Các cấu hình có cùng vector điểm được ưu tiên một đại diện trước; **điểm giống nhau không có nghĩa là cấu hình/prediction tương đương**. Mỗi ứng viên vẫn xác nhận trên seed 731 và 991. Số 6 là lựa chọn kỹ thuật của dự án, không phải mức tối ưu được bài báo chứng minh.

Áp cùng quy tắc cho 21 lịch sử: 3 dataset × (2 nhánh v1 + 2 nhánh v6 + Random/TPE/theo luật). Khóa lựa chọn rồi mới đánh giá bằng CV seed **1103 và 2207**; không dùng hai seed này để chọn ứng viên. Tái sử dụng kết quả có đúng cấu hình, dữ liệu, fold và nguồn; không gọi thêm API.

Cơ sở tham khảo: [Cawley & Talbot, JMLR 2010](https://www.jmlr.org/beta/papers/v11/cawley10a.html) phân tích việc tối ưu tiêu chí đánh giá có phương sai có thể dẫn đến overfitting trong chọn model. [scikit-learn: cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html) mô tả CV, các phép chia lặp lại và cách giữ test ngoài quá trình chọn. Hai nguồn hỗ trợ lý do kiểm tra độ ổn định; **không cung cấp quy tắc shortlist 6 của dự án**.

## Kết quả kiểm tra sau chọn

Macro-F1 trung bình trên hai seed CV kiểm tra mới, lấy trung bình đều ba dataset. Bảng này là development, không phải bảng test trong benchmark chính.

| Phương pháp | Shortlist cũ 3 | Shortlist mới 6 |
|---|---:|---:|
| v6 có feedback | 0,635981 | 0,643250 |
| v6 không feedback | 0,640350 | 0,643250 |
| Random Search | 0,646747 | 0,640439 |
| Optuna TPE | 0,642867 | 0,643357 |
| Theo luật | 0,640267 | 0,633408 |
| v1 có feedback | 0,648520 | 0,647765 |
| v1 không feedback | 0,654615 | 0,654700 |

Shortlist lớn hơn **không tăng chất lượng cho mọi phương pháp**. V6 mới nhỉnh hơn Random/theo luật ở trung bình pilot, gần TPE, nhưng bằng nhánh không feedback và thấp hơn hai nhánh v1 trên phép kiểm tra này. Vì vậy chưa thay phiên bản chính bằng v6.

## Bằng chứng và kiểm tra

- [Kết quả live, audit request/config/ledger](../artifacts/planning_v6_development/development_comparison.json).
- [Protocol shortlist và toàn bộ lịch sử đầu vào](../artifacts/selection_quality_v2_development/contract.json).
- [Xác minh 144 kết quả tìm kiếm, 42 dòng audit và 84 phép đo CV](../artifacts/selection_quality_v2_development/verification.json).
- [Mã chọn hành động](../scripts/planning_v6/decision.py), [mã shortlist](../scripts/selection_quality_v2/policy.py), [chạy xác nhận/audit](../scripts/confirm_selection_quality_v2.py).
- 8 unit test qua: đầu ra hợp lệ, không lộ metric cho nhánh blind, tiếp tục CPU không gọi API lại, dừng đúng ngân sách và shortlist không để các điểm bằng nhau chiếm hết chỗ.

## Hạn chế và bước tiếp theo

Menu đã xử lý lỗi thực thi nhưng có thể làm hai nhánh hội tụ về cùng các cấu hình mặc định; chưa đo riêng tác động của từng thay đổi. Vẫn có hiện tượng bám vào điểm cao ở ba fold rồi đổi thứ hạng khi chia lại dữ liệu. Chưa được dùng tăng điểm trên chính CV chọn cấu hình làm bằng chứng chất lượng thực tế.

Bước tiếp theo: thử feedback từ CV lặp ngay trong quá trình tìm kiếm, giữ không gian cấu hình đầy đủ với ràng buộc schema, áp cùng phép đo cho baseline; kiểm tra lại trước khi mở đợt xác nhận độc lập. Tiêu chí chất lượng và lợi ích feedback vẫn chưa được đánh dấu hoàn thành.
