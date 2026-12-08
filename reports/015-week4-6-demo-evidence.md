# 015 — Chuẩn bị minh chứng báo cáo tuần 4–6

**Ngày:** 24/10/2026  
**Liên quan roadmap:** trình bày kết quả tuần 4–6 cho giảng viên  
**Trạng thái:** đã chuẩn bị kịch bản và kiểm chứng offline artifact lịch sử; chưa chạy benchmark chính.

## Kết quả chính

Có kịch bản demo 7–10 phút và lệnh đọc/kiểm chứng bằng chứng thật: tuần 4 có 10/10 ML, tuần 5 có 20/20 ML và 51 claim số liệu được kiểm tra, tuần 6 có 30/30 ML và 5/5 refit/test. Có thể trình bày qua Teams bằng IDE/terminal, không cần gọi thêm API.

## Công việc và quyết định

- Đối chiếu báo cáo tuần 4–6 với session, quyết định, kết quả và snapshot đã lưu; dùng kết quả gốc làm nguồn cho demo.
- Tạo script chỉ đọc và kiểm chứng offline: audit hai phiên LLM tuần 6 và phiên tuần 5; kiểm tra hash prefix resume, model/kết quả refit và archive tuần 6.
- Chọn quyết định lượt 3 tuần 6 để trình bày feedback → giả thuyết → cấu hình → outcome. Ghi cả điểm yếu: Agent đổi hướng so với conditional plan cũ và Random Forest chưa vượt incumbent.
- Giữ báo cáo tuần lịch sử; tách mã hiện tại đã thay đổi sau tuần 6 khỏi bản archive đã đóng băng. Công việc tối ưu chi phí tuần 7 có pilot riêng và chưa được xem là hoàn tất chỉ từ bản demo này.

## Đầu ra

- [Kịch bản trình bày, lệnh và các file cần mở](../docs/DEMO_WEEKS_04_06.md).
- [Script demo offline](../artifacts/demo_week456/show_evidence.py).
- [Đầu ra xác minh thực tế](../artifacts/demo_week456/verification.txt).
- [Log chạy kiểm thử tuần 6 bằng workspace hiện tại](../artifacts/demo_week456/test_week6_current.log).

## Kiểm tra và bằng chứng

Đã chạy `show_evidence.py --section all` thành công: tuần 4 có 10/10 ML; tuần 5 audit 20/20 và 51 claim, hash tám kết quả đầu khớp snapshot; tuần 6 có đủ năm phiên, 30 ML, năm final evaluation và checksum model/kết quả đúng. Năm prefix khi dừng ở lượt 3 khớp snapshot. Hai audit LLM tuần 6 đạt, 13 claim của Agent đầy đủ được kiểm tra.

Archive tuần 6 và checksum 62 file bên trong khớp manifest. Script nêu rõ workspace sau đó đã thay đổi, không khẳng định mã hiện tại bằng bản tuần 6. Các con số 143/164/196 test thuộc log lịch sử tại từng mốc; không trình bày là vừa chạy lại các bộ mã cũ.

Chạy lại nhóm `test_week6.py` bằng workspace hiện tại: **19/19 test đạt** trong khoảng 9,6 giây; không gọi API trả phí.

## Hạn chế và việc chưa làm

Demo là đọc và xác minh lại dữ liệu đã chạy thật trước đây; không phải gọi LLM hoặc tái hiện pause/resume mới trong buổi họp. Pilot tuần 6 chỉ một dataset/seed, sáu lượt mỗi phương pháp; cả năm chọn LR khởi tạo. Test F1=1,0 của split này không chứng minh tổng quát hóa hoặc ưu thế Agent. Claim khớp số liệu không bảo đảm suy luận tự do đúng.

## Bước tiếp theo

Trình bày theo kịch bản và ghi feedback giảng viên. Hoàn tất đánh giá pilot tối ưu chi phí riêng trước khi chọn phiên bản cho benchmark; không trộn thay đổi tuần 7 vào kết quả lịch sử tuần 6.
