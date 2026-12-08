# 002 — Lựa chọn dataset

**Ngày:** 26/09/2026  
**Liên quan roadmap:** tuần 1 — lựa chọn dữ liệu  
**Trạng thái:** hoàn thành lựa chọn danh sách và đối chiếu tài liệu nguồn; chưa hoàn thành chuẩn bị dữ liệu.

## Kết quả chính

Đã chọn Breast Cancer Wisconsin Diagnostic cho phát triển; Adult, Default of Credit Card Clients và Spambase cho đánh giá. Nguồn ưu tiên là UCI, không giới hạn ở Kaggle.

## Công việc và quyết định

- Chọn các bài toán phân loại nhị phân dạng bảng, có nhãn công bố và khác nhau về kiểu/số lượng feature.
- Tách dataset phát triển khỏi ba dataset benchmark để hạn chế điều chỉnh Agent theo kết quả đánh giá.
- Chọn nguồn gốc có mô tả biến và trích dẫn, không dùng bản đã xử lý lại không rõ quy trình.
- Lưu các yêu cầu kiểm tra riêng cho ID, kiểu dữ liệu, target, trùng lặp và quy tắc chia tập.
- Dự kiến dùng split riêng 80/20 cho Adult để đồng nhất giao thức; không coi kết quả đó tương đương benchmark dùng split gốc.

## Đầu ra

- [docs/DATASETS.md](../docs/DATASETS.md): danh sách, quy mô theo nguồn, target, lý do và quy trình chuẩn bị tiếp theo.
- [ROADMAP.md](../ROADMAP.md): liên kết tài liệu dữ liệu và cập nhật trạng thái tuần 1.

## Kiểm tra và bằng chứng

Đã mở và đối chiếu bốn trang UCI chính thức ngày 26/09/2026:

| Nguồn | Thông tin đối chiếu |
| --- | --- |
| [Breast Cancer, ID 17](https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic) | 569 mẫu, 30 feature; target M/B; ID tách khỏi feature |
| [Adult, ID 2](https://archive.ics.uci.edu/dataset/2/adult) | 48.842 mẫu, 14 feature; target thu nhập; biến số/phân loại; có giá trị thiếu |
| [Credit Default, ID 350](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) | 30.000 mẫu, 23 feature; target default 1/0; ID riêng; các nhóm lịch sử thanh toán |
| [Spambase, ID 94](https://archive.ics.uci.edu/dataset/94/spambase) | 4.601 mẫu, 57 feature; target spam 1/0; feature thống kê email |

Đây là xác minh tài liệu nguồn, không phải kiểm tra dữ liệu đã tải. Chưa có checksum, thống kê thực tế hoặc số liệu hiệu năng trên máy người dùng.

## Hạn chế và việc chưa làm

- Chưa tải dữ liệu, kiểm tra tỷ lệ lớp, mã bất thường, missing values hay trùng lặp.
- Chưa đo tốc độ trên MacBook M2 Pro; chưa chốt dùng toàn bộ hay một mẫu cố định.
- Breast Cancer chỉ có feature số; cần kiểm tra thêm các nhánh categorical/missing bằng dữ liệu kiểm tra có kiểm soát.
- Một số feature Spambase mang đặc điểm tập email thu thập; không suy rộng thành hiệu năng lọc spam thực tế.
- Dataset phổ biến có thể quen thuộc với LLM; ablation vẫn cần thiết để đo vai trò feedback.
- Checklist tuần 1 yêu cầu cả tỷ lệ lớp và kiểm tra chia tập, vì vậy chưa đánh dấu hoàn thành các mục đó.

## Bước tiếp theo

1. Tải và lưu manifest nguồn/checksum cho bốn dataset.
2. Kiểm tra schema, target, phân bố lớp, thiếu/trùng và các quy tắc làm sạch.
3. Lập báo cáo chuẩn bị dữ liệu bằng số liệu thực tế, rồi cập nhật checklist tuần 1.
4. Đo tài nguyên khi có runner để chốt quy mô benchmark trước tuần 6.
