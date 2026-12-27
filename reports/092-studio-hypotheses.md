# 092 · Kiểm chứng từng đề xuất của Agent trên Phoneme

Ngày 15/12/2026 · Tiếp nối phần dùng thử ML Studio của tuần 11 · Đã chạy trên một bộ dữ liệu, giữ 079 làm mặc định.

## Kết quả chính

**GPT tìm được cấu hình tốt nhất của phiên ở lượt 17. Luật đơn giản tìm được cùng cấu hình ở lượt 23.** Cả hai đạt Macro-F1 test 0,88479, cao hơn 0,87652 của bản 079. Cả ba nhánh đều chạy đủ 24 lượt. Tìm ra cấu hình sớm hơn sáu lượt chưa đồng nghĩa với tiết kiệm sáu lượt chạy.

| Cách chọn | Lượt tìm thấy cấu hình cuối | Macro-F1 CV | Macro-F1 test | Lần gọi GPT | USD theo usage |
|---|---:|---:|---:|---:|---:|
| 079, lập kế hoạch theo nhóm | 18 | 0,88118 | 0,87652 | 3 | 0,00231420 |
| GPT chọn từng thay đổi | 17 | 0,88390 | 0,88479 | 16 | 0,01264005 |
| Luật chọn thay đổi hợp lệ đầu tiên | 23 | 0,88390 | 0,88479 | 0 | 0 |

Trên 1.081 mẫu test, cách mới dự đoán đúng 977 mẫu, tăng 10 so với 079. Số mẫu dương bị bỏ sót giảm từ 74 xuống 56, đồng thời số mẫu âm bị báo nhầm tăng từ 40 lên 48. Chi phí tính vào ngân sách bằng chi phí theo usage ở cả hai phiên GPT, dưới trần 0,036 USD mỗi phiên. Chi phí CPU chưa quy đổi ra USD. Chỉ phiên GPT chọn từng thay đổi phát sinh phí mới.

## Công việc và quyết định

Ở 079, GPT chọn hướng sau lượt 8 và 16. Python đã xếp sẵn các lượt trong từng nhóm, nên kết quả lượt 17 chưa thể đổi lựa chọn lượt 18. Chế độ **Kiểm chứng từng lượt** giữ lịch so sánh tám họ ban đầu, sau đó thực hiện ba bước cho mỗi lượt 9–24.

1. Python lấy cấu hình tốt nhất đã đo của tối đa bốn họ còn hướng thử, tạo các phương án chỉ đổi một tham số, kiểm tra tính hợp lệ và loại cấu hình tương đương. GPT nhận điểm kiểm định chéo (CV), số lỗi, kết quả kiểm tra dự báo trước, các thay đổi gần đây và danh sách được phép chọn.
2. GPT chọn một thay đổi, nêu cơ sở, rủi ro và chỉ số dự báo tăng. Studio lưu đề xuất trước khi huấn luyện. Để kiểm tra dự báo, Studio so kết quả với **cấu hình gốc mà GPT chọn**, giữ nguyên ngưỡng phân loại và các lần chia dữ liệu. Lượt ngay trước cung cấp phản hồi, còn cấu hình gốc có thể đến từ một lượt sớm hơn.
3. Studio chọn ngưỡng trên CV để xếp hạng, trả kết quả cho lần quyết định kế tiếp rồi khóa lựa chọn cuối trước khi đo trên test. Nhánh này không gọi GPT để chọn ngưỡng cuối.

## Đầu ra

