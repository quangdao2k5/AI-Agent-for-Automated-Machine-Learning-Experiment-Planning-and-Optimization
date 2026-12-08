# 030 — Kết quả benchmark chính và đánh giá reasoning

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày:** 2026-11-15  
**Liên quan roadmap:** tuần 7–8  
**Trạng thái:** hoàn tất ma trận 45 phiên, 45 đánh giá test và phân tích; ba phiên đóng do hạ tầng được giữ trong kết quả. Chưa chấm rubric độc lập bởi con người.

## Kết quả chính

Đã có kết quả cuối cùng để trình bày: [bản demo ngắn](../docs/MAIN_BENCHMARK_RESULTS.md), [bảng số liệu đầy đủ](../artifacts/main_benchmark_v1/RESULTS.md). Agent có feedback hơn TPE trung bình 0,006499 CV macro-F1 nhưng kém 0,015482 test macro-F1 trên chín cặp dataset/seed. Không kết luận Agent thắng TPE hoặc feedback giúp test tốt hơn. Bỏ cặp gián đoạn hạ tầng, chênh lệch test so TPE vẫn −0,011047 trên tám cặp; so bản không feedback −0,016027 trên bảy cặp.

Benchmark phát sinh 1,11838025 USD usage; tính vào ngân sách 1,25672825 USD. Tổng tính vào ngân sách đợt grounded-study-20261105-5usd là **3,59981980/5 USD**, còn 1,40018020 USD. Không gọi thêm API để làm đẹp kết quả.

## Công việc và quyết định

- Chạy ba dataset KC2/Blood Transfusion/QSAR, ba seed và năm phương pháp, tối đa 24 kết quả mỗi phiên. Giữ nguyên LLM đã chọn và trần maximize A 0,14 USD/B 0,10 USD. Mỗi cấu hình cuối chọn bằng development CV, sau đó refit và test một lần.
- 974 lượt ML mới trong ma trận chính đều thành công; cộng 45 bản ghi LR khởi tạo dùng lại là 1.019 kết quả. Ba baseline có đủ 24 kết quả/phiên. Agent có feedback: năm đủ lượt, ba dừng do trần và một gián đoạn; bản không feedback: bảy đủ lượt, hai gián đoạn.
- Hai timeout và một lỗi kết nối khi tiến trình được khởi chạy trong sandbox hạn chế mạng được đóng bằng disposition, không phát lại request không rõ kết quả. Giữ dự phòng đầy đủ cho ba request chưa có usage; lỗi kết nối môi trường không được quy thành lỗi reasoning của model.
- TPE ban đầu mắc đề xuất trùng. Bản tăng số lần lấy mẫu chưa giải quyết đủ; bản v3 trả lại score đã đo cho cấu hình trùng để sampler cập nhật, không train lại. Toàn bộ chín phiên chính dùng v3, có 22 cache feedback; 18 phiên TPE chẩn đoán/275 lượt ML mới được giữ riêng, không tính primary và không tốn API. Thay đổi ghi trước test trong [amendment 01](../docs/MAIN_BENCHMARK_AMENDMENT_01.md) và [02](../docs/MAIN_BENCHMARK_AMENDMENT_02.md).
- Chấm 64 mẫu theo vị trí cố định, không chọn mẫu đẹp: 35 có feedback, 29 không feedback. Trợ lý AI đọc khi đã biết outcome; ghi điểm, lý do và N/A. Chưa có đánh giá độc lập của con người.

## Đầu ra

- [Kết quả, độ lệch chuẩn và từng phiên](../artifacts/main_benchmark_v1/RESULTS.md), [CSV](../artifacts/main_benchmark_v1/results.csv), [số liệu máy đọc được](../artifacts/main_benchmark_v1/report_data.json).
- [Đường cong CV](../artifacts/main_benchmark_v1/cv_curves.png): ba seed, mean ± sample std; giữ incumbent sau dừng sớm, không giả cùng số fit thực tế.
- [Reasoning và nhận xét từng mẫu](../artifacts/main_benchmark_v1/REASONING_REVIEW.md), [minh chứng trình bày](../artifacts/main_benchmark_v1/presentation_evidence.json).
- [Báo cáo tuần 8 để copy](weekly/WEEK_08.md); tuần 7 giữ nguyên lịch sử.

## Kiểm tra và bằng chứng

[Audit](../artifacts/main_benchmark_v1/verification.json) đạt: 45/45 test, 353 thực thi LLM, 682 claim số liệu, 648 kết quả baseline gồm khởi tạo, 22 cache feedback và 165 request không feedback. Hash mã đóng băng, cấu hình, dữ liệu kết quả và model được đối chiếu; chín journal TPE được replay trên bản sao. Mọi trần phiên được tôn trọng. Ba output sai action/config bị chặn, không train từ output lỗi. `full_free_text_reasoning_verified=false` được giữ đúng phạm vi.

34 test liên quan đã đạt (14 test liên quan benchmark/recovery, 19 test week6 với PYTHONPATH=tests, một test TPE cache/resume); đây không phải toàn bộ test repo. Lần gọi week6 ban đầu lỗi import đã được chạy lại đúng đường dẫn; không che log lỗi. Đã kiểm tra ảnh đường cong và xuất rubric với đối chiếu chính xác 64 sample ID.

Tái tạo phân tích offline từ artifact: `scripts/summarize_main_benchmark.py`, `scripts/audit_main_benchmark.py`, `scripts/report_main_benchmark.py`, `scripts/export_main_rubric.py` bằng Python trong .venv. Không cần gọi API hoặc đánh giá test lại.

## Hạn chế và việc chưa làm

- Feedback có chuỗi cập nhật quan sát được nhưng không bảo đảm lý thuyết đúng. Có trường hợp tăng C mà mô tả tăng regularization, dù CV tăng. Điểm rubric giả thuyết Agent 1,457/2 thấp hơn bản không feedback 1,655/2; không tuyên bố tốt hơn mọi tiêu chí. Điểm cập nhật feedback 1,846/2 chỉ tính 26 mẫu áp dụng.
- Chỉ ba dataset/ba split; không coi chín cặp là chín dataset độc lập, không suy ra ý nghĩa thống kê phổ quát. Dataset không dùng chọn LLM nhưng CV đã xuất hiện khi hiệu chỉnh ngân sách; test giữ riêng đến cuối.
- Main benchmark chỉ maximize. Sáu trần nhóm là kết quả nghiên cứu ngân sách riêng; không biến 45 phiên này thành xác nhận cả sáu nhóm.
- Bản không feedback khác cả prompt/schema/gói thông tin; không quy mọi khác biệt cho riêng feedback. Ba gián đoạn giữ ở bảng chính và có phân tích loại cặp bị ảnh hưởng.
- `budget_remaining` trong context là số slot ML; guard USD nằm ngoài LLM. Dừng do trần là thiếu dự phòng request tiếp theo, không nhất thiết đã tiêu hết số USD. Chi phí là quy đổi token theo giá khóa, không phải hóa đơn; CSV ghi thời gian ML/latency API có đo, chưa có đồ thị wall time đầy đủ.

## Bước tiếp theo

1. Người dùng/giảng viên đọc và đối chiếu các mẫu rubric, nhất là lỗi kiến thức và cập nhật kế hoạch; chưa cần chạy thêm API.
2. Dùng kết quả đã khóa cho phần kết quả/thảo luận và demo. Nếu sửa Agent từ các lỗi vừa tìm thấy, coi là phiên bản mới, không thay kết quả benchmark này.
