# Benchmark chính — main-benchmark-v1

Đăng ký trước chạy ngày 14/11/2026. Đây là phép so sánh chính, tách khỏi hiệu chỉnh trần và chọn LLM.

## Phạm vi và câu hỏi

45 phiên: KC2 (OpenML 1063, lỗi phần mềm), Blood Transfusion (1464, hiến máu), QSAR biodegradation (1494, hóa học) × seed 42/137/2026 × Random Search, Optuna TPE, luật cố định, LLM có feedback và LLM không feedback. Các dataset thuộc partition xác nhận ngân sách; chưa dùng chọn LLM nhưng đã xem một số CV trong hiệu chỉnh ngân sách. Không gọi đây là ba dataset hoàn toàn chưa tiếp xúc.

Chọn ba lĩnh vực, hai profile numeric và một profile structured numeric; không chọn theo kết quả mới hoặc yêu cầu Agent phải thắng. Thay ma trận Adult/Credit/Spambase cũ vì policy hiện hành chỉ được hiệu chỉnh trên bộ numeric có nguồn/witness. Không áp trần numeric sang Adult categorical chưa được kiểm chứng.

Nhiệm vụ chính là maximize macro-F1 trong ngân sách. Bộ đánh giá sáu nhóm đạt ngưỡng/maximize đã có ở báo cáo 028 là thí nghiệm riêng; không giả rằng 45 phiên này kiểm tra đủ sáu nhóm. Chỉ kết luận trên ba dataset và ba split seed này.

## Điều kiện chung

- GPT-5 mini snapshot 2025-08-07, effort low; không thay model, prompt, luật, registry sau khi xem benchmark.
- Tám model ML, fold/seed và runner chung. Mỗi phiên tối đa 24 kết quả, gồm LR khởi tạo đã có sẵn, được đưa cho mọi phương pháp. Optuna vẫn observe LR thành trial đầu tiên; không bỏ qua trial khởi tạo khi tái sử dụng kết quả.
- Mỗi đề xuất có tối đa hai lần thử trước khi kết thúc `invalid_output_stop`; cấu hình trùng/không hợp lệ không train, API vẫn tính phí. Train timeout 120 giây; lỗi train chiếm một slot và phản hồi cho các phương pháp có feedback.
- Maximize A: 0,14 USD/phiên LLM; B: 0,10 USD. Tổng trần tối đa hai biến thể LLM là 2,28 USD; cộng lịch sử 2,34309155 USD vẫn dưới 5 USD. Không tăng trần hoặc tự bỏ run lỗi để làm đẹp kết quả.
- Ba phương pháp local không dùng API; vẫn chịu cùng giới hạn 24 kết quả và timeout ML. Báo riêng số lượt thực chạy; không tuyên bố mọi phương pháp tiêu cùng tiền hay số lượt thực tế.
- Giá và guard dùng chính bản hiệu chỉnh đã khóa; request chỉ gửi khi đủ dự phòng trong trần phiên/giai đoạn/tổng đợt. Giữ toàn bộ reservation nếu mất usage và dừng để đối soát; không tự retry request không rõ kết quả.

## Ablation và kiểm chứng

Full Agent giữ nguyên v4. No-feedback dùng bộ quan sát cho phép riêng từ tuần 6: chỉ metadata development, ngân sách lượt và cấu hình đã thử; không gửi metric, outcome, lỗi train, xếp hạng, best ID hoặc reflection. Output không có evidence/reflection và conditional plan dùng định dạng của biến thể đó. Đây là ablation cả gói feedback, không khẳng định chỉ một trường memory tạo ra khác biệt. Kiểm thử với giá trị đánh dấu để xác nhận đổi outcome không đổi input/schema của ablation.

Giữ quy ước action_type so với incumbent của full Agent, kể cả hạn chế đã phát hiện ở bước chọn LLM. Không sửa prompt hay validator giữa benchmark. Validator không chứng minh toàn bộ lập luận tự do đúng; lỗi protocol không tự đồng nghĩa cấu hình ML không khả thi.

## Kết quả cuối và báo cáo

Sau khi cả 45 search hoàn tất mới mở test. Mỗi run chọn incumbent bằng CV (hòa điểm giữ cấu hình trước), refit development, đánh giá test đúng split một lần; ghi cấu hình lựa chọn trước khi đọc kết quả test. Timeout 120 giây; giữ lỗi, không chọn cấu hình khác bằng test. Lưu model và checksum.

Báo từng seed và mean/sample std theo dataset: best CV, test macro-F1, mốc 5/10/20/24, số experiment, lỗi, phí usage/bảo thủ. Run dừng sớm carry-forward incumbent ở mốc sau và công khai trạng thái, không giả đã chạy đủ. Với ba split, báo chênh lệch ghép cặp và số thắng/hòa/thua; không suy diễn ý nghĩa thống kê phổ quát. Test không được dùng chỉnh prompt hoặc chọn LLM.

Reasoning theo rubric đã có: mẫu cố định các lượt thực thi 2/10/20, lượt đầu sau không cải thiện và sau lỗi ML nếu có. Ghi thiếu mẫu nếu dừng sớm; đọc giả thuyết/cấu hình/kỳ vọng/feedback, tách kiểm tra tự động và nhận xét thủ công. No-feedback ghi N/A cho cập nhật theo feedback, không tính thành 0. Một người chấm, có chủ quan; không dùng độ dài giải thích làm bằng chứng suy luận tốt.

## Bằng chứng tái lập

[Cấu hình](../configs/main_benchmark_v1.json), [runner](../scripts/main_benchmark.py). Contract và source archive khóa trước khi chạy trong artifacts/main_benchmark_v1; ledger gồm cả hai biến thể LLM. Mỗi phương pháp local có journal ask/tell/reject để resume đúng RNG/Optuna; các phiên LLM dùng checkpoint và liên kết response→cấu hình→kết quả.