- Trên máy đã lưu phiên, mở [lượt 12](http://127.0.0.1:8765/#run/37ea7d76af48473d9bcf390ecd845261/12) hoặc [lượt 17](http://127.0.0.1:8765/#run/37ea7d76af48473d9bcf390ecd845261/17). Nút **Dữ liệu GPT nhận và đề xuất gốc** mở số liệu và lựa chọn trước khi đo. Có thể đối chiếu với [phiên 079](http://127.0.0.1:8765/#run/4b2ec6c8e09140f0afcef7c61b0fba39).
- [Bản ghi rút gọn của ba nhánh](evidence/092-phoneme.json) gồm điểm mỗi lượt, yêu cầu đã băm, đề xuất gốc, thay đổi ở cùng ngưỡng, cấu hình thắng và kết quả test. [Bộ lập kế hoạch](../scripts/studio_hypothesis.py) · [Giao diện](../web/studio/hypothesis.js) · [Mã kiểm tra ngoại tuyến](../scripts/check_studio_hypothesis.py).

## Kiểm tra và bằng chứng

Phoneme có 5.404 mẫu, 5 đặc trưng, cột nhãn Class, lớp dương 1. Ba nhánh dùng cùng CSV, seed 42, 4.323 mẫu phát triển, ba lần kiểm định chéo ba phần và cùng tập test. Điểm của cả tám lượt đầu trùng nhau. Hai nhánh mới dùng cùng quy tắc tạo lựa chọn. Nhánh theo luật lấy thay đổi hợp lệ đầu tiên theo thứ tự của bộ sinh, ưu tiên họ có điểm cao nhất còn phương án. Lịch sử khác nhau có thể tạo danh sách khác nhau.

**Trong 16 dự báo tăng Macro-F1, có 3 lần tăng tại cùng ngưỡng và 2 lần đổi cấu hình dẫn đầu.**

| Lượt | Phản hồi và quyết định | Kết quả khi giữ ngưỡng của cấu hình gốc |
|---|---|---|
| 9–11 | Từ Extra Trees lượt 4, tăng số mẫu tối thiểu ở lá từ 1 lên 5, thử lại với 2, rồi thử giới hạn độ sâu ở 20. Mỗi lượt chỉ đổi một tham số so với lượt 4. | Macro-F1 lần lượt giảm 0,04382, 0,01497 và 0,00115. Lượt 11 GPT mô tả nhầm giới hạn độ sâu là tăng độ sâu. Web cảnh báo mâu thuẫn này. |
| 12 | Sau ba kết quả giảm, GPT chuyển sang cho phép mỗi nút xét cả 5 đặc trưng thay vì 2. GPT kỳ vọng giảm bỏ sót. | Ở ngưỡng 0,55, Macro-F1 tăng từ 0,87945 lên 0,88107, tăng ở cả ba lần chia. Precision tăng 0,00165, Recall giữ nguyên. Điểm tăng nhưng dữ liệu chưa ủng hộ giải thích về giảm bỏ sót. |
| 15 | Sau hai lần chỉnh cây thất bại, GPT thử tăng hệ số phạt L2 cho Histogram Gradient Boosting từ 0 lên 0,1. | Tăng 0,00078 so với cấu hình gốc của họ này, vẫn xếp sau Extra Trees. |
| 17 | Lượt 16 tăng số mẫu tối thiểu ở lá làm giảm điểm. GPT quay về Extra Trees lượt 12 và thử cân bằng trọng số hai lớp. | Ở ngưỡng 0,60, điểm tăng 0,00033, tăng ở hai trong ba lần chia. Chọn lại ngưỡng 0,55 tăng thêm 0,00239 lên 0,88390. Phần lớn mức tăng CV ở lượt này đến từ việc đổi ngưỡng. |

Đã phát lại 72 lượt trên CPU bằng các đề xuất đã lưu, khớp các bản ghi CV, kết quả test và mã băm của 19 yêu cầu GPT. Có thể chạy lại từ thư mục gốc với đúng tệp CSV ban đầu bằng `web/studio/.venv/bin/python -m scripts.check_studio_hypothesis ~/Downloads/ML_Studio_Phoneme.csv`. Lệnh này không gọi API.

Đã chạy 24 kiểm thử Studio và [kịch bản trình duyệt](../scripts/check_studio_browser.py) với API mô phỏng ở chiều rộng 1.280 và 375 px. Trên phiên thật, đã kiểm tra chọn đủ 24 điểm, cảnh báo lượt 11, liên kết tới lượt 12 và 17, đề xuất gốc, gói mô hình và khả năng xem lại 079.

## Hạn chế và việc chưa làm

Phoneme đã được xem trước khi cải tiến. Đây là kiểm tra trên một tình huống đã biết. Cách sinh cấu hình và chọn ngưỡng cũng thay đổi so với 079. Nhánh theo luật vẫn dùng kết quả CV để xếp hạng, nên phép so sánh này chưa đo riêng tác dụng của việc cung cấp phản hồi cho GPT. Kiểm tra tự động chỉ chấm chiều biến động của chỉ số được dự báo và cảnh báo một số mâu thuẫn rõ ràng trong lời giải thích.

## Bước tiếp theo

Giữ 079 mặc định. Trước khi đổi, cần so sánh trên dữ liệu mới với cùng quy tắc sinh lựa chọn, chọn ngưỡng và ngân sách. Đo riêng tác dụng của phản hồi bằng cách cho GPT thấy hoặc ẩn kết quả trước, và theo dõi cả tỷ lệ dự báo đúng lẫn chất lượng mô hình cuối.
