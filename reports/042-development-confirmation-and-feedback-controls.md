# 042 — Kiểm tra chất lượng chọn cấu hình và chuẩn bị đối chứng feedback

**Ngày:** 2026-11-17  
**Liên quan roadmap:** tuần 8, ưu tiên chất lượng thực tế theo báo cáo 041  
**Trạng thái:** hoàn tất thử nghiệm CPU và bộ dựng context/schema đối chứng; chưa chạy ablation API hay xác nhận trên dữ liệu độc lập.

## Kết quả chính

Agent v5 cộng xác nhận ứng viên trên development cải thiện 3/5 test, hòa 2/5; Blood tăng 0,607048 → 0,646823. Không phát sinh API; tổng nghiên cứu vẫn **4,71180360/5 USD**, còn **0,28819640 USD**.

| Dataset / seed | v5 trước xác nhận CV | v5 sau xác nhận CV | Thay đổi |
| --- | ---: | ---: | ---: |
| Blood / 42 | 0.669958 | 0.669958 | +0.000000 |
| Blood / 137 | 0.593247 | 0.613040 | +0.019793 |
| Blood / 2026 | 0.557938 | 0.657471 | +0.099533 |
| KC2 / 42 | 0.691176 | 0.691176 | +0.000000 |
| QSAR / 42 | 0.830181 | 0.839666 | +0.009485 |

Kết quả cho thấy cách chọn cấu hình cuối là một điểm cần cải thiện, bên cạnh policy khám phá. Chưa chứng minh CV lặp luôn tốt hơn hoặc feedback đã có tác dụng riêng.

## Công việc và quyết định

- Giữ runtime v4/v5 và benchmark cũ. Khóa shortlist trước khi chạy: incumbent, LR, model khác tốt nhất; tối đa ba ứng viên. Số ba và hai lần xác nhận là lựa chọn kỹ thuật giới hạn khối lượng pilot, không phải con số tối ưu lấy từ nguồn ngoài.
- Áp cùng selector cho sáu phương pháp trên ba seed Blood và seed 42 KC2/QSAR: 30 phiên. Shortlist chỉ đọc kết quả ML và config đã khóa của prefix v2/v5, không dùng score test. Khóa hai seed CV 731/991 từ trước; group theo toàn bộ X, giữ X trùng cùng fold. Dùng development hiện có, không thay test split.
- Mỗi ứng viên chạy hai bộ 3-fold CV; model seed giữ nguyên. Chọn theo mean của hai kết quả đầy đủ. Nếu không có ứng viên xác nhận đầy đủ thì giữ incumbent cũ và ghi fallback; thử nghiệm thực tế không có ca fallback. Không loại lỗi để chạy lại đến khi tốt.
- Khóa 30 lựa chọn trước khi đọc kết quả test cho báo cáo đối chiếu. Refit/test một lần mỗi cấu hình duy nhất và cache đúng cấu hình/data/seed trong cùng hợp đồng. Không sửa điểm CV trong raw log hoặc thay cấu hình theo test.
- Xây `quality_v1/feedback.py`: cùng system prompt/schema và metadata/lịch sử cấu hình cho cả hai nhánh; chỉ trường experiment_feedback có hoặc không có outcome. Evidence phải rỗng và reflection null nếu không có feedback. Python kiểm tra claim có cấu trúc khớp metric đã cung cấp; không nhận đã kiểm chứng mọi câu giải thích tự do.

## Đầu ra

