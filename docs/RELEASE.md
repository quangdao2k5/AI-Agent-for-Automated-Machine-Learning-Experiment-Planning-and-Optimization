# Cài đặt và kiểm tra bản bàn giao

## 1. Dùng Studio

Chạy trên macOS hoặc Linux với Python 3.11 và uv, tại thư mục gốc của dự án. Máy chủ sử dụng khóa tệp của hệ điều hành Unix.

```sh
uv sync --project web/studio --frozen
web/studio/.venv/bin/python -m scripts.studio_web
```

Mở [phiên mẫu](http://127.0.0.1:8765/#demo) để xem 24 lượt đã ghi. Không cần API key để xem lại. Nếu cổng đã được dùng, thêm `--port 8766` và thay số cổng trong URL.

Để chạy mới, tạo tệp `.env` ở gốc theo [.env.example](../.env.example) nếu chưa có. Điền `OPENAI_API_KEY` vào tệp này. Web dùng [GPT-5.4 nano](../configs/selected_llm_v4.json) và [sáu giới hạn chi phí](../configs/grounded_cost_policy_v4.json). Lần đầu có thể cần tải từ vựng tiktoken. API nhận yêu cầu tối ưu, mã cấu hình, điểm CV và kế hoạch trước. CSV được xử lý trên máy. Không chia sẻ thư mục `results/studio/` gồm tệp tải lên và lịch sử chạy. Web chỉ dành cho một người trên localhost.

1. Chọn CSV UTF-8, tối đa 12 MiB. Tách cột bằng dấu phẩy. Dùng cột nhãn có hai giá trị và đặc trưng số. Chọn lớp dương, bỏ ID, cột văn bản và cột lộ kết quả.
2. Chọn macro-F1, recall, precision hoặc accuracy và chế độ. Nhập ngưỡng từ 0 đến 1 khi cần. Nếu bật điều kiện phụ, mọi cấu hình đạt điều kiện được ưu tiên hơn cấu hình chưa đạt. Nếu không có cấu hình đạt, web báo rõ.
3. Chọn **Chạy thực nghiệm**. Có thể chuyển trang và mở lại trong **Lịch sử phiên** khi máy chủ vẫn chạy. Tắt máy chủ làm gián đoạn phiên. Phiên đã dừng có bản ghi số đo hiện có, không tự gọi lại API.
4. Xem đồ thị CV, mở từng nhóm tám lượt, kiểm tra từng cấu hình và ba lần CV. Xem phần đối chiếu kỳ vọng trước khi đọc lý do đề xuất. Test chỉ dùng sau khi khóa lựa chọn. Đạt mục tiêu CV không bảo đảm đạt mục tiêu trên test.

## 2. Dùng mô hình với dữ liệu mới

Phiên mới hoàn thành có thể tải JSON và ZIP. Giải nén ZIP tin cậy do bạn tự tạo. Đọc `README.txt` và `metadata.json`. Gói chứa joblib và mã thực thi nên cần giữ riêng. Chạy trong thư mục vừa giải nén.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python predict.py du_lieu_moi.csv du_doan.csv
```

Tệp đầu vào dùng tên đặc trưng ghi trong `columns.csv`, thứ tự cột tùy ý. Không cần nhãn. Tệp kết quả phải là tên mới. Cột `prediction` lưu nhãn gốc theo thứ tự dòng, `score` là điểm lớp dương. Tùy mô hình, điểm có thể chưa hiệu chỉnh thành xác suất. Sau khi cài đặt, dự đoán không gọi API.

## 3. Kiểm chứng từ bản Git sạch

Các lệnh sau chạy ở thư mục gốc sau khi cài Studio. Chúng không gửi yêu cầu tới GPT. Lệnh kiểm tra HTTP cần quyền mở cổng localhost tạm. Lần đầu một số thư viện có thể tạo bộ nhớ đệm trên máy.

```sh
web/studio/.venv/bin/python -m unittest discover -s tests -p 'test_studio*.py' -q
web/studio/.venv/bin/python -m scripts.check_studio_http
web/studio/.venv/bin/python -m scripts.check_studio_baseline
web/studio/.venv/bin/python -m scripts.review_studio_079
web/studio/.venv/bin/python -m scripts.summarize_studio_comparison
web/studio/.venv/bin/python -m scripts.feedback_study_summary
```

- Kiểm thử Studio bao gồm tám họ mô hình và việc dự đoán bằng gói tải về. Bốn ca HTTP dùng phản hồi GPT mô phỏng. Có thể chạy thêm `python -m scripts.check_studio_browser` trong môi trường Studio có Playwright và Chromium. Đặt `STUDIO_CHROMIUM` nếu dùng đường dẫn trình duyệt riêng.
- Kiểm tra baseline huấn luyện lại 24 cấu hình theo luật trên Breast Cancer mẫu. Đối chiếu [bản đo](../artifacts/studio_release/rule.json) với [phiên thật](../artifacts/studio_release/demo.json). Seed cố định không đảm bảo mọi thư viện và máy đều cho kết quả giống từng chữ số.
- Lệnh review kiểm tra log có mã băm và tổng hợp phiếu chấm có sẵn. Hai lệnh sau cùng tái tạo [bảng 079](../artifacts/studio_five_methods/analysis.json) và kiểm tra [bảng 085](../artifacts/feedback_stack_validation/study_summary.json) từ kết quả đã khóa. Lệnh tổng hợp 079 ghi lại tệp phân tích. Các lệnh này không huấn luyện lại toàn bộ nghiên cứu.
- Có thể đối chiếu từng phần chia của 079 bằng [giao thức](STUDIO_FIVE_METHODS.md), [cấu hình](../artifacts/studio_five_methods/protocol.json), [dự đoán giữ riêng](../artifacts/studio_five_methods/test) và [bảng kết quả](../artifacts/studio_five_methods/results.json).

## 4. Phạm vi đóng gói

| Mục | Nơi tìm |
|---|---|
| Sản phẩm | [Giao diện](../web/studio), [máy chủ](../scripts/studio_web.py), [tìm kiếm](../scripts/studio_engine.py), [đối chiếu](../scripts/studio_feedback.py), [xuất](../scripts/studio_export.py), [dự đoán](../scripts/studio_predict.py) |
| Lõi dùng chung | [Mã ML](../src), [registry và cấu hình](../configs) |
| Nghiên cứu | [Danh mục báo cáo](../reports/README.md), [dữ liệu và cách chia](DATASETS.md), [giao thức](STUDIO_FIVE_METHODS.md), [chấm phản hồi](REASONING_RUBRIC_079.md) |
| Trình bày | [Báo cáo tổng kết](../reports/088-project-handoff.md), [kịch bản và hỏi đáp](defense/DEMO.md), [slide](defense/ML-Studio.pptx), [video](defense/ML-Studio-demo.mp4) |

Kho công khai giữ mã, log quyết định, kết quả và những minh chứng cần để mở phiên mẫu, tính lại bảng chính và chấm phản hồi. Không đưa lên CSV người dùng, tập cục bộ trong `data/`, mô hình đã huấn luyện, bộ nhớ đệm hoặc toàn bộ kho nghiên cứu lịch sử. Một số liên kết lịch sử chỉ mở được trên máy nghiên cứu. Dữ liệu công khai của các giao thức đã lưu được mô tả trong [danh mục nguồn](DATASETS.md).

Bộ kiểm thử toàn bộ dự án đọc thêm dữ liệu UCI đã chuẩn bị, bản lưu nghiên cứu, tiktoken và một số tệp kết quả theo phiên bản. Chạy `.venv/bin/python -m unittest discover -s tests -q` ở môi trường nghiên cứu đầy đủ. [Ghi chú khôi phục](../reports/076-studio-reliability-and-recovery.md) mô tả bản sao cục bộ cũ. Giữ nguyên tệp nghiên cứu đã khóa để không làm sai mã băm. Những script có thể mở đợt gọi API tách riêng khỏi các lệnh kiểm tra bên trên.
