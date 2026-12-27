# 104 — Chạy thử hai phiên demo trực tiếp trên ML Studio

**Ngày** 24/12/2026  
**Liên quan roadmap** Tuần 10, chuẩn bị bảo vệ Project III  
**Trạng thái** Đã chạy hai phiên trên web với GPT, tải và kiểm tra cả hai mô hình, đối chiếu bản ghi ngoại tuyến. Thời lượng thuyết trình là dự kiến.

## Kết quả chính

Dùng [Sonar](../docs/defense/bao-ve/du-lieu-demo/01-Sonar.csv) để minh họa cách Agent xử lý phản hồi sau một lần dự báo sai. Tiếp theo, dùng [Iranian Churn](../docs/defense/bao-ve/du-lieu-demo/02-Churn.csv) để cho thấy một cấu hình có Recall cao vẫn có thể báo nhầm quá nhiều. [Kịch bản PDF](../docs/defense/bao-ve/Kich-ban-demo.pdf) có hướng dẫn 5 phút và cách rút còn 3 phút.

| Phiên web | Chỉ số chính | Hồi quy logistic ở ngưỡng 0,50 | Tốt nhất đủ điều kiện sau lượt 8 | Kết quả sau 24 lượt | Thời gian đến nút tải |
| --- | --- | ---: | ---: | ---: | ---: |
| Sonar | Macro-F1 | 0,78618 | 0,85535 | **0,86836** ở lượt 14 | 67,3 giây |
| Churn | Recall, Precision ≥ 0,85 | 0,42963 | 0,88283 | **0,90438** ở lượt 20 | 105,4 giây |

Các số trên là trung bình kiểm định chéo (CV) để chọn cấu hình. Lần tập có một phiên GPT cho mỗi tệp. Hai phiên đều chọn Extra Trees, nhưng dùng ngưỡng lần lượt là 0,55 và 0,40. Cả hai phiên đều chạy ở chế độ **Tìm điểm cao nhất** và **Kiểm chứng từng lượt**. Trên Churn, 0,85 là yêu cầu giả định của đội chăm sóc khách hàng, áp dụng cho Precision trung bình trên CV. Extra Trees ở lượt 4 đã đáp ứng yêu cầu này với Precision 0,85534.

## Công việc và quyết định

### Sàng lọc trước khi chạy GPT

Đã chạy cục bộ [bộ nạp CSV và cách chia của web](../scripts/studio_training.py), tám cấu hình đầu theo thứ tự cố định, 18 ngưỡng cho mỗi cấu hình. Mọi ứng viên được so sánh cùng mục tiêu Macro-F1 trước khi xét các yêu cầu có điều kiện. Thời gian dưới đây chỉ tính phần đo tám cấu hình cục bộ, một luồng tính toán, chưa bao gồm GPT, giao diện hay đóng gói.

| Ứng viên | Số dòng | Macro-F1 lượt 1 | Macro-F1 cao nhất sau 8 lượt | Giây | Nhận xét khi chọn demo |
| --- | ---: | ---: | ---: | ---: | --- |
| Sonar | 208 | 0,78618 | 0,85535 | 1,43 | Chạy nhanh, có nhiều thay đổi cải thiện được điểm |
| Ionosphere | 351 | 0,85582 | 0,94154 | 1,49 | Ít thay đổi ở lượt kế tiếp vượt mốc khởi tạo |
| Iranian Churn | 3.150 | 0,79415 | 0,92277 | 3,33 | Lớp ít mẫu có ý nghĩa thực tế, phù hợp minh họa điều kiện phụ |
| QSAR biodegradation | 1.055 | 0,85467 | 0,86188 | 2,77 | Hai mốc khởi tạo gần nhau |
| Banknote | 1.372 | 0,98818 | 1,00000 | 1,79 | Đã đạt điểm tối đa khi khởi tạo |
| PC4 | 1.458 | 0,76285 | 0,78700 | 2,99 | Mốc ban đầu thấp hơn và đã xuất hiện trong phần so sánh |
| Phoneme | 5.404 | 0,72676 | 0,88787 | 6,30 | Đo tám cấu hình lâu hơn Sonar |
| Spambase | 4.601 | 0,91746 | 0,94829 | 9,18 | Mốc khởi tạo cao, thời gian đo dài nhất trong lần thử |

