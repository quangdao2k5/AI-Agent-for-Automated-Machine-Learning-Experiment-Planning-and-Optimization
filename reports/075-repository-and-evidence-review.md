# 075 — Rà soát repo, kết quả thực nghiệm và hướng triển khai

Ngày 08/12/2026 · Sau tuần 10

## Kết quả chính

**Nên giữ bộ chạy ML, sáu trần chi phí, GPT-5 mini và web. Phần cần sửa trước khi làm thêm tính năng là cách chứng minh feedback có tác dụng ở quyết định nào.** Tôi tính lại macro-F1 từ 18 tệp dự đoán đã khóa. Có feedback đạt 0,834095, ẩn feedback đạt 0,755722. Ở bước chọn ngưỡng để gán nhãn, Python chỉ cho GPT đúng **một** lựa chọn trong **8/9 phiên có feedback**. Cả chín phiên ẩn feedback đều có **18** lựa chọn. Nếu hai bên cùng dùng một quy tắc chọn ngưỡng từ CV, chênh lệch giảm từ **+0,078373 xuống +0,002588**. Khi trình bày, có thể nói hệ thống dùng feedback đã cải thiện kết quả ở phép đối chứng này. Phần đóng góp riêng của GPT cần được đo riêng. [Dự đoán và kết quả từng cặp](../artifacts/feedback_full_session/results.json) · [Mã lọc ngưỡng](../scripts/feedback_threshold.py)

Ngoài kết quả nghiên cứu, có hai lỗi tái hiện được. Một bộ chạy cũ thay hàm kiểm tra dùng chung khiến năm kiểm thử lỗi khi chạy chung. Trên web, phiên mất kết nối với bộ đề xuất có thể được ghi “Hoàn tất” dù mới đo 8/24 cấu hình. Hai lỗi này có thể kiểm tra và sửa trên máy trước khi chi thêm tiền API.

## Những phần nên giữ

| Phần | Căn cứ và phạm vi sử dụng |
| --- | --- |
| Dữ liệu, không gian hành động và bộ đo ML | Có nguồn dữ liệu, cấu hình tham chiếu chạy được để làm mốc target, registry 8 mô hình, pipeline huấn luyện trong từng fold và tập test giữ riêng. Studio dùng một danh sách biến thể cụ thể trong registry. Khi so phương pháp phải thống nhất cả danh sách cấu hình được phép thử. [Kiểm tra cấu hình tham chiếu](055-public-witness-screen-and-matched-targets.md) · [Registry](../configs/experiment_space.json) · [Danh sách biến thể](../scripts/feedback_allocation_study.py) |
| Sáu trần v4 | 54 phiên, 1.296 lượt ML. Nhóm target thấp/cao dùng 0,011/0,051 USD cho A và 0,012/0,027 cho B. Nhóm maximize dùng 0,036/0,066 USD. Target thấp A chỉ có 1 yêu cầu ở lần kiểm tra riêng cuối. Theo quyết định của đồ án, web áp chung trần cho Recall, Precision và Accuracy. Bằng chứng hiệu chỉnh đến từ macro-F1. [Bảng trần và mẫu kiểm chứng](058-six-group-cap-validation-results.md) |
| Benchmark lựa chọn GPT | Có tiêu chí T50/G30/V20, ba model và cùng bộ phát triển. Trên Raisin, GPT-5 mini đạt 0,860781, GPT-5.4 nano đạt 0,860734, mỗi model dẫn ở một seed. Giữ mini theo quy tắc đã chốt. Vì kết quả Raisin đã dùng để chọn model, lần đánh giá cuối cần dữ liệu khác. [Bảng điểm](../docs/LLM_SELECTION_BENCHMARK.md) · [Kết quả hai seed](061-llm-selection-holdout-raisin.md) |
| Baseline, phiên bản lịch sử và cả ca thua | Random Search lấy mẫu theo registry, TPE dùng sampler của Optuna. Bảng năm phương pháp vẫn có giá trị cho đúng phiên bản đã chạy. Ví dụ trên Haberman/PC1/Climate, có feedback đạt 0,642065, ẩn feedback 0,652790, Random 0,655086 và TPE 0,666168. Dùng bảng này làm mốc lịch sử. [Đối chứng năm phương pháp](044-independent-feedback-benchmark-results.md) · [Tích hợp baseline](../src/proposers) |
| Web và demo ngoại tuyến | Studio thực sự nhận CSV, chọn lớp dương, chỉ số chính, điều kiện phụ và ghi các lượt đã đo. Hai phiên nghiệm thu cùng dùng Breast Cancer. Phiên tối đa Recall có 24 cấu hình, 3 lần gọi GPT và dùng 0,00305350 USD. Precision đạt 91,03% trên CV và 86,96% trên test. Bản Maternal minh họa cách đọc một log có thật. [Hai phiên nghiệm thu](../artifacts/studio_acceptance/results.json) · [Demo Maternal](../artifacts/session_replay/maternal_42.html) |

## Những chỗ cần sửa và cách nghiệm thu

