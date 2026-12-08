# 011 — Rà soát trước tuần 6

**Ngày:** 16/10/2026  
**Liên quan roadmap:** kiểm tra nền tảng tuần 1–5 trước khi làm tuần 6  
**Trạng thái:** đã sửa và kiểm tra các lỗi phát hiện; chưa triển khai tuần 6.

## Kết quả chính

Cấu trúc và hướng đi phù hợp với project cá nhân: dữ liệu, registry/validator, runner, proposer và LLM được tách rõ. Giữ 8 model, 4 dataset với vai trò hiện hành và trọng tâm lập kế hoạch qua feedback; chưa cần thêm framework hoặc mở rộng tính năng.

## Công việc và quyết định

- **Audit:** chuyển logic từ CLI vào module riêng; thay `assert` bằng kiểm tra luôn chạy, kể cả với `python -O`. Đối chiếu cấu hình/quyết định/kết quả, tính lại incumbent và reflection từ lịch sử, kiểm tra schema hash và các thành phần token.
- **Resume và ghi đĩa:** từ chối checkpoint hoặc kết quả không khớp quyết định gốc trước khi ghi lại log; chỉ tăng số lượt hoàn thành sau khi lưu kết quả thành công.
- **Hướng đánh giá:** làm rõ ablation phải tránh lộ feedback qua memory/schema/retry. Trường reflection do schema cung cấp sẵn không được tính là bằng chứng LLM tự suy luận đúng. Cập nhật đề cương bị cũ và tiêu chí nghiệm thu tuần 6.

## Đầu ra

- Mã: [audit](../src/audit.py), [đối chiếu cấu hình](../src/llm/integrity.py), [Agent](../src/proposers/llm_agent.py), [session](../src/session.py).
- Tài liệu: [giao thức đánh giá](../docs/EVALUATION_PROTOCOL.md), [memory/resume](../docs/MEMORY_AND_RESUME.md), [roadmap](../ROADMAP.md).

## Kiểm tra và bằng chứng

- Lệnh `.venv/bin/python -m unittest discover -s tests -v`: **177 test đạt**, gồm 13 test rà soát mới; [log](../artifacts/review_before_week6/tests.log). Trước sửa, 7/8 test ban đầu tái hiện lỗi: [log trước sửa](../artifacts/review_before_week6/regressions_before_fix.log).
- Audit offline cả hai pilot cũ đều đạt kiểm tra tính nhất quán: [v1](../artifacts/review_before_week6/pilot_v1_audit.json) có 17/20 lượt ML thành công; [v2](../artifacts/review_before_week6/pilot_v2_audit.json) có 20/20 và 51 claim hợp lệ. Không gọi API hoặc chạy benchmark mới.

## Hạn chế và việc chưa làm

Audit kiểm tra sự nhất quán, không chứng minh toàn bộ diễn giải khoa học đúng hoặc log chống sửa đồng bộ. Chưa thể kết luận Agent tốt hơn baseline. Thay đổi source hash khiến phiên dở của mã cũ cần đúng phiên bản cũ để resume. Repo tại thời điểm rà soát chưa có commit.

## Bước tiếp theo

Tuần 6: hoàn thiện baseline theo luật và ablation → kiểm thử chống lộ feedback, quy trình refit/test và phục hồi → chốt rubric, hạn mức API, model snapshot và lưu commit → pilot nhỏ trên Breast Cancer rồi đóng băng benchmark.