Cột lượt 1 trong bảng sàng lọc dùng ngưỡng do hệ thống chọn cho Macro-F1. Bảng phiên web ở trên dùng mục tiêu thật của từng phiên và mốc logistic ở ngưỡng 0,50. Tệp Churn giữ nguyên khi đổi mục tiêu.

Để kiểm tra khả năng minh họa bước lập kế hoạch, đã dùng [danh sách thay đổi hợp lệ](../scripts/studio_hypothesis.py) sau lượt 8 của ba bộ triển vọng. Đo độc lập từng thay đổi từ cùng trạng thái, chọn ngưỡng như khi chạy thật và so với phương án tốt nhất trong tám lượt đầu. Sonar có 8/45 thay đổi làm Macro-F1 tăng, Ionosphere có 1/43. Churn có 2/41 thay đổi xếp hạng cao hơn khi yêu cầu Precision ≥ 0,85. Một thay đổi tăng Recall, một thay đổi giữ nguyên Recall và tăng Precision. Những số đếm này mô tả tập lựa chọn ban đầu. Các phép đo riêng không được chuyển cho GPT, cũng không phải xác suất Agent thành công.

### Hai tình huống đã quan sát

- **Sonar.** Lượt 9 đạt 0,85860. Lượt 10 giảm số đặc trưng xét mỗi lần chia từ 7 xuống 5, Macro-F1 giảm còn 0,84268. Lượt 11 quay về mốc 9, xét cả 60 đặc trưng và đạt 0,86677. Cả ba lần giữ ngưỡng 0,55. Xem [dự báo và kết quả ở lượt 11](evidence/104-sonar-11.png) hoặc mở đề xuất gốc để đối chiếu. Lượt 14 giới hạn độ sâu cây ở 10 và đạt 0,86836, cao hơn mốc sau 8 lượt khoảng 0,01301.
- **Churn.** Lượt 8 đạt Recall 90,71% nhưng Precision chỉ 38,15%. Ở lượt 4, cùng một tập dự đoán cho Precision 84,13% tại ngưỡng 0,36 và 85,53% tại ngưỡng 0,40. Lượt 19 chuyển sang cân bằng trọng số lớp. Lượt 20 giới hạn độ sâu ở 20, đạt Recall 90,44% và Precision 85,65%. So với lượt 4, ba lần chia lần lượt phát hiện thêm 13, 9 và 10 khách trong 495 người rời mạng, trung bình 10,67 người. Mức tăng Recall tính trên số chưa làm tròn là 2,15 điểm phần trăm.

## Đầu ra

