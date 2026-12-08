# 067 — Dùng feedback để chọn cấu hình thực sự sẽ thử

**Ngày** 2026-12-03  
**Liên quan roadmap** Kiểm chứng tác dụng của feedback trên kết quả tìm kiếm  
**Trạng thái** Hoàn tất 12 phiên. Bank Marketing cải thiện. Hai bộ còn lại hòa. Chưa đạt tiêu chí đã khóa.

## Kết quả chính

Feedback được dùng để chọn cấu hình chưa thử ở lượt tiếp theo. Trên tập test, Bank Marketing tăng **0,005897 macro-F1** trung bình hai seed. Cardiotocography và Shuttle hòa do cùng chọn cấu hình ở cả hai seed. Trung bình toàn bộ tăng **0,001966**, thấp hơn ngưỡng 0,002 đã khóa và chỉ có một bộ tăng.

| Dataset | Có feedback | Không feedback | Chênh lệch macro-F1 test |
|---|---:|---:|---:|
| Cardiotocography | 0,946373 | 0,946373 | 0,000000 |
| Statlog Shuttle | 1,000000 | 1,000000 | 0,000000 |
| Bank Marketing | 0,549717 | 0,543820 | +0,005897 |
| Trung bình | 0,832030 | 0,830064 | +0,001966 |

## Công việc và quyết định

- Cả hai nhánh chạy 24 cấu hình. Tám lượt đầu gồm LR khởi tạo và cấu hình đầu của các họ còn lại. Ở mốc 8 và 16, GPT‑5 mini low chọn cấu hình đã đo làm căn cứ đề xuất họ model cần thử biến thể. Python kiểm tra ID, đối chiếu so sánh macro-F1 với LR rồi lập danh sách tám cấu hình mới. Nhánh có feedback xếp phần còn lại theo điểm thấp hơn trong hai lần lặp CV của ứng viên mạnh nhất theo họ. Nhánh đối chứng nhận cùng mô tả và catalogue, với điểm CV bị ẩn và thứ tự cố định theo seed.
- Cả hai nhánh được đo hai khối CV 3 fold cho mỗi cấu hình và thêm một khối cho ba ứng viên dẫn đầu. Chọn bằng điểm CV. Tập test chỉ mở khi đã khóa cấu hình được chọn ở toàn bộ phiên.
- Dùng ba nguồn công khai mới. Cardiotocography gộp suspect và pathologic thành lớp cần theo dõi, bỏ nhãn CLASS khỏi feature. Shuttle gộp lớp 1 và phần còn lại rồi tự chia từ tệp shuttle.tst công khai. Bank dùng sáu cột số từ bank.csv, loại thời lượng cuộc gọi. [Cardiotocography](https://archive.ics.uci.edu/dataset/193/cardiotocography) · [Statlog Shuttle](https://archive.ics.uci.edu/dataset/148/statlog+shuttle) · [Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing)

## Đầu ra

- [Bộ chạy và kiểm tra lại từ log](../scripts/feedback_adaptive_search.py), [giao thức khóa](../artifacts/feedback_adaptive_search/contract.json), [khóa trước test](../artifacts/feedback_adaptive_search/test_lock.json), [điểm từng seed](../artifacts/feedback_adaptive_search/results.json).

## Kiểm tra và bằng chứng

- Sáu phiên feedback đổi ít nhất một danh sách nếu giữ nguyên gợi ý của GPT và ẩn điểm khi chạy lại bộ điều phối. Đây là kiểm tra phần Python dùng điểm để lập lịch. Đối chứng toàn phiên so sánh cả gợi ý thực tế của hai nhánh.
- Bank seed 42 tăng test từ 0,540033 lên 0,554819. Seed 137 giảm từ 0,547607 xuống 0,544615. Các trường hợp hòa vẫn giữ trong mọi phép tính. [Bank seed 42 có feedback](../artifacts/feedback_adaptive_search/sessions/bank_42/feedback/complete.json) · [Bank seed 137 có feedback](../artifacts/feedback_adaptive_search/sessions/bank_137/feedback/complete.json)
- 23/24 đề xuất hợp lệ. Một phản hồi dùng hết 750 token, không sinh được quyết định hoàn chỉnh. Phiên tiếp tục theo phương án đã định. Chi phí theo usage và tính vào ngân sách đều là 0,03394025 USD. [Ledger Shuttle seed 42](../artifacts/feedback_adaptive_search/sessions/shuttle_42/feedback/ledger.jsonl)

## Hạn chế và việc chưa làm

Chưa thấy kết quả tăng trên nhiều dataset. Hai tập Shuttle chạm trần điểm và ảnh hưởng của feedback không hiện ở điểm cuối. Chưa cô lập phần cải thiện riêng của LLM so với bộ điều phối Python.

## Bước tiếp theo

Kiểm tra lại quy tắc tìm kiếm trên hai tập dữ liệu khách hàng mới, mỗi tập ba seed. Tăng giới hạn đầu ra ở mốc LLM và giữ cùng trần USD mỗi phiên theo v4.
