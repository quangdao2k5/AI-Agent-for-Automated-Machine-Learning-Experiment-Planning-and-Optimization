# Demo ML Studio trong 5 phút

**Sonar** cho thấy Agent làm gì khi một thay đổi khiến điểm giảm. **Churn** cho thấy vì sao mô hình tìm được nhiều khách sắp rời mạng nhất vẫn có thể bị loại.

## Trước khi chia sẻ màn hình

Mở [ML Studio](http://127.0.0.1:8765/#new) trong hai tab mới. Nếu chưa mở được trang, chạy lệnh dưới đây từ thư mục gốc dự án. Để Terminal chạy ở nền và giữ kín khóa API.

    web/studio/.venv/bin/python -m scripts.studio_web

Đặt thư mục **du-lieu-demo** cạnh cửa sổ trình duyệt. Kéo [01-Sonar.csv](du-lieu-demo/01-Sonar.csv) vào tab 1, [02-Churn.csv](du-lieu-demo/02-Churn.csv) vào tab 2. Giữ tất cả các cột. Có thể điền trước hai tab. Chỉ chạy Churn sau khi Sonar hoàn tất.

| Trường trên web | 01-Sonar.csv | 02-Churn.csv |
| --- | --- | --- |
| Số dòng và số cột kể cả nhãn | 208 × 61 | 3.150 × 12 |
| Cột nhãn | Class | Churn |
| Lớp dương | Mine | 1 |
| Chỉ số chính | Macro-F1 | Recall |
| Điều kiện cho chỉ số thứ hai | Tắt | Bật · Precision |
| Điểm tối thiểu | Không cần nhập | 0,85 hoặc 0.85 |

Cả hai tab chọn **Tìm điểm cao nhất** và **Kiểm chứng từng lượt**. Khi thầy muốn xem thao tác từ đầu, kéo lại từng tệp rồi kiểm tra cột nhãn và lớp dương trước khi bấm **Chạy thực nghiệm**.

## Canh giờ theo lần chạy trực tiếp ngày 26/12/2026

**Sonar** mất khoảng 60 giây, **Churn** khoảng 94 giây từ lúc bấm chạy đến khi có nút tải mô hình. Mỗi phiên đã đo 24 cấu hình, gồm 8 lượt khởi tạo và 16 lượt do GPT đề xuất. Tổng chi phí tính vào ngân sách là **0,02559 USD**.

Khi đã có kết quả từ GPT, dùng hàng **So sánh nhanh** phía trên đồ thị. Đọc số lượt và điểm trong phiên đang chạy. Các số ở hai trang sau thuộc lần tập. Thứ tự và kết quả có thể thay đổi.

> “Em sẽ chạy hai yêu cầu khác nhau. Đầu tiên, em kiểm tra cách Agent dùng phản hồi để thử hướng mới. Sau đó, em đặt thêm điều kiện để giới hạn số cảnh báo nhầm.”

---

# Sonar · Sau một dự báo sai

**0:00–1:50**  ·  So sánh hai đề xuất cùng lấy lượt 9 làm mốc trong lần tập. Mở [lượt 10 trong lần tập](http://127.0.0.1:8765/#run/eeb4d0d85e40430388395d49c7477c36/10) nếu muốn tập thao tác trước buổi báo cáo.

## 0:00–0:20  ·  Chạy phiên đầu

Ở tab 1, kiểm tra **Class · Mine · Macro-F1**, tắt điều kiện phụ. Bấm **Chạy thực nghiệm**.

> “Mỗi dòng có 60 số đo tín hiệu phản xạ. Trong 208 mẫu có 111 mẫu từ vật kim loại và 97 mẫu từ đá. Em dùng Macro-F1 để hai lớp có trọng số bằng nhau.”

## 0:20–0:45  ·  Lấy mốc trước khi Agent can thiệp

Khi có lượt 9, bấm **Tốt nhất sau 8 lượt**. Trong lần tập, hồi quy logistic đạt 0,78618 ở ngưỡng 0,50. Extra Trees dẫn đầu ở lượt 4 với **0,85535**.

> “Tám lượt đầu do Python chạy theo lịch cố định. Em lấy kết quả tốt nhất trong tám lượt này làm mốc để xem phần tìm kiếm tiếp theo cải thiện được bao nhiêu.”

## 0:45–1:25  ·  Đọc phản hồi và quyết định tiếp theo

Bấm **Dự báo sai**, đọc dòng so sánh ở cùng ngưỡng rồi bấm **Sau**. Chỉ vào **Quyết định sau phản hồi**. Trong lần tập, ba lượt dưới đây đều dùng ngưỡng 0,55.

| Lượt | Extra Trees xét bao nhiêu đặc trưng ở mỗi nút? | Macro-F1 |
| --- | --- | --- |
| 9 | Xét 7 trong 60 đặc trưng | 0,85860 |
| 10 | Từ lượt 9, giảm từ 7 xuống 5 | 0,84268 |
| 11 | Quay lại lượt 9, thử cả 60 | 0,86677 |

> “Khi giảm từ 7 xuống 5 đặc trưng, điểm giảm ở cả ba lần chia, trái với dự báo của Agent. Agent quay lại cấu hình ở lượt 9 và thử xét cả 60 đặc trưng. Lượt 11 tăng điểm ở hai trong ba lần chia và vượt mốc của lượt 9.”

## 1:25–1:50  ·  Chốt kết quả và chuyển tab

Cuộn lên **Cấu hình đã chọn** khi phiên hoàn tất. Trong lần tập, lượt 13 giới hạn độ sâu cây ở 10. Bấm **Tải mô hình (.zip)** và chuyển sang tab Churn.

> “Macro-F1 tăng từ 0,85535 lên 0,86836, tức tăng 0,01301. Hệ thống giữ kết quả tốt nhất qua 24 lượt rồi huấn luyện lại trên đủ 208 dòng.”

---

# Churn · Vì sao loại lượt có Recall cao?

**1:50–5:00**  ·  Giả sử nhà mạng cần tìm nhiều khách có khả năng rời mạng nhưng chỉ muốn gọi khi ít nhất 85% số cảnh báo là đúng. Mở [lượt 8 trong lần tập](http://127.0.0.1:8765/#run/620bbc025173422ba9574273c83547dc/8) để tập so sánh.

## 1:50–2:15  ·  Chạy phiên có điều kiện phụ

Ở tab 2, chọn **Churn · 1 · Recall**. Bật điều kiện cho chỉ số thứ hai, chọn **Precision** rồi nhập **0,85**. Kiểm tra **Tìm điểm cao nhất** và bấm **Chạy thực nghiệm**.

> “Trong 3.150 khách có 495 người rời mạng. Recall cho biết trong số người thực sự rời mạng, hệ thống tìm ra bao nhiêu. Precision cho biết trong số người được cảnh báo, bao nhiêu người thực sự rời mạng.”

## 2:15–3:10  ·  So sánh lượt 8 với lượt 4

Bấm chấm nâu ở **lượt 8**, rồi bấm **Tốt nhất sau 8 lượt**. Đọc cả hai chỉ số ngay dưới đồ thị. Đường xanh chỉ nối các mức Recall tốt nhất đã đạt điều kiện.

| Cấu hình khi tập | Recall | Precision | Đủ 85%? |
| --- | --- | --- | --- |
| Lượt 8 · Gaussian NB | 90,71% | 38,15% | Không |
| Lượt 4 · Extra Trees | 88,28% | 85,53% | Có |
| Lượt 22 · Extra Trees | 90,51% | 85,61% | Có |

> “Lượt 8 tìm được nhiều khách rời mạng, nhưng cứ 100 cảnh báo thì có khoảng 62 cảnh báo sai. Lượt 4 có Recall thấp hơn nhưng đủ Precision. Đây là mốc cần vượt sau khởi tạo.”

## 3:10–4:10  ·  Kiểm tra điều kiện khi đổi cấu hình

Khi phiên hoàn tất, bấm **Được chọn** hoặc đọc **Cấu hình đã chọn** ở đầu trang. Trong lần tập, lượt 22 lấy lượt 19 làm gốc, đổi độ sâu tối đa từ không giới hạn sang 20 và giữ ngưỡng 0,40.

> “Sau khi thử thêm, Recall tăng từ 0,88283 ở lượt 4 lên 0,90505. Trung bình mỗi lần chia, mô hình phát hiện thêm 11 trong 495 khách rời mạng, với Precision vẫn trên 85%.”

## 4:10–5:00  ·  Cho xem đầu ra

Cuộn lên **Cấu hình đã chọn**. Chỉ dòng **3.150/3.150 mẫu**. Bấm **Tải mô hình (.zip)** và chỉ nút **Tải bản ghi phiên (.json)**.

> “Người dùng nhận mô hình đã học trên toàn bộ dữ liệu và có thể xem lại từng quyết định. Đây là điểm dùng để chọn mô hình. Muốn biết hiệu quả trên khách mới, em cần đo riêng trên dữ liệu mới.”

---

# Khi thầy hỏi về kết quả

**Đọc theo phiên đang chiếu.** Mốc của cả phiên là cấu hình tốt nhất thỏa yêu cầu trong 8 lượt đầu. Khi xem một đề xuất riêng, mốc là lượt gốc ghi dưới đề xuất đó.

## Nếu phiên mới khác lần tập

**Không trùng số lượt.** Bấm **Dự báo sai** rồi **Sau** để xem Agent giữ hay đổi hướng. Nếu không có nút này, chọn một lượt từ lượt 9 có kết quả và mở lượt tiếp theo. Đọc tham số, mốc so sánh và kết quả hiện trên màn hình.

**Điểm không tăng.** “Các đề xuất sau khởi tạo chưa vượt mốc ban đầu. Hệ thống giữ cấu hình tốt nhất đã đo.” Nếu chưa có lượt đủ điều kiện, nêu rõ chỉ số còn thiếu. Nếu phiên đang chạy, gọi kết quả hiện tại là tạm thời.

**Chỉ có 3 phút.** Chuẩn bị sẵn hai biểu mẫu. Bấm chạy Sonar ngay, giải thích mốc khởi tạo và một lần đổi hướng. Khi có nút tải, chạy Churn ngay. So sánh lượt 8 và 4 trong lúc chờ rồi chốt theo kết quả hiện trên web.

## Bốn câu dễ gặp

**Agent có cần dự báo đúng mọi lượt?** GPT chọn một thay đổi và dự báo một chỉ số sẽ tăng. Python đo lại ở cùng ngưỡng. Đề xuất sai vẫn cho phản hồi và không làm mất cấu hình đang dẫn đầu. Trong lần tập, số dự báo tăng đúng là 3/16 trên Sonar và 7/16 trên Churn.

**Vì sao có lúc lời GPT khác cấu hình?** Mỗi lựa chọn có mã gắn với đúng một thay đổi. Python chạy theo mã đó. Mục **Dữ liệu GPT nhận và đề xuất gốc** giữ nguyên lời giải thích để đối chiếu. Ví dụ ở Churn, lượt 22 đặt giới hạn độ sâu 20 cho cây trước đó không giới hạn, dù lời GPT mô tả là tăng.

**0,85 và 0,40 khác nhau thế nào?** 0,85 là Precision trung bình tối thiểu trên kiểm định chéo (CV). 0,40 là ngưỡng phân loại ở lượt được chọn. Python thử 18 ngưỡng trên cùng các dự đoán. Một điểm 0,42 cho nhãn dương ở ngưỡng 0,40 và nhãn âm ở 0,50.

**Vì sao huấn luyện lại trên 100% dữ liệu?** Mỗi cấu hình được đánh giá bằng 3 cách chia, mỗi cách có 3 phần. Mỗi lần, mô hình học trên hai phần rồi dự đoán phần còn lại. Sau khi chọn cấu hình và ngưỡng, hệ thống giữ hai lựa chọn đó và học lại từ toàn bộ mẫu để xuất một mô hình cho người dùng.

## Nguồn dữ liệu

[Sonar, Sejnowski và Gorman, 1988](https://doi.org/10.24432/C5T01Q) qua [OpenML 40](https://www.openml.org/d/40). [Iranian Churn, 2020](https://doi.org/10.24432/C5JW3Z) bỏ Status và Customer Value để tránh phụ thuộc vào trạng thái tài khoản và giá trị tổng hợp. Hai bộ dữ liệu UCI giữ nguyên số dòng và nhãn, theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
