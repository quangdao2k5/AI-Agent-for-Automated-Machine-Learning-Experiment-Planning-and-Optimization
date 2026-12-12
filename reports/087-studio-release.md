# 087 · Từ CSV đến mô hình dùng cho dữ liệu mới

Ngày 12/12/2026. Nghiệm thu Studio sau tuần 10. **Phiên thật dùng GPT‑5.4 nano đã hoàn tất 24 cấu hình, 3 lần gọi và 114 dòng kiểm tra.** Gói mô hình tải từ Chromium cho lại đúng bốn chỉ số và ma trận nhầm lẫn trên CSV kiểm tra đã bỏ nhãn, đảo thứ tự cột. [Số liệu phiên và xác minh dự đoán](../artifacts/studio_release/live.json)

## Kết quả đo trên Breast Cancer của scikit-learn

Dữ liệu gồm 569 hàng và 30 đặc trưng số. Chọn lớp dương malignant, tối đa hóa macro-F1. Đây là phép kiểm tra phần mềm trên dữ liệu mẫu.

| Mốc | Kết quả |
|---|---|
| LR ban đầu | Macro-F1 CV 0,973197 ở ngưỡng 0,5 |
| Sau lượt 8 | GPT chọn LR, kỳ vọng 0,970. Biến thể mới tốt nhất đạt 0,972370. |
| Sau lượt 16 | GPT chuyển sang SVC, kỳ vọng 0,972. Biến thể mới tốt nhất đạt 0,970988, hụt mốc. |
| Kết thúc | Giữ svc_1 đã chạy ở nhóm trước, ngưỡng 0,5. CV 0,973305. Chỉ có một ngưỡng đủ điều kiện để GPT chọn. |
| Test giữ riêng | Macro-F1 0,961911, recall 0,928571, precision 0,975000, accuracy 0,964912. Đúng 110/114 hàng, TP 39, FP 1, FN 3, TN 71. |
| API | Chi phí theo usage và chi phí tính vào ngân sách đều là 0,00221770 USD, trần nhóm A là 0,036 USD. Số liệu theo log. |

Trong nhận xét cuối, GPT so điểm của mô hình cũ với kỳ vọng dành cho biến thể mới. Studio hiện đặt kết quả Python đối chiếu cạnh giải thích để người xem nhận ra khác biệt. [Bản ghi xem lại, không có CSV hay mô hình](../artifacts/studio_release/demo.json) · [Mở bản xem lại khi web chạy](http://127.0.0.1:8765/#demo)

## Gói tải về

[Mã xuất](../scripts/studio_export.py) dựng lại đúng pipeline bằng cấu hình và seed đã khóa, huấn luyện trên 455 hàng phát triển. Chỉ công bố gói khi đọc lại mô hình và tái tạo đúng các chỉ số test. Đối chiếu này không điều chỉnh lựa chọn. [Mã dự đoán](../scripts/studio_predict.py) dùng đúng thứ tự cột, nhãn gốc và ngưỡng, kể cả SVC. Với SVC, điểm là sigmoid của hàm quyết định, chưa hiệu chỉnh xác suất.

Phiên mới hoàn tất có nút tải ZIP gồm mô hình, hướng dẫn, mã dự đoán, tên cột, siêu dữ liệu và phiên bản thư viện. Lịch sử cũ, bản xem lại và các phiên lỗi không có gói tải. Bản ghi JSON vẫn dùng được. Chỉ chạy tệp Python và joblib do mình tạo và tin cậy. Một số mô hình có thể giữ mẫu huấn luyện nên cần giữ gói riêng.

## Kiểm tra và giới hạn

- [Chromium](../artifacts/studio_release/browser.json) kiểm tra phiên 1 và 24 lượt, lịch sử, tải JSON và ZIP, màn hình 1.280 và 375 px. [Bốn ca HTTP](../artifacts/studio_release/http.json) bao gồm lỗi GPT và dừng theo ngân sách. Các ca này mô phỏng GPT, dùng ML thật.
- [Kiểm thử đóng gói](../tests/test_studio_export.py) kiểm tra cả tám họ ở ngưỡng 0,65, nhãn tiếng Việt, thiếu cột, tệp hỏng, chống ghi đè kết quả, khôi phục sau khi gián đoạn.
- Bước còn lại dành cho người dùng là thử đọc một phiên lần đầu và phản hồi về độ dễ hiểu. Một phiên thật trên dữ liệu mẫu chưa chứng minh khả năng khái quát hoặc hiệu quả của feedback.
