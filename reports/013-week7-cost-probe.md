# 013 — Đo chi phí trước benchmark tuần 7

**Ngày:** 23/10/2026  
**Liên quan roadmap:** tuần 7, kiểm tra chi phí trước khi chạy ma trận chính  
**Trạng thái:** hoàn thành hai phiên đo; dừng chờ người dùng quyết định ngân sách. Chưa hoàn thành tuần 7.

## Kết quả chính

Chạy thật **hai phiên, mỗi phiên 20 lượt ML**, trên Breast Cancer/seed 42 với **GPT-4o-mini `gpt-4o-mini-2024-07-18`**. Tổng chi phí API ước tính từ usage thực nhận là **0,0381282 USD**. Không chạy cả ma trận 45 phiên.

| Phiên | ML thành công | Phản hồi API | Input token (gồm cache) | Input được cache | Output token | Chi phí USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Agent có feedback | 20/20 | 22 | 163.530 | 33.792 | 11.665 | 0,0289941 |
| Agent không feedback | 20/20 | 22 | 67.122 | 49.024 | 4.571 | 0,0091341 |

Một phiên là **20 lượt thử ML**, không phải một lần gọi API. Lượt LR khởi tạo không gọi LLM; 19 quyết định tiếp theo cộng 3 đề xuất trùng bị từ chối tạo thành 22 response ở mỗi phiên. Tất cả các response, kể cả bị từ chối, đã được tính phí. Không có lỗi API hoặc attempts thiếu usage trong hai phiên này.

## Công việc và quyết định

- Người dùng nêu 0,01 USD làm ví dụ từ dự án khác, **không đặt đó làm trần dự án này**; yêu cầu đo 1–2 phiên rồi mới quyết định. Vì vậy chưa áp dụng trần USD mới hoặc tiếp tục benchmark chính.
- Giữ model, prompt, registry và giới hạn bản đóng băng tuần 6 để phép đo phản ánh triển khai hiện tại. Ngưỡng 500.000 token trong config là ngưỡng dừng, **không phải lượng token chắc chắn tiêu thụ hoặc giới hạn hóa đơn**.
- Dùng dataset phát triển Breast Cancer; không refit/test trong phép đo chi phí, không xem kết quả benchmark chính để sửa prompt. Không thay đổi source/config đã đóng băng.

## Đầu ra

- [Tổng hợp chi phí và kịch bản dự toán](../artifacts/week7/cost_probe_20261023/cost_summary.json).
- [Thiết lập phép đo](../artifacts/week7/cost_probe_20261023/probe.json), [log chạy](../artifacts/week7/cost_probe_20261023/run.log).
- [Audit Agent](../artifacts/week7/cost_probe_20261023/sessions/breast_cancer/llm_agent/seed_42/audit.json), [audit không feedback](../artifacts/week7/cost_probe_20261023/sessions/breast_cancer/llm_no_feedback/seed_42/audit.json).
- [Script hai phiên](../artifacts/week7/cost_probe_20261023/run_probe.py), [script tính lại chi phí offline](../artifacts/week7/cost_probe_20261023/summarize_cost.py).

## Kiểm tra và bằng chứng

Hai session đều hoàn tất và qua audit; model thực trả về khớp snapshot đã chọn. Xác minh lại bản đóng băng thành công. Không chạy lại bộ unit test vì source triển khai không thay đổi; bằng chứng mới là 40 lượt ML thật và 44 response API.

Đơn giá Standard kiểm tra ngày 23/10/2026: input 0,15 USD, cached input 0,075 USD, output 0,60 USD trên một triệu token. [Nguồn OpenAI](https://developers.openai.com/api/docs/pricing).

Công thức: `[(input − cached) × 0,15 + cached × 0,075 + output × 0,60] / 1.000.000`. Không tính cache hai lần. Trung bình mỗi response: khoảng 0,001318 USD với feedback và 0,000415 USD không feedback. Đây là quy đổi token đã đo, không phải số tiền đối soát từ hóa đơn tài khoản.

Ma trận chính dự kiến có **18 phiên LLM = 9 có feedback + 9 không feedback**; 27 phiên baseline còn lại không gọi API. Chi phí API dự kiến cho toàn bộ ma trận, **chưa gồm 0,0381282 USD phép đo này**:

| Giả định | Chi phí dự kiến |
| --- | ---: |
| Token và mức cache giống phép đo | 0,343154 USD |
| Cùng token, không có giảm giá cache | 0,399055 USD |
| Token gấp đôi phép đo, không giảm giá cache | 0,798109 USD |

## Hạn chế và việc chưa làm

Một dataset/seed mỗi biến thể chưa đại diện cho toàn bộ ma trận. Dataset summary, lịch sử, response và retry có thể thay đổi lượng token. Ba con số trên là kịch bản, không phải trần hoặc cam kết chi phí. Không cộng phí điện/máy local, thuế hay chi phí khác của tài khoản vào số API này.

Chưa chạy benchmark chính, chưa sửa hoặc thực thi giới hạn USD tổng. Không có cơ sở đánh dấu tuần 7 hoàn thành từ phép đo chi phí.

## Bước tiếp theo

Người dùng quyết định ngân sách tổng dựa trên số đo. Sau đó mới thực thi cơ chế dừng theo ngân sách đã chốt và lưu phiên bản thay đổi nếu cần, rồi tiếp tục benchmark tuần 7. Không tự coi dự toán trên là quyền chạy thêm.
