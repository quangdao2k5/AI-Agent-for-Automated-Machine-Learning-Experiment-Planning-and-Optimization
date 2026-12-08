# 076 — Khôi phục mã nguồn, cài lại Studio và sửa trạng thái phiên

Ngày 08/12/2026 · Nối tiếp rà soát sau tuần 10

## Kết quả chính

**437/437 test đạt** trong môi trường Python mới, gồm 434 test cũ và 3 test hồi quy mới. Qua HTTP, một tệp CSV Iris đi qua đủ bốn đường chạy dưới đây. Hai tình huống lỗi và trần được tạo có chủ đích tại lớp gọi GPT. Phần chia dữ liệu, huấn luyện, tính điểm và lưu kết quả đều chạy thật.

| Yêu cầu và tình huống | Cấu hình đã đo | Accuracy CV / test | Lịch sử và chi tiết phiên |
| --- | ---: | ---: | --- |
| Accuracy ≥ 0,80, LR đạt ngay | 1 | 0,9708 / 0,8000 | Hoàn tất, đạt mục tiêu trên CV |
| Tìm điểm cao nhất, bộ đề xuất gặp lỗi sau 8 cấu hình | 8 | 0,9708 / 0,8000 | Gián đoạn, vẫn mở được kết quả |
| Tìm điểm cao nhất, bộ kiểm soát từ chối lần gọi kế tiếp theo trần | 8 | 0,9708 / 0,8000 | Dừng theo trần API |
| Tìm điểm cao nhất, ba phản hồi GPT giả lập hợp lệ | 24 | 0,9833 / 0,8500 | Hoàn tất, có đủ 3 quyết định |

Iris trong lần kiểm tra này gồm 100 mẫu versicolor và virginica, lớp dương là virginica. Có 20 mẫu test. Ở phiên đủ 24 cấu hình, số lựa chọn thực sự ở ba mốc lần lượt là 8, 16 và 4. Chi phí API của bốn ca là **0 USD**. Các điểm Iris kiểm tra việc vận hành sản phẩm. [Kết quả máy đọc được](../artifacts/studio_reliability/http.json) · [Bộ kiểm tra HTTP](../scripts/check_studio_http.py)

## Công việc và quyết định

- Bộ chạy lịch sử cài bộ phân tích phản hồi và hàm kiểm tra riêng vào tiến trình của nó. Các test gọi trực tiếp bộ chạy này nay hoàn trả hai hàm sau mỗi lần kiểm tra, kể cả khi test lỗi. Cặp test tối thiểu từng làm hỏng resume đã qua theo đúng thứ tự gây lỗi. Hợp đồng và mã của các phiên nghiên cứu đóng băng vẫn kiểm tra được. Khi dùng bộ chạy lịch sử, tiếp tục chạy CLI trong tiến trình riêng. [Test benchmark](../tests/test_main_benchmark.py) · [Test bộ chạy cũ](../tests/test_grounded_runtime.py)
- Studio ghi mã nguyên nhân dừng ngay tại vị trí xảy ra và duy trì trạng thái đang chạy cho tới khi chấm xong test. Phiên dừng sớm vẫn trả cấu hình, CV và điểm test đã đo nếu hoàn thành bước đánh giá cuối. Với bản ghi cũ có nhãn hoàn tất và lý do dừng do lỗi/trần, khi đọc lịch sử hoặc chi tiết, web hiển thị đúng trạng thái mà vẫn giữ nguyên tệp gốc. [Điều phối phiên](../scripts/studio_engine.py) · [Đọc phiên](../scripts/studio_web.py)
- Với quyết định mới, Studio lưu danh sách lựa chọn và toàn bộ số đo trong yêu cầu cùng với lời giải thích. Người xem có thể mở từng quyết định để đối chiếu cả những phương án còn lại. Bản ghi cũ chỉ hiện phần có dữ liệu. [Giao diện](../web/studio/app.js) · [Test hồi quy](../tests/test_studio_engine.py)
- Tạo bộ cài riêng cho Studio, kế thừa các phụ thuộc lõi và khóa thêm tiktoken 0.14.0. Đã cài 50 gói vào môi trường trống và chạy bộ test ở trên. Lockfile gốc tiếp tục phục vụ các hợp đồng nghiên cứu. [Bộ cài](../web/studio/pyproject.toml) · [Lockfile Studio](../web/studio/uv.lock) · [Lệnh chạy](../README.md)

## Khôi phục và kiểm tra

Mốc Git cục bộ trước khi sửa là `57d31c9b`, gồm 513 tệp mã, cấu hình, tài liệu và minh chứng cần để mở demo Maternal. Kho bằng chứng nghiên cứu và dữ liệu phục vụ test lịch sử được sao lưu riêng trên máy tại `results/local-backups/research-57d31c9b.tar.gz`, dung lượng 190.132.750 byte. SHA-256 là `6d019135b933dd1e4f8ff98aff9d7502ad22d96d9d3376346977db008aa10259`. Phạm vi bản sao gồm `artifacts/`, `data/raw/`, `data/prepared/` và `data/splits/`. API key và CSV người dùng tải vào Studio tiếp tục được lưu riêng trên máy.

Đã khôi phục bản mã cùng kho bằng chứng vào một thư mục trống, kiểm tra được hợp đồng của chín cặp trong nghiên cứu 070 và dựng lại demo Maternal khớp nguyên văn bản lưu. Để tái lập, giải nén `git archive 57d31c9b` và tệp sao lưu ở trên vào cùng một thư mục mới. Đây là điểm khôi phục cục bộ trên cùng ổ đĩa. Khi chuyển máy cần mang theo cả mã và tệp sao lưu.

Trong môi trường Studio được cài theo README, có thể kiểm tra lại bằng hai lệnh sau.

```sh
web/studio/.venv/bin/python -m unittest discover -s tests
web/studio/.venv/bin/python -m scripts.check_studio_http
```

## Bước tiếp theo

Dùng hồ sơ quyết định đã lưu để đánh giá Agent có phản ứng đúng với kết quả vừa nhận hay không. Bảng Iris ở trên chỉ dùng để nghiệm thu luồng phần mềm. [Báo cáo chấm log 070](077-feedback-decision-review.md)