- [Thư mục chứa đúng hai CSV](../docs/defense/bao-ve/du-lieu-demo/) và [mô tả nguồn, giấy phép, cách chuyển đổi](../docs/DATASETS.md#demo-2412).
- [Kịch bản PDF bốn trang](../docs/defense/bao-ve/Kich-ban-demo.pdf), [bản Markdown](../docs/defense/bao-ve/DEMO.md) và [hai bản ghi trong một tệp HTML ngoại tuyến](../docs/defense/bao-ve/Xem-lai-demo.html). Mở HTML đã tải về bằng trình duyệt. Tệp chỉ dùng để xem lại, không chứa mô hình hay khóa API.
- [Bộ tài liệu bảo vệ](../output/ML-Studio-Bao-ve-18-slide.zip). Nội dung demo nằm trong 02-Demo-truc-tiep. Kịch bản mới thay phần xem lại một phiên mẫu bằng hai lượt tải CSV. Phiên mẫu cũ vẫn có trên web.
- [Dữ liệu đo và các quyết định](evidence/104-live-demo.json) và [mã kiểm tra ngoại tuyến](../scripts/check_studio_live_demo.py). Có thể mở lại trên máy đã chạy qua [Sonar lượt 10](http://127.0.0.1:8765/#run/c569fa3382634e26a8eae5a319e37977/10) và [Churn lượt 8](http://127.0.0.1:8765/#run/b110e59180de49c38555b2ef3b20b5d3/8).

## Kiểm tra và bằng chứng

1. Dùng Chromium điều khiển biểu mẫu ML Studio tại 127.0.0.1:8765. Tải lần lượt đúng hai CSV đã bàn giao, chọn nhãn và điều kiện như trang 1 kịch bản, bấm chạy, chờ xuất mô hình, tải ZIP và kiểm tra đủ 24 điểm trên từng đồ thị. Không ghi nhận lỗi JavaScript. Mỗi phiên gồm 8 lượt đầu và 16 lần gọi gpt-5.4-nano-2026-03-17. Từ lúc bấm chạy đến khi đo xong lượt 9 lần lượt là 11,5 và 7,5 giây.
2. Hai phiên web có trần riêng 0,066 USD mỗi phiên. Chi phí theo usage và chi phí tính vào ngân sách trùng nhau, lần lượt là 0,01236300 và 0,01341635 USD, tổng 0,02577935 USD. Hai phiên lưu riêng trong lịch sử web. Không thay đổi sổ theo dõi của các nghiên cứu trước.
3. Kiểm tra từng ZIP tải qua trình duyệt. Số dòng huấn luyện lần cuối đúng 208 và 3.150. Chạy predict.py với 25 dòng đầu đã bỏ nhãn ở mỗi bộ. Cả 50 nhãn và điểm đều khớp với kết quả huấn luyện lại trực tiếp trên toàn bộ dữ liệu trong sai số cho phép. Đây là kiểm tra chức năng xuất mô hình.
4. Chạy lại từ thư mục gốc bằng lệnh dưới đây. Mã kiểm tra SHA-256 của CSV, dùng lại 16 quyết định đã ghi cho từng phiên, chạy lại đủ 48 lượt và so từng chỉ số, cấu hình gốc, thay đổi, ngưỡng, điểm khi giữ ngưỡng và kết quả xuất. Cả hai phiên trùng kết quả đã lưu. Số lần gọi API bằng 0.

    web/studio/.venv/bin/python -m scripts.check_studio_live_demo

5. Mở HTML khi trình duyệt ngắt mạng, kiểm tra chuyển giữa 48 điểm, nút Trước, Sau và đề xuất gốc. Đối chiếu phần giải thích của từng lượt với phiên thật trong lịch sử. Cả 48 lượt khớp, gồm cảnh báo và số lỗi. Liên kết phiên mẫu dự phòng cũng mở đúng lượt 17.

### Cập nhật hiển thị ngày 26/12/2026

Khi tập ngày 24/12, bộ lọc hiểu nhầm cách viết `max_features 1.0` ở lượt 11 là một số đo. Giá trị 1,0 thực ra cho phép xét cả 60 đặc trưng ở mỗi nút của cây. Bộ lọc hiện đối chiếu giá trị với tham số đã chọn. Với số liệu trong lời giải thích không đối chiếu được, phần dự báo dùng chỉ số đã đăng ký trước khi đo và điểm của lượt gốc. Đề xuất nguyên văn vẫn nằm trong phần đối chiếu. Cảnh báo về chiều thay đổi sai và số ca báo nhầm hoặc bỏ sót tăng vẫn được giữ.

Đã kiểm tra 44 bài kiểm thử Studio, thử với số liệu giả lập ngoài cấu hình và đối chiếu đủ 48 lượt trên web với HTML ngoại tuyến. Cả 64 kết quả kiểm tra lời giải thích trong hồ sơ 092 và 093 vẫn khớp. Mã SHA-256 của trạng thái, mô hình và sổ chi phí của hai phiên giữ nguyên. Không phát sinh cuộc gọi GPT khi kiểm tra giao diện.

## Hạn chế và việc chưa làm

Chọn dữ liệu sau khi khảo sát để minh họa sản phẩm. Mỗi tệp chỉ chạy GPT trực tiếp một lần. Chạy lại ngoại tuyến kiểm tra các quyết định đã lưu, chưa đo độ ổn định khi GPT được quyền chọn lại. Cùng một dữ liệu dùng để so sánh nhiều cấu hình và ngưỡng có thể tạo ước lượng lạc quan. Không dùng các điểm này để kết luận về khách hàng mới hay ưu thế chung của Agent. [Thí nghiệm năm phương pháp](102-targets-and-five-methods.md) có tập kiểm tra riêng.

## Bước tiếp theo

Khi tập nói, ưu tiên một lần đổi hướng trên Sonar và một lần loại phương án có Precision thấp trên Churn. Nếu chỉ có ba phút, chạy Sonar trực tiếp rồi giới thiệu rõ Churn là bản ghi. Để kết luận về khả năng khái quát cần đánh giá riêng trên dữ liệu mới.
