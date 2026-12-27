# 103 — Chọn mô hình bằng CV và huấn luyện lại trên toàn bộ CSV

**Ngày** 17/12/2026  
**Liên quan roadmap** Bàn giao ML Studio và bảo vệ Project III  
**Trạng thái** Đã kiểm tra hai chế độ web, gói dự đoán và tài liệu bảo vệ.

## Kết quả chính

Khi người dùng tải CSV mới, ML Studio dùng toàn bộ dữ liệu để so sánh cấu hình bằng kiểm định chéo (CV). Sau khi chọn cấu hình và ngưỡng phân loại, Python huấn luyện lại trên 100% số mẫu rồi xuất mô hình. Trên PC4, mô hình nhận đủ 1.458 dòng. Cả 25 điểm dự đoán đối chiếu từ gói tải về đều khớp trong sai số cho phép với lần huấn luyện riêng trên cùng dữ liệu.

Điểm CV dùng để lựa chọn có thể cao hơn điểm trên dữ liệu mới. Web ghi rõ nguồn của điểm. Các phiên nghiên cứu vẫn dành khoảng 20% dữ liệu để đánh giá độc lập sau khi chọn mô hình. Bảng Macro-F1 so sánh năm phương pháp và số liệu phiên mẫu giữ nguyên.

## Công việc và quyết định

- [Luồng CSV mới](../scripts/studio_training.py) chạy ba lần CV, mỗi lần chia ba phần. Các dòng trùng đặc trưng ở cùng một phần. Trong một lần chia, mỗi dòng được dự đoán đúng một lần khi nằm ngoài phần học. Các cấu hình dùng chung cách chia. Mỗi cấu hình có chín lần huấn luyện để tính CV.
- Điểm hồi quy logistic tại ngưỡng 0,50 dùng để phân nhóm ngân sách. Khi xếp hạng, Python xét 18 ngưỡng trên cùng dự đoán CV, ưu tiên điều kiện phụ rồi tới chỉ số chính. Nếu chưa có cấu hình đạt điều kiện phụ, web báo rõ và ưu tiên điểm điều kiện phụ. Yêu cầu đạt mục tiêu được phép dừng sớm. Chế độ tối đa hóa chọn kết quả tốt nhất đã thử trong phạm vi phiên.
- Khi đạt mục tiêu ngay lượt đầu, bản web mới vẫn dùng ngưỡng tốt nhất của lượt đó. Với lịch nhóm 079, lượt chọn ngưỡng cuối chỉ cho phép các ngưỡng đồng hạng tốt nhất. [Bộ chạy 079 dùng trong nghiên cứu](../scripts/studio_engine.py) vẫn giữ quy tắc cũ. [Quy trình lặp lại nghiên cứu 093](../scripts/studio_hypothesis_study.py) gọi trực tiếp cách chia dữ liệu của nghiên cứu.
- [Máy chủ](../scripts/studio_web.py) và [bộ xuất](../scripts/studio_export.py) lưu số mẫu dùng cho CV và số mẫu đã huấn luyện. Sau khi lưu, hệ thống nạp lại mô hình, đối chiếu điểm dự đoán với mô hình trong bộ nhớ rồi mới cho tải ZIP. Phiên dừng đúng trần có thể xuất kết quả đã chọn. Phiên lỗi không cấp gói mới.
- [Giao diện](../web/studio/app.js) phân biệt điểm CV của CSV mới với điểm kiểm tra độc lập của phiên cũ. Không tính điểm đánh giá trên chính những dòng đã dùng để huấn luyện mô hình cuối.

## Đầu ra

- [PowerPoint](../docs/defense/bao-ve/ML-Studio-Bao-cao-18-slide.pptx) và [PDF](../docs/defense/bao-ve/ML-Studio-Bao-cao-18-slide.pdf) trình bày dữ liệu đầu vào, ví dụ 900 dòng và mô hình tải về ở slide 3–5. Slide 15 giải thích ngưỡng phân loại. Slide 16–17 dành cho thí nghiệm so sánh có tập kiểm tra riêng.
- [Lời trình bày](../docs/defense/bao-ve/Loi-trinh-bay-18-slide.pdf), [kịch bản demo riêng](../docs/defense/bao-ve/Kich-ban-demo.pdf), [báo cáo Project III](../output/pdf/Project3_DKTQuang_20235202_DoiChung.pdf) và [bộ tài liệu bảo vệ](../output/ML-Studio-Bao-ve-18-slide.zip) dùng chung quy trình. Kịch bản nêu rõ lý do bản ghi Bankruptcy có điểm kiểm tra.
- [Hướng dẫn dùng web](../docs/RELEASE.md) và [thiết kế Agent](../docs/AGENT_DESIGN.md) mô tả hai quy trình và trường dữ liệu trong gói xuất.

