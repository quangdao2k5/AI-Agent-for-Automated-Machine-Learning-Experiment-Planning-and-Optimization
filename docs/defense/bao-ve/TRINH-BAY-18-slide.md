# ML Studio · Lời trình bày theo slide

Thời lượng gợi ý 7 phút. Phần trình bày kết thúc ở slide 18. Các mốc thời gian dùng để tập nói.

## Slide 1–2   ·   0:00–0:40   ·   Bài toán

Em là Đào Kiều Thịnh Quang. Trong Project III, em xây dựng ML Studio để tự động lập kế hoạch và tối ưu các thí nghiệm học máy.

Sau khi thử vài mô hình, người làm học máy thường phải quyết định nên tinh chỉnh mô hình đang dẫn đầu hay dành những lượt còn lại cho một lựa chọn khác. Em muốn hệ thống tự đưa ra quyết định này và lưu lại căn cứ để người dùng có thể kiểm tra.

## Slide 3   ·   0:40–1:05   ·   Yêu cầu và đầu ra

Người dùng cung cấp một bảng dữ liệu có nhãn hai lớp. Họ có thể yêu cầu tìm điểm cao nhất hoặc dừng khi đạt một mức cụ thể. Ví dụ, người dùng muốn phát hiện nhiều trường hợp bất thường nhưng cũng cần hạn chế cảnh báo nhầm. Khi đó họ có thể tối đa hóa Recall và đặt thêm mức Precision tối thiểu.

Người dùng nhận mô hình đã học trên toàn bộ tệp, ngưỡng phân loại, điểm kiểm định chéo và nhật ký từng quyết định.

## Slide 4–5   ·   1:05–1:50   ·   Chọn cấu hình và huấn luyện lại

**Ở giai đoạn 1, em dùng kiểm định chéo (CV) để chọn cấu hình.** Giả sử em chia đều 900 dòng thành ba phần. Mỗi lần, mô hình học trên 600 dòng và dự đoán 300 dòng còn lại. Em lần lượt đổi phần cần dự đoán rồi ghép đủ 900 dự đoán để tính điểm.

Em lặp lại với hai cách chia mới và lấy điểm trung bình của ba lần để chọn cấu hình và ngưỡng phân loại phù hợp nhất với mục tiêu.

**Ở giai đoạn 2, em giữ nguyên thuật toán, siêu tham số và ngưỡng phân loại.** Vì mỗi mô hình trước đó chỉ học 600 dòng, em huấn luyện một mô hình mới từ đầu trên cả 900 dòng. Khi học lại với đầy đủ dữ liệu, mô hình có thể thay đổi trọng số hoặc quy tắc phân nhánh. Đây là mô hình người dùng tải về.

## Slide 6–7   ·   1:50–2:30   ·   Phân công giữa GPT và Python

Một phiên có tối đa 24 lượt. Tám lượt đầu, Python thử tám họ mô hình, bắt đầu bằng hồi quy logistic. Từ lượt 9, GPT chọn hướng tinh chỉnh dựa trên kết quả đã đo.

Trong ML Studio, GPT nhận mục tiêu, danh sách lựa chọn và số đo tổng hợp. Dữ liệu gốc vẫn ở máy người dùng. Python loại các cấu hình trùng, kiểm tra đề xuất và ngân sách rồi mới huấn luyện. Sau đó Python gửi lại kết quả cho lần quyết định tiếp theo.

---

# Ngân sách và lựa chọn mô hình lập kế hoạch

## Slide 8   ·   2:30–2:55   ·   Sáu nhóm ngân sách

Em chọn cột theo dữ liệu và hàng theo mục tiêu. Chẳng hạn, để tăng từ 0,80 lên 0,85, ta cần tăng 0,05 trên 0,20 điểm còn lại, tức 25%. So với hai mốc trong bảng, 25% là mức tăng nhỏ ở A nhưng là mức tăng lớn ở B.

## Slide 9   ·   2:55–3:20   ·   Hai mốc 40,96% và 24,87%

Em tính tỷ lệ cần tăng cho 18 mục tiêu trên 4 bộ dữ liệu hiệu chỉnh. Với từng bộ, em lấy trung vị. Chẳng hạn, trên Breast-w, giá trị ở giữa ba tỷ lệ là 16,72%.

Mỗi nhóm có hai bộ nên trung vị của nhóm là trung bình của hai giá trị đó. Em thu được 40,96% cho A và 24,87% cho B. Cách này giúp mỗi bộ có trọng số như nhau.

## Slide 10   ·   3:20–3:35   ·   Trần chi phí API

Qua 54 phiên, em chọn trần thấp nhất đáp ứng ít nhất 80% yêu cầu từng nhóm khi tính đều theo bộ dữ liệu. Với ví dụ 25%, trần là 0,011 USD ở A và 0,027 USD ở B.

## Slide 11   ·   3:35–4:05   ·   Cách đặt mốc và chấm Agent

Để biết mục tiêu có thể đạt được, em chạy lại các cấu hình đã công bố trên OpenML với cùng dữ liệu và cách chia CV như Agent. Mỗi điểm Macro-F1 khác nhau cao hơn điểm của hồi quy logistic trở thành một mốc.