| Ưu tiên | Vấn đề quan sát được | Đề xuất sửa và kiểm tra |
| --- | --- | --- |
| 1. Cài đặt và chạy lại | Web nhập tiktoken khi khởi động. Gói này có trong requirements của bộ tính ngân sách nhưng thiếu trong bộ phụ thuộc khóa ở thư mục gốc. Lệnh kiểm tra thử của uv xác nhận một lần đồng bộ theo lockfile hiện tại sẽ gỡ tiktoken. Bộ chạy benchmark cũ còn gán lại hàm kiểm tra quyết định cho toàn tiến trình. Sau khi chạy ca kiểm thử nhánh ẩn feedback, ca khôi phục phiên tuần 5 dùng nhầm validator v4. | README đã bổ sung bước cài cần thiết. Khóa đủ phụ thuộc cho bản sản phẩm, lưu lockfile lịch sử theo phiên bản, thử cài trong môi trường trống. Cô lập phần thay validator trong bộ chạy lịch sử hoặc dùng tiến trình riêng. Điều kiện đạt là toàn bộ 434 test hiện có chạy chung thành công và kiểm thử sửa log vẫn phát hiện sai. [Hàm tạo Agent lịch sử](../scripts/main_benchmark.py) · [Test khôi phục phiên](../tests/test_week5_memory_resume.py) |
| 2. Trạng thái phiên trên web | Giả lập lỗi GPT tại lần đề xuất đầu tiên sau 8 cấu hình. Hệ thống lưu được cấu hình tốt nhất đến lúc đó, điểm CV và lý do dừng, nhưng trạng thái cuối là `done`. Màn hình lịch sử chỉ hiện “Hoàn tất”. | Phân biệt phiên đạt mục tiêu hoặc hoàn tất tìm kiếm, dùng hết ngân sách và phiên gián đoạn do lỗi. Giữ kết quả tốt nhất đã đo. Kiểm thử cả ba đường dừng qua lịch sử và chi tiết phiên. [Bộ điều phối](../scripts/studio_engine.py) · [Hiển thị lịch sử](../web/studio/app.js) |
| 3. Chứng minh cách dùng feedback | Ở 8/9 cặp, hai nhánh chọn cùng cấu hình cuối. Với 8/9 phiên có feedback, ngưỡng cuối đã do Python thu hẹp còn một giá trị. Ở AI4I seed 42, lời giải thích nói số dương tính thật tăng, trong khi mỗi lần đo đều giảm từ 37 xuống 36. Rubric v2 có 24 quyết định của phiên bản cũ, mới có 2 phiếu chấm minh họa. | Trước hết chấm lại log sẵn có. Với từng quyết định, ghi số lựa chọn thực sự, dữ kiện đã thấy, hành động GPT chọn, hành động Python thực thi và kết quả sau đó. Gắn nhãn trường hợp chỉ có một lựa chọn. Dùng rubric chấm lý do ở nơi GPT có quyền lựa chọn, đối chiếu số do GPT viện dẫn với log. [Quyết định AI4I](../artifacts/feedback_full_session/sessions/ai4i_42/feedback/threshold.json) · [Rubric và mẫu đã chấm](054-budget-pairing-and-feedback-rubric-v2.md) |
| 4. Kết luận về năm phương pháp và web | Nghiên cứu 070 sàng lọc cấu hình qua hai lần CV, đo thêm lần thứ ba cho ba cấu hình dẫn đầu, rồi chọn ngưỡng của cấu hình thắng. Studio đánh giá 18 ngưỡng cho từng cấu hình trên ba lần CV để xử lý mục tiêu và điều kiện phụ. Bảng năm phương pháp cũ dùng giao thức khác cả về thời điểm lẫn cách đánh giá. | Chốt giao thức muốn đánh giá cho sản phẩm. Cho cả năm phương pháp cùng dữ liệu mới, cách chia, cấu hình được phép, số lượt và quy tắc ngưỡng. So có/ẩn feedback theo cặp. Muốn đo riêng khả năng chọn ngưỡng của GPT thì cho hai nhánh cùng danh sách lựa chọn, thêm quy tắc Python làm đối chứng. Khóa quyết định trước khi mở test. [Giao thức 070](070-feedback-full-session-validation.md) · [Giao thức Studio](073-interactive-ml-studio.md) |

## Phần đã dọn và đầu ra