## Kiểm tra và bằng chứng

[Kết quả kiểm tra ngoại tuyến](evidence/103-studio-full-data.json) ghi số dòng, kết quả HTTP, trình duyệt và đối chiếu giao thức. Các lệnh dưới đây chạy tại thư mục gốc. Kiểm thử trình duyệt cần Playwright và Chromium. Lệnh kiểm tra PC4 dùng nguồn dữ liệu 093 đã lưu cục bộ.

```sh
web/studio/.venv/bin/python -m unittest discover -s tests -p 'test_studio*.py' -q
web/studio/.venv/bin/python -m scripts.check_studio_http
web/studio/.venv/bin/python -m scripts.check_studio_browser
web/studio/.venv/bin/python -m scripts.check_studio_full_data
web/studio/.venv/bin/python -m scripts.check_studio_baseline
web/studio/.venv/bin/python -m scripts.review_studio_079
```

- 43 kiểm thử Studio đạt. [Kiểm thử mới](../tests/test_studio_training.py) đối chiếu gói xuất của cả tám họ với lần huấn luyện độc lập trên đủ 100 dòng Iris hai lớp, kiểm tra dự đoán ngoại tuyến, cách ly mẫu trùng và trường hợp dừng sớm.
- Tám ca HTTP đạt trên hai chế độ. Mỗi chế độ gồm đạt mục tiêu, lỗi đề xuất, dừng theo trần và chạy đủ 24 lượt. Sáu ca có gói tải về đều dùng 100/100 dòng. Hai ca lỗi từ chối xuất. Chromium chạy ở chiều rộng 375 và 1.280 pixel với 19 lần gọi mô phỏng, không có lỗi trang.
- [Kiểm tra trên dữ liệu nghiên cứu](../scripts/check_studio_full_data.py) xác nhận cách chia mới bao phủ đủ các dòng PC4, Pumpkin Seeds và Taiwanese Bankruptcy. Riêng PC4 chạy 24 lượt với quy tắc chọn thay đổi hợp lệ đầu tiên. Kiểm tra 25 điểm dự đoán dùng sai số tương đối 0,000001 và tuyệt đối 0,000000001. Kết quả này kiểm tra tính nhất quán khi xuất mô hình.
- Giao thức 093 khớp bản đã lưu. Kiểm tra 079 xác nhận chín trường hợp và đối chiếu 36 phiên đã ghi. Phiên mẫu Breast Cancer giữ nguyên thứ tự, cấu hình, ngưỡng và điểm kiểm tra. Sau khi nạp lại máy chủ, mã băm của 11 tệp trạng thái cũ giữ nguyên.
- Đã kiểm tra 18 slide có ghi chú, bản PDF trình chiếu, báo cáo 24 trang, lời trình bày ba trang, kịch bản hai trang và 11 tệp trong gói bàn giao. Các slide có nội dung hiển thị thay đổi là 3, 4, 5, 15, 16 và 17.

## Hạn chế và việc chưa làm

Đợt này không gọi GPT thật và không phát sinh chi phí API. Chưa đo mức thay đổi chất lượng dự đoán trên dữ liệu độc lập của mô hình học từ 100% số dòng. Các trần v4 tiếp tục được áp dụng. Số đo ban đầu và nhóm ngân sách của CSV mới có thể thay đổi khi dùng thêm dữ liệu.

## Bước tiếp theo

Khi có dữ liệu mới đã gắn nhãn, có thể dùng gói dự đoán để đo chất lượng độc lập. Khi tái lập bảng so sánh trong báo cáo, dùng bộ chạy nghiên cứu và các phần chia đã lưu.
