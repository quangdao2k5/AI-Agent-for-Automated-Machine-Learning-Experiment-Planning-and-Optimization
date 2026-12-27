# Cài đặt và kiểm tra bản bàn giao

## 1. Dùng Studio

Chạy trên macOS hoặc Linux với Python 3.11 và uv, tại thư mục gốc của dự án. Máy chủ sử dụng khóa tệp của hệ điều hành Unix.

```sh
uv sync --project web/studio --frozen
web/studio/.venv/bin/python -m scripts.studio_web
```

Mở [phiên mẫu mặc định](http://127.0.0.1:8765/#demo-steps) hoặc [phiên 079](http://127.0.0.1:8765/#demo) để xem 24 lượt đã ghi. Không cần API key để xem lại. Nếu cổng đã được dùng, thêm `--port 8766` và thay số cổng trong URL.

Để chạy mới, tạo tệp `.env` ở gốc theo [.env.example](../.env.example) nếu chưa có. Điền `OPENAI_API_KEY` vào tệp này. Web dùng [GPT-5.4 nano](../configs/selected_llm_v4.json) và [sáu giới hạn chi phí](../configs/grounded_cost_policy_v4.json). Lần đầu có thể cần tải từ vựng tiktoken. API nhận yêu cầu tối ưu, mã cấu hình, điểm CV và kế hoạch trước. CSV được xử lý trên máy. Không chia sẻ thư mục `results/studio/` gồm tệp tải lên và lịch sử chạy. Web chỉ dành cho một người trên localhost.

1. Chọn CSV UTF-8, tối đa 12 MiB. Tách cột bằng dấu phẩy. Dùng cột nhãn có hai giá trị và đặc trưng số. Chọn lớp dương, bỏ ID, cột văn bản và cột lộ kết quả.
2. Chọn macro-F1, recall, precision hoặc accuracy và chế độ. Nhập ngưỡng từ 0 đến 1 khi cần. Nếu bật điều kiện phụ, mọi cấu hình đạt điều kiện được ưu tiên hơn cấu hình chưa đạt. Nếu không có cấu hình đạt, web báo rõ.
3. Giữ **Kiểm chứng từng lượt** để GPT dùng kết quả vừa đo từ lượt 9, tối đa 16 lần gọi. Muốn chạy theo lịch nhóm cũ, chọn **Theo nhóm · Bản 079**, tối đa ba lần gọi. Nếu yêu cầu tạo phiên qua API không gửi trường `strategy`, máy chủ sẽ dùng `hypothesis-v1`. Gửi `"strategy":"079"` để dùng bản cũ.
4. Chọn **Chạy thực nghiệm**. Có thể chuyển trang và mở lại trong **Lịch sử phiên** khi máy chủ vẫn chạy. Tắt máy chủ làm gián đoạn phiên. Phiên đã dừng có bản ghi số đo hiện có, không tự gọi lại API.
5. Mở [lượt 18](http://127.0.0.1:8765/#demo-steps/18). Xem thay đổi so với lượt gốc, dự báo của GPT, điểm đo khi giữ nguyên ngưỡng và thứ hạng sau khi chọn ngưỡng. Chọn **Dữ liệu GPT nhận và đề xuất gốc** để đối chiếu. Phiên mẫu này thuộc benchmark. Điểm kiểm tra độc lập được đo sau khi cố định lựa chọn.

Ở lượt 18, xem các lần đổi số lá từ cùng mốc và so sánh báo nhầm, bỏ sót trung bình qua ba lần chia CV. Bấm số lượt phía trên biểu đồ để xem những lần điểm chính tăng nhưng một loại lỗi cũng tăng. [Ảnh ví dụ](../reports/evidence/096-turn18.png) · [Cách kiểm tra số liệu](../reports/096-studio-cutoff-and-error-checks.md)

Web kiểm tra số dư của phiên trước mỗi đề xuất. Chế độ từng lượt cho phép đến 1.200 token đầu ra khi đủ ngân sách, sau đó xét mức 600 nếu cần. Nếu cả hai mức đều vượt trần, phiên dừng trước khi gửi yêu cầu. Không tự gọi lại khi phản hồi bị cắt.

## 2. Dùng mô hình với dữ liệu mới

Với CSV mới, cả hai chế độ [dùng toàn bộ dữ liệu](../reports/103-studio-full-data-training.md). Mỗi cấu hình được đo bằng ba lần kiểm định chéo, mỗi lần chia ba phần. Các dòng trùng đặc trưng nằm cùng phần. Python chọn cấu hình và ngưỡng theo điểm CV cùng điều kiện phụ, rồi huấn luyện lại trên 100% số mẫu. Điểm CV đã tham gia lựa chọn nên có thể cao hơn kết quả khi áp dụng cho dữ liệu mới.

Trong kết quả và lịch sử, các phiên mới dùng điểm CV. Trường `evaluation` có giá trị `full_cv`. Khi gói sẵn sàng, `train_rows` bằng `rows` trong JSON của phiên. Trong ZIP, `metadata.json` ghi `train_rows`, `cv_rows`, `cv_folds`, `cv_repeats`, `cv_metrics` và `cutoff`. Các bản ghi cũ vẫn hiển thị điểm test nếu đã có.

Có thể tải JSON khi phiên dừng. Phiên hoàn tất hoặc dừng theo trần có thể tải ZIP sau khi hệ thống kiểm tra điểm dự đoán trước và sau khi lưu mô hình. Lý do dừng, số lượt và cách lập kế hoạch được lưu trong metadata. Phiên mẫu chỉ cho tải JSON. Giải nén ZIP tin cậy do bạn tự tạo. Đọc `README.txt` và `metadata.json`. Gói chứa joblib và mã thực thi nên cần giữ riêng. Chạy trong thư mục vừa giải nén.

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

- Kiểm thử Studio bao gồm tám họ mô hình và việc dự đoán bằng gói tải về. Tám ca HTTP kiểm tra cả hai cách lập kế hoạch bằng phản hồi GPT mô phỏng. Có thể chạy thêm `python -m scripts.check_studio_browser` trong môi trường Studio có Playwright và Chromium. Đặt `STUDIO_CHROMIUM` nếu dùng đường dẫn trình duyệt riêng.
- Kiểm tra baseline huấn luyện lại 24 cấu hình theo luật trên Breast Cancer mẫu. Đối chiếu [bản đo](../artifacts/studio_release/rule.json) với [phiên thật](../artifacts/studio_release/demo.json). Seed cố định không đảm bảo mọi thư viện và máy đều cho kết quả giống từng chữ số.
- Lệnh review kiểm tra log có mã băm và tổng hợp phiếu chấm có sẵn. Hai lệnh sau cùng tái tạo [bảng 079](../artifacts/studio_five_methods/analysis.json) và kiểm tra [bảng 085](../artifacts/feedback_stack_validation/study_summary.json) từ kết quả đã khóa. Lệnh tổng hợp 079 ghi lại tệp phân tích. Các lệnh này không huấn luyện lại toàn bộ nghiên cứu.
- Có thể đối chiếu từng phần chia của 079 bằng [giao thức](STUDIO_FIVE_METHODS.md), [cấu hình](../artifacts/studio_five_methods/protocol.json), [dự đoán giữ riêng](../artifacts/studio_five_methods/test) và [bảng kết quả](../artifacts/studio_five_methods/results.json).

## 4. Phạm vi đóng gói

| Mục | Nơi tìm |
|---|---|
| Sản phẩm | [Giao diện](../web/studio), [máy chủ](../scripts/studio_web.py), [từng lượt](../scripts/studio_hypothesis.py), [theo nhóm](../scripts/studio_engine.py), [đối chiếu](../scripts/studio_feedback.py), [xuất](../scripts/studio_export.py), [dự đoán](../scripts/studio_predict.py) |
| Lõi dùng chung | [Mã ML](../src), [registry và cấu hình](../configs) |
| Nghiên cứu | [Danh mục báo cáo](../reports/README.md), [dữ liệu và cách chia](DATASETS.md), [giao thức](STUDIO_FIVE_METHODS.md), [chấm phản hồi](REASONING_RUBRIC_079.md) |
| Trình bày | [Báo cáo tổng kết](../reports/088-project-handoff.md), [Lời trình bày](defense/bao-ve/Loi-trinh-bay-18-slide.pdf) · [Demo trực tiếp](defense/bao-ve/Kich-ban-demo.pdf), [PowerPoint](defense/bao-ve/ML-Studio-Bao-cao-18-slide.pptx), [slide PDF](defense/bao-ve/ML-Studio-Bao-cao-18-slide.pdf), [bộ tài liệu bảo vệ](../output/ML-Studio-Bao-ve-18-slide.zip), [báo cáo Project III](../output/pdf/Project3_DKTQuang_20235202_DoiChung.pdf), [video bản 079](defense/ML-Studio-demo.mp4) |

Kho công khai giữ mã, log quyết định, kết quả và những minh chứng cần để mở phiên mẫu, tính lại bảng chính và chấm phản hồi. Không đưa lên CSV người dùng, tập cục bộ trong `data/`, mô hình đã huấn luyện, bộ nhớ đệm hoặc toàn bộ kho nghiên cứu lịch sử. Một số liên kết lịch sử chỉ mở được trên máy nghiên cứu. Dữ liệu công khai của các giao thức đã lưu được mô tả trong [danh mục nguồn](DATASETS.md).

Bộ kiểm thử toàn bộ dự án đọc thêm dữ liệu UCI đã chuẩn bị, bản lưu nghiên cứu, tiktoken và một số tệp kết quả theo phiên bản. Chạy `.venv/bin/python -m unittest discover -s tests -q` ở môi trường nghiên cứu đầy đủ. [Ghi chú khôi phục](../reports/076-studio-reliability-and-recovery.md) mô tả bản sao cục bộ cũ. Giữ nguyên tệp nghiên cứu đã khóa để không làm sai mã băm. Những script có thể mở đợt gọi API tách riêng khỏi các lệnh kiểm tra bên trên.
