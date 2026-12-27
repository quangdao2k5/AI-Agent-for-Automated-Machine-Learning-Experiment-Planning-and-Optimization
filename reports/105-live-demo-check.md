# 105 — Kiểm tra hai phiên demo trực tiếp Sonar và Churn

**Ngày** 26/12/2026  
**Liên quan roadmap** Tuần 10, bảo vệ Project III  
**Trạng thái** Đã chạy hai phiên thật, đối chiếu 48 lượt, kiểm tra mô hình xuất và cập nhật kịch bản.

## Kết quả chính

Cả hai phiên chạy đủ 24 lượt. Mỗi phiên dùng 16 lần gọi GPT-5.4 nano sau 8 lượt khởi tạo. Cả hai đều chọn Extra Trees và cải thiện chỉ số chính so với cấu hình tốt nhất thỏa yêu cầu trong 8 lượt đầu. Tổng chi phí theo usage và chi phí tính vào ngân sách đều là **0,02558840 USD**. Mỗi phiên có trần 0,066 USD.

| Phiên | Mốc sau 8 lượt | Kết quả được chọn trên CV | Ngưỡng | Đến lúc tải được mô hình | Chi phí (USD) |
| --- | --- | --- | ---: | ---: | ---: |
| [Sonar](http://127.0.0.1:8765/#run/eeb4d0d85e40430388395d49c7477c36/10) | Lượt 4, Macro-F1 0,85535 | **Lượt 13**, Macro-F1 **0,86836** | 0,55 | 59,7 giây | 0,01247005 |
| [Churn](http://127.0.0.1:8765/#run/620bbc025173422ba9574273c83547dc/8) | Lượt 4, Recall 0,88283, Precision 0,85534 | **Lượt 22**, Recall **0,90505**, Precision **0,85607** | 0,40 | 93,8 giây | 0,01311835 |

Trên Sonar, lượt 10 giảm số đặc trưng xét tại mỗi nút từ 7 xuống 5. Macro-F1 giảm ở cả ba lần chia. [Lượt 11](evidence/105-sonar-11.png) lấy lại cấu hình ở lượt 9 và xét cả 60 đặc trưng. Điểm tăng từ 0,85860 lên 0,86677 ở cùng ngưỡng 0,55. Lượt 13 giới hạn độ sâu ở 10, đưa mức tăng so với lượt 4 lên 0,01301.

Trên Churn, [lượt 8](evidence/105-churn-8.png) đạt Recall 0,90707 nhưng Precision chỉ 0,38149, dưới mức tối thiểu 0,85. [Lượt 22](evidence/105-churn-22.png) đạt điều kiện. So với lượt 4, ba lần chia lần lượt phát hiện thêm 13, 7 và 13 trong 495 khách rời mạng, trung bình thêm 11 khách. Precision tối thiểu áp dụng cho **trung bình ba lần chia**. Đây là yêu cầu minh họa của người dùng.

## Công việc và quyết định

- Màn hình trước đây có thể mở ở lượt đầu cải thiện thay vì lượt được chọn. Khi mở phiên đã hoàn tất, web nay chọn đúng lượt thắng. Đường dẫn chỉ định lượt và thao tác của người xem vẫn được ưu tiên.
- Thêm hàng **So sánh nhanh**, mốc tốt nhất sau khởi tạo, chênh lệch cuối phiên và lý do xếp nhóm ngân sách. Sonar có 60 đặc trưng. Churn có lớp ít mẫu chiếm 15,71%. Cả hai thuộc nhóm B.
- Web hiển thị đồng thời Recall, Precision và điều kiện ở ngưỡng được chọn. Điểm dưới điều kiện vẫn màu nâu khi bấm vào. Lượt 19 của Churn bằng Recall của lượt 17 và dẫn đầu nhờ Precision cao hơn. Ô điểm nhận dấu phẩy và dấu chấm thập phân.
- Tách dự báo có thể kiểm tra khỏi lời giải thích tự do. Web dựng dự báo từ thay đổi đã chọn, chỉ số GPT dự báo tăng và điểm của cấu hình gốc trước khi đo. Ví dụ ở Churn lượt 22, GPT dùng chữ “tăng” dù cây gốc không giới hạn độ sâu và đề xuất đặt giới hạn 20. Trong **Dữ liệu GPT nhận và đề xuất gốc**, web giữ nguyên câu chữ và ghi rõ điểm mâu thuẫn. Không sửa lịch sử, cấu hình đã chạy hay kết quả đo.
- Số dự báo tăng đúng ở cùng ngưỡng là **3/16** trên Sonar và **7/16** trên Churn. Đây là số lần đo xác nhận hướng dự báo. Việc xếp hạng dùng ngưỡng riêng của từng cấu hình. Số liệu trước khi làm tròn được dùng để tính chênh lệch.

## Đầu ra

- [Sonar CSV](../docs/defense/bao-ve/du-lieu-demo/01-Sonar.csv) và [Churn CSV](../docs/defense/bao-ve/du-lieu-demo/02-Churn.csv), giữ nguyên dữ liệu đã chọn ở [báo cáo 104](104-live-demo-datasets.md).
- [Kịch bản 4 trang](../docs/defense/bao-ve/Kich-ban-demo.pdf), [bản văn bản](../docs/defense/bao-ve/DEMO.md) và [gói bảo vệ](../output/ML-Studio-Bao-ve-18-slide.zip).
- [Số đo và bằng chứng kiểm tra](evidence/105-live-demo.json), gồm mã phiên, SHA-256, thông số, kết quả theo lượt, thứ tự, thời gian và chi phí.
- [Biểu mẫu](../web/studio/index.html), [hiển thị và xếp hạng](../web/studio/app.js), [dự báo và phản hồi](../web/studio/hypothesis.js), [màu trên biểu đồ](../web/studio/app.css) và [kiểm thử giao diện](../scripts/check_studio_browser.py).

## Kiểm tra và bằng chứng

1. Tạo lại CSV từ các nguồn cục bộ theo [quy trình chọn dữ liệu](../docs/DATASETS.md#demo-2412), đối chiếu từng byte và SHA-256. Không có giá trị thiếu. Sonar có 208 mẫu riêng biệt. Churn có 3.150 dòng, 2.826 nhóm đặc trưng, trong đó 22 nhóm có cả hai nhãn. Giữ nguyên các dòng này và kiểm tra từng lần chia để đảm bảo các dòng cùng nhóm không nằm ở cả phía học và phía đánh giá.
2. Kéo trực tiếp từng CSV lên web bằng Chromium, chọn đúng nhãn, lớp dương, mục tiêu và chế độ. Bấm chạy một lần mỗi tệp. Tải JSON và ZIP. Đối chiếu 32 bản ghi chi phí với số lần gọi, usage và ngân sách của hai phiên. Hai phiên này đã hoàn tất trước khi chỉnh giao diện.
3. Dùng [quy trình CV của web](../scripts/studio_training.py) và [bộ tính điểm](../scripts/studio_engine.py) để đo lại 48 cấu hình với 3 cách chia × 3 phần, tổng cộng 432 lần huấn luyện. Xét lại 18 ngưỡng mỗi lượt, 864 cặp cấu hình và ngưỡng. Kiểm tra điểm ở ngưỡng được chọn bằng scikit-learn và đối chiếu xếp hạng, giá trị ràng buộc, 32 lựa chọn trong danh sách cho phép, thay đổi đúng một tham số, số ca báo nhầm và bỏ sót ở ngưỡng gốc. Các phép đối chiếu đều đạt.
4. ZIP tải qua web trùng với ZIP của phiên tương ứng. Kiểm tra cấu hình, cột đầu vào, lớp dương, ngưỡng và số dòng huấn luyện. Chạy predict.py với các đặc trưng đã bỏ nhãn theo thứ tự gốc rồi đảo thứ tự cột. Cả 3.358 dòng ở mỗi cách đều khớp nhãn và khớp điểm trong sai số cho phép với mô hình huấn luyện lại trực tiếp trên 100% dữ liệu. Khi thiếu cột, cả hai gói đều báo lỗi và không tạo kết quả.
5. Sau khi sửa giao diện, kiểm tra từng lượt ở độ rộng 1.440, 1.280 và 375 px trên Chromium. Đối chiếu 48 cấu hình và 32 đề xuất gốc. Kiểm tra nút so sánh, chuyển lượt, lịch sử, tải lại trang và liên kết trực tiếp. Kiểm tra riêng 48 trạng thái tiến độ dựng từ kết quả đã đo. Không có lỗi JavaScript, tràn ngang trang hay thông báo ẩn nhận định trong phần trình bày. Khi thử lại biểu mẫu, chặn yêu cầu tạo phiên và đối chiếu nội dung gửi đi để tránh phát sinh thêm chi phí.
6. Kiểm tra tiếp 48 lượt bằng WKWebView trên macOS ở độ rộng 1.512 px, gồm chuyển lượt, điều kiện phụ, định dạng số và sự hiện diện của hai liên kết tải. 41 kiểm thử Python thuộc nhóm test_studio đã chạy đều đạt. Hai kiểm tra trình duyệt riêng về phân nhóm và câu dự báo cũng đạt.
7. Kiểm tra nội dung, hiển thị bốn trang PDF và liên kết hai phiên. Gói ZIP có 14 mục, chỉ thay kịch bản Markdown và PDF. Hai CSV trong gói khớp với tệp đã tải lên web.

## Hạn chế và việc chưa làm

- Hai phiên đo ngày 26/12 dùng cùng dữ liệu với lần tập ngày 24/12. Thứ tự đề xuất đã khác. Điểm và thời gian trong kịch bản là kết quả lần tập. Các bước tiếp theo của GPT và độ trễ API có thể thay đổi.
- Các chỉ số là điểm CV dùng để chọn mô hình. Việc dùng lại đặc trưng huấn luyện để kiểm tra tệp xuất chỉ xác nhận tính nhất quán của phần mềm. Cần dữ liệu độc lập để ước lượng hiệu quả triển khai.
- Trình kiểm tra phát hiện dấu hiệu lẫn chiều thay đổi trong lời gốc ở 2 lượt Sonar và 7 lượt Churn. Đây là cờ cần đối chiếu, không đồng nghĩa cả 9 lượt đều sai. Lời tự do của GPT vẫn có thể sai. Các giới hạn và số đo trên màn hình chính lấy từ bản ghi cấu trúc.
- Đã chạy GPT thật bằng Chromium. WebKit được kiểm tra trong một cửa sổ riêng, không thao tác trên tab Safari của người dùng. Không thử phương án mất mạng theo yêu cầu. Tệp xem lại trong gói vẫn là bản ngày 24/12. Đường dẫn hai phiên ngày 26/12 cần máy chủ và lịch sử cục bộ của máy này.

## Bước tiếp theo

Trước khi chiếu, mở mới hai tab [ML Studio](http://127.0.0.1:8765/#new). Chạy Sonar trước rồi chạy Churn khi phiên đầu hoàn tất. Dùng các nút so sánh và kết quả trên màn hình để trình bày nếu thứ tự đề xuất khác lần tập.
