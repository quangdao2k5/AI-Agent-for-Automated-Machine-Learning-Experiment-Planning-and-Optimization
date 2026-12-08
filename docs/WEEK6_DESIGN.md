# Thiết kế đóng băng tuần 6 — week6-v1

## Phạm vi và phương pháp

Giữ 8 model, registry hiện hành và preprocessing; không thêm feature selection/resampling. Random Search, Optuna TPE, rule-based, LLM feedback và LLM không feedback dùng chung `run_session`, runner, folds, LR khởi tạo, 20 lượt và timeout ML 120 giây. Tối đa 3 đề xuất mỗi lượt; lỗi/trùng được sửa trong giới hạn, hết retry hoặc ML lỗi vẫn tiêu tốn lượt. Không gán điểm 0 cho lỗi.

Baseline theo luật có thứ tự ưu tiên cố định:

1. Nếu lượt cuối lỗi, hoặc 3 lượt gần nhất không thay incumbent, khám phá model chưa thử.
2. Nếu gap train−CV của incumbent > 0,05, tăng regularization: C chia 3 cho LR/SVC, tăng min_samples_leaf cho cây, tăng l2 cho HistGB, tăng k cho KNN, tăng var_smoothing cho GaussianNB; giữ trong registry.
3. Nếu chênh lệch recall hai lớp từ tổng confusion matrices > 0,15, thử balanced class weight nếu model hỗ trợ.
4. Nếu gap ≤ 0,05 với LR/SVC, thử C nhân 3; nếu ứng viên trùng thì chuyển sang khám phá family.
5. Thứ tự khám phá: LR → SVC → Random Forest → Extra Trees → HistGB → KNN → GaussianNB → Decision Tree. Khi các ứng viên đã trùng, dùng fallback lấy mẫu với seed xác định theo seed phiên/lượt/số lần từ chối. Giới hạn 100 ứng viên trước khi báo không có cấu hình.

Luật dùng bằng chứng để chọn hướng, không phải một AutoML tối ưu hay luật đã chứng minh hiệu quả. Chốt ngưỡng trước benchmark; không điều chỉnh theo Adult/Credit Default/Spambase.

## Ablation không feedback

`NoFeedbackProposer` dùng cùng client, model, nhiệt độ, registry và ngân sách. Observation dựng bằng allowlist: thống kê development, số lượt còn lại và cấu hình đã thử (kể cả cấu hình chạy lỗi, không kèm trạng thái). Không đưa experiment ID, điểm, lỗi fit, incumbent, outcome hoặc memory giả thuyết vào request. Retry dùng câu cố định chỉ yêu cầu cấu hình hợp lệ/không trùng. Schema tĩnh bỏ evidence/reflection vì không có kết quả thực nghiệm để viện dẫn.

Khác biệt schema/prompt là cần thiết để loại feedback, vì vậy đây là ablation **quyền truy cập kết quả experiment**, không phải chỉ xóa một trường điểm. Các giải thích vẫn có hypothesis/rationale/expected_outcome/conditional_plan. Log đầy đủ giữ ở phía hệ thống để audit, không được gửi lại LLM. Test phản thực đổi toàn bộ điểm/lỗi/outcome mà giữ cấu hình phải cho cùng messages/schema, bao gồm retry và sau resume.

## Khôi phục và tính lượt

LLM dùng checkpoint/audit hiện hành. Ba bộ đề xuất cục bộ được bọc bởi `ReplayProposer`: ghi journal JSON trước khi trả cấu hình; khi khôi phục, replay chuỗi propose/reject/observe từ seed và kết quả đã commit để phục hồi RNG và Optuna ask/tell. Không fit lại kết quả đã commit; cấu hình pending giữ ID cũ. Phiên bản dependency/mã nguồn phải trùng; không deserialize pickle để khôi phục trạng thái tìm kiếm.

Một đề xuất đang bay khi process chết có thể bị tính vào retry dù không nhận được cấu hình. Một fit pending có thể chạy lại sau hard kill; request API chưa lưu usage không bảo đảm được tính phí đúng một lần. Giới hạn lượt và retry không reset khi resume. Những điều này áp dụng đồng đều theo quy tắc session, không chọn chạy lại phiên chỉ vì điểm thấp.

## Model và chi phí API

