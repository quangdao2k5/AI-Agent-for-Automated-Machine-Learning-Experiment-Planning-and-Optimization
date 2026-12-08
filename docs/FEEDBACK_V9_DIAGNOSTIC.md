# Chọn action có cấu trúc — probe v9

## Thay đổi cần kiểm tra

LLM chọn `action_id` thay vì viết lại toàn bộ cấu hình. Python dựng action từ các cấu hình đã thử, lưu tham chiếu và diff, loại cấu hình trùng theo nhận diện số v2 rồi kiểm tra bằng registry. Output vẫn có giả thuyết, lý do, quan sát dự kiến, reflection, kế hoạch tiếp và ID bằng chứng.

Phần quan sát có cấu trúc và action được kiểm chứng; văn bản giải thích tự do vẫn chưa được xác nhận đúng về ngữ nghĩa. Việc chọn action hợp lệ không đồng nghĩa chọn action tốt.

## Danh sách action dùng chung

- Tạo thay đổi đơn trường từ **tất cả cấu hình trong prefix**, không dùng điểm số, trạng thái thành công/thất bại hoặc incumbent để chọn mốc.
- Thử mọi lựa chọn rời rạc của trường tương ứng; giá trị liên tục dùng một nửa/gấp đôi trong miền hợp lệ. Thêm template mặc định của các họ model với class weight hợp lệ.
- Loại cấu hình hiệu dụng đã thử, giữ quy tắc khám phá/đổi họ đang dùng. Giữ thứ tự tạo ổn định, không xếp theo điểm số.
- Cả hai nhánh nhận cùng pool. Với action từ lịch sử, context gửi ID tham chiếu và diff; action template gửi cấu hình template. Python lưu đầy đủ cấu hình thực thi phía ngoài.
- Không gửi điểm số của action vừa đo ở bước CPU, không chọn riêng những action đã biết tốt. Kiểm thử thay toàn bộ metric và trạng thái của lịch sử phải không làm đổi pool hoặc đầu vào nhánh không feedback.

Pool lần lượt có **102, 211, 102, 215, 99, 171** action ở Haberman prefix 9/19, PC1 prefix 9/19, Climate prefix 9/19. Đây là tập hữu hạn cho probe, không bao phủ toàn bộ các tổ hợp trong registry.

## Ma trận và giới hạn

- Sáu trạng thái lịch sử như probe v8; giữ cả hai trạng thái chưa có witness cải thiện, không chỉ chọn bốn trạng thái thuận lợi.
- Hai nhánh có/không feedback × hai lần lặp = **24 quyết định**. Không truyền các đoạn kế hoạch cũ vào bất kỳ nhánh nào.
- Cùng GPT-5 mini, miền hành động, schema, prompt nền, folds và giới hạn output 4.000 token. Thứ tự gọi đổi giữa trạng thái/lần lặp.
- Tối đa hai response mỗi quyết định; không chạy lại để chọn response tốt hơn. Request chưa rõ usage phải dừng để kiểm tra, không gọi lại tự động.
- Các nhánh, hai lần lặp và hai prefix **cùng chia sẻ trần theo dataset**: Haberman 0,089 USD; PC1 0,104 USD; Climate 0,104 USD. Tổng tối đa 0,297 USD, không chuyển phần dư giữa dataset. Đây là hạn mức probe, không thay sáu trần hiện hành.
- Đo cấu hình được chọn bằng cùng chín fold tìm kiếm. Cache phải khớp cấu hình/dataset/seed/folds, lưu checksum nguồn. Không sử dụng test để chọn.

## Tiêu chí khóa trước

Đo số quyết định hợp lệ ngay response đầu, số được chấp nhận sau tối đa hai attempts, ML thành công, CV của đề xuất và mức tăng incumbent `max(0, CV_đề_xuất − incumbent)`. Khi không có cấu hình hoặc ML thất bại, giữ incumbent và ghi lỗi riêng.

Chỉ mở rộng thành nghiên cứu cả phiên khi feedback có mức tăng incumbent trung bình dương, cao hơn nhánh mù và không ít quyết định được chấp nhận hơn nhánh mù. Đây là điều kiện sàng lọc của dự án, không phải kiểm định thống kê. Hai lần lặp giúp nhìn biến động đầu ra nhưng không tương đương thêm dataset độc lập.

## Giới hạn diễn giải

Lịch sử nguồn là lịch sử từ v7 có feedback. Nhánh mù không thấy metric của prefix nhưng vẫn thấy chuỗi cấu hình do một hệ thống có feedback tạo ra. Hai nhánh cùng nhận lịch sử đó, nên chỉ đo **tác dụng thêm của việc cung cấp metric tại cùng một trạng thái**. Chưa phải chứng minh tác dụng feedback trong cả quỹ đạo tự chạy.

Các trạng thái đã dùng phát triển; điểm CPU witness không được đưa vào prompt nhưng đã được người phát triển xem. Vì vậy đây là development probe, chưa phải xác nhận độc lập.

## Truy vết

- [Contract](../artifacts/feedback_v9_probe/contract.json), [policy](../scripts/planning_v9/decision.py), [bộ chạy](../scripts/run_feedback_v9_probe.py).
- [Kiểm thử policy](../tests/test_planning_v9.py), [kiểm thử resume/ngân sách](../tests/test_feedback_v9_probe.py).
- [Bước CPU xác định khả năng cải thiện](../reports/051-attainable-action-neighborhood-results.md).

## Kết quả hoàn tất 21/11/2026

24/24 quyết định hợp lệ ngay response đầu, 24/24 ML thành công. Có feedback cải thiện incumbent 3/12 lần, không feedback 2/12; mức tăng trung bình tương ứng **0,000136 và 0,000474**. Không đạt điều kiện mở rộng. Usage **0,06588530 USD**, trong trần từng case. Xem [báo cáo 052](../reports/052-structured-action-selection-results.md); đây chưa phải kết quả benchmark cả phiên.