Trên Breast-w, Agent vượt mốc KNN 0,00491 điểm nhưng còn thiếu 0,00045 điểm so với mốc Extra Trees. Như vậy Agent đạt một trong hai yêu cầu.

**Nếu thầy hỏi vì sao cùng một phiên có hai trần.** Breast-w có ô thiếu nên thuộc B. Hai mốc cần tăng 14,09% và 30,25% phần còn lại đến 1. Hai tỷ lệ nằm ở hai phía của 24,87%, tương ứng với hai trần 0,012 và 0,027 USD.

## Slide 12   ·   4:05–4:30   ·   Cách tính điểm

Mỗi mô hình chạy 24 phiên trên 8 bộ dữ liệu. Bộ chấm xét 39 mục tiêu đạt ngưỡng và 24 yêu cầu tối đa hóa. GPT không thấy điểm đích hay cấu hình tham chiếu.

Tỷ lệ đạt ngưỡng chiếm 50 điểm, mức cải thiện chiếm 30 điểm và tỷ lệ đề xuất được huấn luyện chiếm 20 điểm. Nano đạt trung bình 86,11% trên bốn nhóm đạt ngưỡng, tương ứng 43,06 trên 50 điểm.

## Slide 13   ·   4:30–4:50   ·   Lý do chọn GPT-5.4 nano

Nano đạt ít hơn GPT-5 mini một mục tiêu nhưng có điểm cải thiện và thực thi cao hơn, dẫn đầu với 74,33 điểm. Ban đầu em chọn mini vì điểm trung bình trên bộ Raisin nhỉnh hơn. Khi API của mini trả lỗi 404, em chuyển sang nano.

---

# Từ quyết định của Agent đến kết quả kiểm tra

## Slide 14–15   ·   4:50–5:35   ·   Kiểm chứng từng lượt

Sau tám lượt đầu, Python chọn tối đa bốn họ có điểm CV tốt nhất còn phương án hợp lệ. GPT chọn một cấu hình gốc, đề xuất đổi một tham số và dự báo kết quả trước khi thử.

Để biết thay đổi tham số có tác dụng gì, Python giữ nguyên ngưỡng của cấu hình gốc. Ngưỡng là mốc chuyển điểm dự đoán thành nhãn. Chẳng hạn, điểm 0,42 được xếp dương ở ngưỡng 0,40 và âm ở ngưỡng 0,50.

Khi chọn mô hình, Python thử 18 ngưỡng trên cùng các dự đoán, rồi chọn cặp cấu hình và ngưỡng có điểm CV tốt nhất trong số các phương án thỏa yêu cầu.

## Slide 16   ·   5:35–6:05   ·   Cách so sánh

Riêng để so sánh năm phương pháp, em giữ khoảng 20% mỗi bộ dữ liệu cho lần chấm cuối. Cả năm đều tìm mô hình trên 80% còn lại, có 24 lượt và cùng tám cấu hình đầu.

Random Search lấy mẫu ngẫu nhiên. Optuna TPE ưu tiên cấu hình dựa vào điểm đã đo. Agent theo nhóm lập kế hoạch cho tám lượt một lần. Ba cách này chọn từ 40 cấu hình cố định. Hai cách còn lại cập nhật danh sách sau mỗi lượt. Theo luật thì lấy thay đổi hợp lệ đầu tiên, còn ML Studio để GPT chọn dựa trên phản hồi.

## Slide 17   ·   6:05–6:40   ·   Đọc kết quả

Macro-F1 trung bình của ML Studio trên tập kiểm tra là 0,82732, cao nhất trong năm phương pháp và hơn phương pháp theo luật 0,00891 điểm. ML Studio đứng đầu trên PC4 và Taiwanese Bankruptcy. Random Search đứng đầu trên Pumpkin Seeds.

Trên bài toán phá sản, so với phương pháp theo luật, ML Studio giảm số báo nhầm từ 37 xuống 27 nhưng tăng số bỏ sót từ 14 lên 16. Vì vậy khi chọn chỉ số cần xem người dùng quan tâm đến loại sai số nào.

**Nếu thầy hỏi về điều kiện so sánh.** Cả hai Agent đều dùng GPT-5.4 nano. Em chạy bổ sung Random Search và Optuna TPE sau khi đã có kết quả ba phương pháp kia, giữ nguyên tập kiểm tra, cách chia CV và tám cấu hình đầu. Mức chênh lệch tính từ điểm gốc trước khi làm tròn.

## Slide 18   ·   6:40–7:00   ·   Kết luận

Đóng góp của em là giúp người dùng tìm mô hình và kiểm tra từng quyết định. ML Studio hiện chỉ hỗ trợ phân loại nhị phân. Em muốn mở rộng sang phân loại đa lớp, chẳng hạn xếp rủi ro doanh nghiệp thành ba mức thấp, trung bình và cao. Với hồi quy, hệ thống có thể dự đoán doanh thu năm tới.
