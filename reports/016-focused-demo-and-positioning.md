# 016 — Gọn phần trình bày và đối chiếu đóng góp với công cụ có sẵn

**Ngày:** 24/10/2026  
**Liên quan roadmap:** báo cáo tuần 4–6, nghiên cứu liên quan  
**Trạng thái:** hoàn tất tài liệu trình bày và demo offline; chưa chứng minh ưu thế hiệu năng.

## Kết quả chính

**Điều chỉnh theo yêu cầu trình bày ngày 24/10/2026:** tài liệu chính hiện dùng hoàn toàn bằng Markdown, có bảng context, số liệu và link mở bằng chứng; không yêu cầu chạy terminal. Giữ nguyên `RELATED_WORK.md` trong lần điều chỉnh này, chỉ ánh xạ các nhận định đã có với kết quả thật. Các mô tả “một lệnh” bên dưới ghi lại phương án chuẩn bị trước khi nhận yêu cầu mới.

Rút phần trình bày về **một tài liệu, một lệnh**, tập trung vào sản phẩm đã làm, kết quả thực chạy và điểm khác có bằng chứng. Có quyết định LLM thật để đối chiếu input/hypothesis/config/outcome; có demo tiêm lỗi để chứng minh validator chặn claim sai và model ngoài registry.

## Công việc và quyết định

- Viết lại kịch bản demo, đưa số liệu và ca thật lên ngay tài liệu chính; liên kết mã/artifact chỉ dùng khi hỏi sâu.
- Đối chiếu nguồn chính thức của Optuna, auto-sklearn, FLAML, LLAMBO và MLAgentBench; sửa tài liệu nghiên cứu liên quan. Optuna có thể chọn model/preprocessing; LLM lập kế hoạch, history và logging đã có tiền lệ. Không tuyên bố tính mới toàn cầu hoặc hiệu quả hơn từ việc có explanation.
- Bỏ các nhận định thiếu căn cứ như an toàn tuyệt đối, minh bạch 100%, TPE luôn kém ở budget nhỏ và LLAMBO chỉ dùng biến liên tục. Sửa metadata LLAMBO thành Liu và cộng sự, ICLR 2024, arXiv:2402.03921.
- Giữ nguyên lịch sử tài liệu cũ để truy vết; không đổi source, kết quả pilot hoặc rubric. Không gọi thêm API.

## Đầu ra

- [Context, quyết định và outcome thật trước lượt 3](../artifacts/demo_week456/week6_turn03_evidence.json), có file/dòng nguồn để truy vết.
- [Hai đề xuất trùng thực tế](../artifacts/demo_week456/week6_rejected_proposals.json).

- [Tài liệu chính dùng báo cáo](../docs/DEMO_WEEKS_04_06.md).
- [So sánh với nguồn và mã triển khai](../docs/RELATED_WORK.md).
- [Lệnh demo](../artifacts/demo_week456/show_evidence.py), [đầu ra đã chạy](../artifacts/demo_week456/presentation.txt).
- [Tài liệu so sánh trước khi sửa](../artifacts/demo_week456/RELATED_WORK_before_20261024.md): giữ lịch sử, không dùng như kết luận hiện hành.

## Kiểm tra và bằng chứng

Chạy `.venv/bin/python artifacts/demo_week456/show_evidence.py --section presentation`: đọc kết quả gốc tuần 4–6, audit claim/ablation và kiểm tra hash resume/model đạt. Hiện quyết định lượt 3 tuần 6; claim bị sửa thành 0,123456 bị chặn, model `invented_model` bị chặn. Hai trường hợp sau là tiêm lỗi có chủ đích, không gán cho API thật. Nguồn chính thức đã mở và dẫn tại tài liệu liên quan.

## Hạn chế và việc chưa làm

Đã chứng minh đặc điểm triển khai hiện hữu, chưa chứng minh các đặc điểm chưa từng có ở công trình khác hoặc tạo ưu thế thực nghiệm. Chưa chạy đối chứng auto-sklearn/FLAML/LLAMBO/MLAgentBench. Các số pilot lịch sử không thay cho benchmark nhiều dataset. Chất lượng diễn giải vẫn cần rubric và kết quả thực đo.

Đã kiểm tra liên kết tài liệu và đối chiếu các bản trích với request/schema/decision/outcome gốc; audit lại hai phiên LLM tuần 6 và phiên tuần 5. Không gọi thêm API hoặc sửa kết quả gốc.

## Bước tiếp theo

Trình bày tài liệu Markdown chính và bấm mở các bằng chứng liên quan; ghi phản hồi giảng viên. Tiếp tục đầu việc đánh giá phiên bản tối ưu chi phí riêng trước khi chốt phiên bản benchmark.

**Tinh gọn theo phản hồi tiếp theo:** mục 3 của tài liệu trình bày chỉ còn ba khác biệt có đối tượng đối chiếu cụ thể và kết quả/link minh chứng; bỏ bảng đặc điểm chung và diễn giải lặp. Giữ nguyên phần khảo sát, context và kết quả tuần.

**Sửa trọng tâm đối chiếu theo yêu cầu cuối:** đưa phần “vì sao chọn đề tài” lên đầu bản trình bày, đối chiếu trực tiếp các hướng tiếp cận của Optuna, auto-sklearn/FLAML, LLAMBO và agent MLAgentBench từ tài liệu chính thức; không lấy baseline tích hợp trong repo làm đối tượng định vị đề tài. Mỗi khác biệt có kết quả và link artifact. Phần nghiên cứu liên quan được giữ nguyên.

**Điều chỉnh trình bày:** bỏ phần lý do chọn đề tài đã thuộc tuần 1; bản hiện hành mở đầu bằng kết quả tuần 4–6, sau đó là khác biệt đã triển khai kèm minh chứng.

**Bổ sung phần giải thích vận hành:** tài liệu demo có luồng một phiên, phân biệt cấu trúc input với JSON Schema output, kiểm tra từ API/parser/evidence đến validator/audit/refit-test, và bảng cách năm phương pháp chọn cấu hình. Dẫn kết quả và mã tương ứng; không phát sinh thực nghiệm mới.

**Bổ sung ngày 24/10/2026 — minh chứng trọng tâm reasoning:** thêm chuỗi lượt 2–4 pilot tuần 6 vào tài liệu demo: chẩn đoán → giả thuyết → cấu hình → kết quả → cập nhật. Đối chiếu các dòng 3–7 của decisions.jsonl với dòng 2–4 results.jsonl; tính gap từ train-F1 trừ CV-F1. Giữ hai lần đề xuất LR trùng, kỳ vọng không đạt và điểm chưa nhất quán với conditional plan. Phân biệt cơ chế đã chạy với chất lượng reasoning/lợi ích feedback chưa chứng minh; dùng rubric đã có, không thay tiêu chí hoặc chấm benchmark từ ca minh họa. Chỉ cập nhật tài liệu, không gọi API/chạy ML mới.