Chốt `gpt-4o-mini-2024-07-18`, temperature 0,3, tối đa 2.000 output token, timeout request 60 giây, SDK retry tắt; tối đa 3 HTTP attempts mỗi đề xuất. Benchmark kiểm tra model trả về khớp snapshot. Nguồn: [model snapshot](https://developers.openai.com/api/docs/models/gpt-4o-mini), [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs#structured-outputs-vs-json-mode).

Mỗi phiên LLM tối đa 60 API attempts, kể cả lỗi/unknown; ngừng gửi request mới sau khi token đã đo đạt 500.000. Ngưỡng token có thể vượt bởi response cuối và không bao gồm usage chưa biết; đây không phải trần hóa đơn cứng. Khi chạm hạn mức, phiên kết thúc `budget_exhausted`, giữ incumbent, vẫn báo số lượt thực chạy và carry-forward incumbent ở mốc 5/10/20 còn lại; không giả lập experiment hoặc loại phiên khỏi phân tích. Lỗi hạ tầng thông thường vẫn là `interrupted` để resume cùng hợp đồng.

Đơn giá Standard tra ngày 16/10/2026: input 0,15 USD, cached input 0,075 USD, output 0,60 USD/million token; [nguồn giá](https://developers.openai.com/api/docs/pricing). `summary` tính chi phí ước lượng của response biết usage, trừ cached khỏi uncached input; đánh dấu usage không đầy đủ nếu có lỗi/unknown. Không dùng giá ước lượng như hóa đơn thực.

## Đánh giá cuối và đóng băng

Chỉ sau khi search kết thúc, chọn incumbent theo mean CV macro-F1 (hòa điểm giữ lượt sớm), refit trên toàn bộ development rồi dự đoán test một lần cho mỗi run. Final evaluator có process timeout 120 giây, lưu metric, confusion matrix, cấu hình, model và checksum. Nếu refit lỗi/timeout, ghi lỗi và không chọn model khác bằng test. Kết quả final đã commit được dùng lại khi resume; hard kill trước commit có thể phải chạy lại cùng cấu hình. Không gửi final metrics về proposer.

Bản phát hành gồm archive `source.tar.gz` và manifest SHA-256 cho source, scripts, tests, config, dependency lock, dữ liệu provenance và giao thức/rubric. Đây là phiên bản mã độc lập với Git (repo chưa có commit tại mốc rà soát). Không chứa `.env` hoặc dữ liệu mẫu. Trước benchmark, script kiểm tra toàn bộ file và runtime so với manifest; sửa mã cần bản phát hành mới và thư mục kết quả mới. Git commit có thể bổ sung sau mà không thay nội dung bản phát hành.

Ma trận chính: 3 dataset × 3 seed × 5 phương pháp × 20 lượt. Pilot: Breast Cancer/seed 42 × 5 phương pháp × 6 lượt, có pause ở lượt 3 rồi resume; lượt thứ 6 cho phép kiểm tra TPE sau 5 startup trials nếu không có lỗi. Pilot có refit/test trên Breast Cancer để kiểm tra kỹ thuật; dữ liệu này là tập phát triển dự án, không dùng kết quả pilot để tuyên bố ưu thế.

Kết quả tổng hợp giữ cả run thiếu/gián đoạn/lỗi, đường best-so-far, mốc 5/10/20, thời gian, token và chi phí. Trung bình/độ lệch chuẩn mẫu tính riêng dataset/phương pháp, luôn kèm số run hợp lệ; n=1 thì std=null. Thời gian đường cong là tổng `turn_elapsed_seconds`, chưa gồm lưu log; `wall_seconds` cấp session gồm overhead lưu log/resume.

## Lệnh tái lập

Từ gốc repo, sau `uv sync --frozen` và chuẩn bị dữ liệu:

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/freeze_benchmark.py --output-dir artifacts/week6/freeze_v1
.venv/bin/python scripts/freeze_benchmark.py --verify artifacts/week6/freeze_v1/manifest.json
.venv/bin/python scripts/run_benchmark.py --pilot --freeze artifacts/week6/freeze_v1/manifest.json --output-dir artifacts/week6/pilot_v1 --pause-after 3
.venv/bin/python scripts/run_benchmark.py --pilot --freeze artifacts/week6/freeze_v1/manifest.json --output-dir artifacts/week6/pilot_v1 --resume
```

Các thư mục freeze/pilot trên là tên bản nghiệm thu dự kiến; khi tái lập một phiên mới, dùng tên thư mục mới để giữ lịch sử. `--resume` dùng lại đúng tên cũ và cùng lựa chọn dataset/method/seed. Chỉ chạy lại tổng hợp, không gọi API/refit:

```bash
.venv/bin/python scripts/run_benchmark.py --output-dir artifacts/week6/pilot_v1 --summarize-only
```

Tuần 7 bỏ `--pilot`, dùng thư mục mới; có thể chọn tập con với `--datasets adult --methods random_search optuna_tpe --seeds 42`, nhưng cùng ma trận đã tạo phải giữ nguyên lựa chọn khi resume. Không chạy ma trận chính trong tuần 6. Toàn bộ ma trận được khóa theo thư mục để tránh hai process cùng điều phối; các run được chạy tuần tự.