- Bỏ các bản tin pilot lặp và trạng thái tháng 10–11 đã hết hiệu lực khỏi README. Người mở repo có thể tìm ngay web, sáu trần v4, bảng chọn GPT và đúng bảng kết quả cho từng câu hỏi. Bổ sung luồng Studio đầu tài liệu thiết kế và cập nhật mục nối CSV đã hoàn thành trên roadmap. [README](../README.md) · [Thiết kế Agent](../docs/AGENT_DESIGN.md) · [Roadmap](../ROADMAP.md)
- Xóa 311 tệp bytecode Python sinh tự động trong ba cây mã và kiểm thử, giải phóng 3.788.630 byte nội dung. Giữ cache kết quả thí nghiệm, bản ghi API, dữ liệu tham chiếu, báo cáo lịch sử và phiên người dùng. Riêng policy hiện hành đối chiếu hash của 11 tệp nguồn minh chứng và dùng ranh giới phân nhóm lưu theo đường dẫn trong policy. Xóa cả các thư mục có chữ “cache” hoặc “week” sẽ dễ làm mất bằng chứng cần để chạy lại. [Policy v4](../configs/grounded_cost_policy_v4.json)
- Checkout hiện có **0 tệp được Git theo dõi và 0 commit trên các ref cục bộ**. Archive và checksum bảo vệ một số mốc nghiên cứu. Nên tạo mốc Git cho mã, lockfile, cấu hình, chỉ mục báo cáo và manifest bằng chứng, rồi thử dựng từ một bản sao sạch. Chọn cách lưu bằng chứng lớn riêng trước khi đưa khoảng 1 GB artifact vào quản lý phiên bản.

## Kiểm tra và bằng chứng

- Kiểm kê trước khi sửa gồm 28 tệp trong `src`, 240 trong `scripts`, 67 trong `tests`, 29 cấu hình, 41 tài liệu, 88 tệp báo cáo và 4 tệp giao diện. `artifacts/` có 52.535 tệp. Rà luồng đang dùng trên web và các thí nghiệm chính từ cấu hình đến kết quả. Với kho lịch sử, kiểm kê theo thư mục, tham chiếu và manifest.
- Đối chiếu đủ 11 hash nguồn của policy v4. Giao thức 070 khớp 15 tệp đã khóa, hash lõi và phiên bản thư viện. Kiểm tra hash của 18 tệp dự đoán, dùng scikit-learn tính lại macro-F1 ở cả ngưỡng thực chọn và ngưỡng CV dùng chung. Đọc trường `schema.properties.threshold.enum` của mỗi phiên để đếm số lựa chọn thực sự. Bản HTML Maternal dựng lại khớp nguyên văn bản đã lưu. Cả hai bản trạng thái Studio lưu tại máy khớp hash của bản nghiệm thu.
- Chạy `.venv/bin/python -m unittest discover -s tests`. Lần đầu có 14 lỗi do bộ từ vựng tiktoken chưa có trên máy. Sau khi tải tệp công khai và kiểm tra SHA-256 theo thư viện, chạy lại được **429/434 test đạt**, còn 4 lỗi và 1 assertion không đạt. Chạy riêng ba mô-đun liên quan đến khôi phục phiên được **53/53 đạt**. Chỉ cần chạy ca tạo Agent ẩn feedback trước ca resume là tái hiện được việc dùng nhầm validator. [Test kích hoạt lỗi](../tests/test_main_benchmark.py) · [Bước gán validator](../scripts/main_benchmark.py)
- Dùng dữ liệu mẫu và bộ đo giả lập trong thư mục tạm để thử nhánh lỗi web. Thu được `8 cấu hình / done / Dừng gọi GPT (RuntimeError)`. Bốn test riêng của Studio đạt, CLI khởi động đến phần trợ giúp, JavaScript qua kiểm tra cú pháp. Đã kiểm tra 1.497 đường dẫn tương đối trong 133 tệp Markdown của phần hướng dẫn và báo cáo, tất cả đều có đích trên máy. Chi phí gọi mô hình cho toàn bộ lần rà soát là **0 USD**.

Hai test sau tái hiện lỗi phụ thuộc thứ tự.

```sh
PYTHONPATH=tests .venv/bin/python -m unittest \
  test_main_benchmark.MainBenchmarkTests.test_blind_messages_and_schema_do_not_depend_on_outcomes \
  test_week5_memory_resume.TestResume.test_committed_llm_result_reconciles_without_extra_api_call
```

## Phạm vi kết luận

Chín cặp của nghiên cứu 070 đến từ ba bộ dữ liệu, mỗi bộ có ba seed. Kết quả mô tả các lượt chia này. Hai phiên nghiệm thu web cũng dùng chung một bộ dữ liệu. Lần rà soát này xác minh lại bằng chứng đã lưu, chạy kiểm thử và mô phỏng lỗi. Việc chạy Studio đầu cuối trên CSV từ nguồn mới, chấm các lời giải thích hiện tại và đối chứng năm phương pháp theo cùng giao thức còn ở phía trước.

## Bước tiếp theo

1. Chốt bản mã có thể khôi phục. Sửa bộ cài, lỗi phụ thuộc thứ tự chạy test và cách web báo phiên gián đoạn. Kiểm chứng các việc này bằng test trên máy.
2. Chấm quyết định từ log 070 trước, thử cách ghi bằng chứng trên một CSV khác qua Studio. Ghi rõ lượt do Python tự chạy, lượt GPT có nhiều lựa chọn và trường hợp lời giải thích mâu thuẫn với số đo.
3. Khi hai bước trên đạt, khóa giao thức chung rồi mới chạy đối chứng năm phương pháp trên dữ liệu chưa dùng để chọn model hoặc sửa Agent. Sáu trần và model đã chọn tiếp tục dùng cho đợt này.