- [Bản trình bày](../docs/QUALITY_CONFIRMATION_EXPERIMENT.md), [30 kết quả](../artifacts/quality_confirmation_v1/RESULTS.md), [hợp đồng/shortlist/folds](../artifacts/quality_confirmation_v1/contract.json), [khóa lựa chọn](../artifacts/quality_confirmation_v1/test_selections.json), [kiểm chứng](../artifacts/quality_confirmation_v1/verification.json).
- [Selector](../scripts/quality_v1/selection.py), [chạy CV](../scripts/run_quality_confirmation.py), [refit/test](../scripts/evaluate_quality_confirmation.py), [kiểm chứng artifact](../scripts/verify_quality_confirmation.py).
- [Bộ dựng context/schema đối chứng](../scripts/quality_v1/feedback.py), [payload có feedback](../artifacts/quality_confirmation_v1/matched_feedback/with_feedback.json), [payload không feedback](../artifacts/quality_confirmation_v1/matched_feedback/without_feedback.json), [kiểm chứng ranh giới](../artifacts/quality_confirmation_v1/matched_feedback/verification.json).

## Kiểm tra và số liệu thực tế

- 6 unit test đạt: shortlist giữ baseline/incumbent, ưu tiên model khác, xử lý thiếu lần xác nhận, tie ổn định; blind context bất biến khi thay metric/status/error, chỉ feedback field khác giữa hai nhánh, chặn claim không được cung cấp/sai số liệu.
- 116/116 experiment CV thành công, mỗi experiment ba fold. Có 176 phép kiểm tra logic, 60 được phục vụ bằng cache cấu hình tương đương theo metadata. Không coi 176 là số lần train thực tế.
- 12/30 incumbent thay đổi; đủ 30 test thành công từ 23 cấu hình refit duy nhất. Kiểm chứng nguồn và kết quả cũ không đổi, hash model mới, binding cấu hình chọn với measurement và lựa chọn khóa trước test. Các cấu hình không đổi tái lập score cũ.
- Với v5, chênh lệch test trung bình 5 ca +0,025762, thắng/hòa/thua 3/2/0 so với chính v5 trước xác nhận. Trung bình theo ca có Blood chiếm 3/5, không phải trung bình cân bằng dataset.

So sánh Blood theo cùng selector:

| Phương pháp | Chọn bằng CV ban đầu | Chọn sau xác nhận CV |
| --- | ---: | ---: |
| Agent v4 | 0.557601 | 0.557601 |
| Agent v5 | 0.607048 | 0.646823 |
| LLM không feedback | 0.629642 | 0.619701 |
| Random Search | 0.610456 | 0.588291 |
| Theo luật | 0.590957 | 0.584754 |
| Optuna TPE | 0.619320 | 0.588632 |

## Hạn chế và quyết định

Chưa triển khai selector này làm mặc định. TPE và một số baseline giảm sau chọn lại; hai lần CV không bảo đảm độ ổn định tổng quát. Có thêm tối đa 6 experiment CV mỗi phiên ngoài lượt search, nên kết quả không được gắn nhãn thành benchmark 24 lượt cũ. Khi thiết kế benchmark mới phải đăng ký tổng ngân sách ML/CPU và áp cùng chính sách cho các đối chứng.

Đây là lặp CV trên development từng được dùng tìm kiếm, không phải nested CV độc lập. Test cũng đã được xem từ trước. Chưa được dùng kết quả này để khẳng định độ tổng quát hóa hoặc tác dụng nhân quả của feedback. Không chấm điểm cao cho feedback chỉ vì v5 thắng bản không feedback vốn khác policy.

Bộ dựng context/schema đã kiểm thử nhưng chưa tích hợp thành vòng chạy live tương ứng và chưa đo ablation mới. Payload xuất từ một lịch sử chung chỉ kiểm tra ranh giới thông tin; không thay một cặp phiên tối ưu đầy đủ. Không có thay đổi mặc định hoặc chi phí API phát sinh ở đầu việc này.

## Bước tiếp theo

Thiết kế vòng chạy có/không feedback cùng policy và cách chọn cuối; kiểm tra parser/runner trước API. Khóa dữ liệu xác nhận tách khỏi các ca đã dùng sửa thiết kế và quy tắc kết luận trước khi đo. Giữ những cải tiến có bằng chứng như ứng viên, không tiếp tục tăng độ phức tạp hoặc tiêu tiền chỉ để tìm bảng điểm thuận lợi.
