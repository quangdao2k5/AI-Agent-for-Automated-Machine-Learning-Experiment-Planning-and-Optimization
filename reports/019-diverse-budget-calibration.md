# 019 — Hiệu chỉnh chi phí trên nhiều loại yêu cầu tối ưu

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày:** 26–27/10/2026  
**Liên quan roadmap:** chuẩn bị ngân sách/model trước benchmark tuần 7  
**Trạng thái:** Hoàn thành calibration và bốn phiên xác nhận ngân sách; chưa hoàn thành benchmark tuần 7.

> Cập nhật sau feedback 27/10/2026: các trần 4/10/20 lượt trong báo cáo này là kết quả thăm dò lịch sử, không phải chính sách cấp trần theo loại yêu cầu. Hướng hiện hành và tiêu chí chất lượng nằm ở [giao thức mới](../docs/REQUEST_BUDGET_STUDY.md).

## Kết quả chính

- Đã chạy ma trận **48 phiên** (47 hoàn tất, một gián đoạn) và **4 phiên xác nhận 20 lượt đều hoàn tất**; tổng **517 experiment ML thành công**, gồm 437 ở calibration và 80 ở xác nhận.
- Tổng chi phí từ usage API: **0,546633 USD** (0,486832 + 0,059801). Tổng tính vào ngân sách gồm giá không cache và dự phòng các request chưa rõ phí: **0,817478 USD < 1 USD**. Một request timeout và hai request model bị từ chối được giữ dự phòng, không coi là miễn phí.
- Đã đối chiếu **1.122 claim có cấu trúc** và chi phí từng response; năm test calibration đạt. Có khuyến nghị trần **0,03 / 0,04 / 0,05 USD cho cả phiên** theo phạm vi đã thử; chưa chốt model reasoning tốt nhất hoặc benchmark chính.

## Công việc và quyết định

Thực nghiệm tám yêu cầu × ba LLM × hai seed, cùng registry tám model và các fold CV. [Ma trận và cách chọn yêu cầu](../docs/BUDGET_POLICY_20261027_HISTORY.md#6-thực-nghiệm-hiệu-chỉnh-theo-yêu-cầu--26102026) gồm khởi tạo, tìm kiếm phi tuyến, dữ liệu hỗn hợp/thiếu, lệch lớp, cải thiện baseline yếu/mạnh, nhiều feature nhiễu và mục tiêu rất cao trên dữ liệu nhiễu.

Mỗi phiên dùng 4 hoặc 10 lượt ML (bao gồm LR đầu tiên), không dừng ngay khi đạt mục tiêu để quan sát diễn biến. Chi phí tại lần đầu đạt mục tiêu lưu riêng. Hai ca tìm kiếm không có ngưỡng thành công được chứng minh, vì vậy không gán tỷ lệ “đạt”. Ngưỡng các ca khác là yêu cầu ví dụ đặt trước, không phải chuẩn phân loại dễ/khó.

- Nguồn bên ngoài: [BudgetMLAgent, AIDE và MLE-bench](../docs/BUDGET_POLICY_20261027_HISTORY.md#1-nghiên-cứu-bên-ngoài-cho-biết-gì) cho căn cứ thiết kế và các mốc ứng viên 0,05/0,12/0,25 USD. **Các paper không công bố trần chuẩn áp dụng cho project này**; hiệu chỉnh cụ thể dựa trên thử nghiệm này.
- Model giá thấp được thử: GPT-4o-mini, GPT-5 nano và GPT-5.4 nano. GPT-4.1 nano trả lỗi retired/deprecated, giữ bằng chứng và chuyển sang contract mới trước khi chạy so sánh.
- Không đổi prompt/schema/giá/model giữa các phiên v2. Dùng memory với tên metric rõ ràng; log quyết định và kết quả liên kết bằng experiment/response ID.
- Sau timeout, tiếp tục phiên khác với toàn bộ khoản giữ chỗ của request lỗi được tính vào ngân sách có tính khoản dự phòng. Không retry phiên gián đoạn, không bỏ chi phí lỗi, không xem chi phí chưa rõ là bằng 0.

## Kết quả theo yêu cầu và model

Bảng chỉ tính trung bình trên **phiên hoàn tất**; số trong cột n cho biết mẫu thực tế (tối đa 2). F1 là best CV macro-F1, không phải test. Tiền là USD API/phiên tính từ token và bảng giá, đã gồm request lỗi đầu ra/trùng có usage. “Đạt” là đạt yêu cầu đo lường, không đồng nghĩa chạy đủ lượt.

| Yêu cầu | LLM | n | Đạt | Best F1 TB | Tăng so LR TB | USD TB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Dữ liệu nhiễu, F1 ≥ 0,99 | gpt-4o-mini | 2 | 0/2 | 0.74016 | 0.06794 | 0.00778 |
| Dữ liệu nhiễu, F1 ≥ 0,99 | gpt-5-nano | 2 | 0/2 | 0.75597 | 0.08375 | 0.00658 |
| Dữ liệu nhiễu, F1 ≥ 0,99 | gpt-5.4-nano | 2 | 0/2 | 0.76145 | 0.08923 | 0.02008 |
| Khởi tạo | gpt-4o-mini | 2 | 2/2 | 0.93177 | 0.08248 | 0.00225 |
| Khởi tạo | gpt-5-nano | 2 | 2/2 | 0.95188 | 0.10258 | 0.00215 |
| Khởi tạo | gpt-5.4-nano | 2 | 2/2 | 0.96687 | 0.11758 | 0.00515 |
| Nhiều feature, F1 ≥ 0,85 | gpt-4o-mini | 2 | 0/2 | 0.81728 | 0.15987 | 0.00842 |
| Nhiều feature, F1 ≥ 0,85 | gpt-5-nano | 2 | 0/2 | 0.82050 | 0.16308 | 0.00613 |
| Nhiều feature, F1 ≥ 0,85 | gpt-5.4-nano | 2 | 0/2 | 0.82733 | 0.16992 | 0.01778 |
| Lệch lớp, F1 ≥ 0,80 | gpt-4o-mini | 2 | 0/2 | 0.68103 | 0.09690 | 0.00893 |
| Lệch lớp, F1 ≥ 0,80 | gpt-5-nano | 2 | 0/2 | 0.66222 | 0.07809 | 0.00694 |
| Lệch lớp, F1 ≥ 0,80 | gpt-5.4-nano | 2 | 0/2 | 0.67130 | 0.08717 | 0.01927 |
| Hỗn hợp + thiếu | gpt-4o-mini | 2 | — | 0.82184 | 0.14083 | 0.00781 |
| Hỗn hợp + thiếu | gpt-5-nano | 2 | — | 0.82373 | 0.14272 | 0.00720 |
| Hỗn hợp + thiếu | gpt-5.4-nano | 2 | — | 0.81932 | 0.13832 | 0.01937 |
| Tìm kiếm phi tuyến | gpt-4o-mini | 2 | — | 0.95623 | 0.10135 | 0.00790 |
| Tìm kiếm phi tuyến | gpt-5-nano | 2 | — | 0.95310 | 0.09822 | 0.00675 |
| Tìm kiếm phi tuyến | gpt-5.4-nano | 2 | — | 0.95686 | 0.10198 | 0.01738 |
| Vượt baseline mạnh +0,005 | gpt-4o-mini | 2 | 0/2 | 0.97747 | 0.00000 | 0.00853 |
| Vượt baseline mạnh +0,005 | gpt-5-nano | 2 | 0/2 | 0.97747 | 0.00000 | 0.00591 |
| Vượt baseline mạnh +0,005 | gpt-5.4-nano | 2 | 0/2 | 0.97747 | 0.00000 | 0.01834 |
| Vượt baseline yếu +0,01 | gpt-4o-mini | 1 | 1/1 | 0.95500 | 0.09500 | 0.00775 |
| Vượt baseline yếu +0,01 | gpt-5-nano | 2 | 2/2 | 0.94623 | 0.09135 | 0.00757 |
| Vượt baseline yếu +0,01 | gpt-5.4-nano | 2 | 2/2 | 0.95498 | 0.10011 | 0.01884 |


## Xác nhận 20 lượt và khuyến nghị ngân sách

Sau ma trận ba model, chọn **GPT-5 nano làm ứng viên ưu tiên về chi phí**: trung bình rẻ nhất ở cả tám nhóm. Bảng dưới cho thấy đánh đổi về độ hợp lệ; chưa kết luận model này reasoning tốt nhất hoặc chốt làm model benchmark chính.

| LLM | Phiên hoàn tất | ML thành công / lượt đã ghi | Đầu ra không hợp lệ | Cấu hình bị từ chối* | Khoảng USD/phiên hoàn tất |
| --- | ---: | ---: | ---: | ---: | --- |
| gpt-4o-mini | 15/16 | 144/145 | 5 | 1 | 0.00215–0.00961 |
| gpt-5-nano | 16/16 | 145/148 | 11 | 11 | 0.00171–0.00855 |
| gpt-5.4-nano | 16/16 | 148/148 | 9 | 2 | 0.00505–0.02113 |

*Đính chính 27/10: trường `duplicates` của harness cũ đếm mọi đề xuất bị validator từ chối, gồm cấu hình sai kiểu/ngoài miền, không chỉ cấu hình trùng. Bảng giữ số đo lịch sử và sửa nhãn; xem [phát hiện tại gate mới](../docs/REQUEST_BUDGET_STUDY.md#phát-hiện-và-sửa-tại-gate--phiên-bản-v2).*

Chạy thêm **4 phiên 20 lượt** trên dữ liệu hỗn hợp/thiếu và nhiều feature, hai seed, trần **0,05 USD/phiên**, **0,10 USD tổng bổ sung**, cùng trần bảo vệ toàn đợt dưới 1 USD. Đây là phép xác nhận sau chọn model, không phải so sánh model độc lập. [Contract](../artifacts/week7/budget_confirmation_20/contract.json), [verification](../artifacts/week7/budget_confirmation_20/verification.json).

| Ca / seed | Trạng thái | ML thành công | Best CV ở lượt 10 | Best CV cuối | USD cả phiên | Đạt mục tiêu |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| [high_dim_target / 137](../artifacts/week7/budget_confirmation_20/sessions/high_dim_target/seed_137/gpt-5-nano-2025-08-07/summary.json) | completed | 20/20 | 0.84729 | 0.84729 | 0.01573 | Chưa đạt |
| [high_dim_target / 42](../artifacts/week7/budget_confirmation_20/sessions/high_dim_target/seed_42/gpt-5-nano-2025-08-07/summary.json) | completed | 20/20 | 0.80868 | 0.80868 | 0.01497 | Chưa đạt |
| [mixed_search / 137](../artifacts/week7/budget_confirmation_20/sessions/mixed_search/seed_137/gpt-5-nano-2025-08-07/summary.json) | completed | 20/20 | 0.83749 | 0.84241 | 0.01373 | Không đặt ngưỡng |
| [mixed_search / 42](../artifacts/week7/budget_confirmation_20/sessions/mixed_search/seed_42/gpt-5-nano-2025-08-07/summary.json) | completed | 20/20 | 0.80867 | 0.80997 | 0.01538 | Không đặt ngưỡng |

So sánh lượt 10 với lượt cuối **trong cùng phiên** cho thấy diễn biến khi tiếp tục tìm kiếm; không phải chứng minh nhân quả từ việc so hai run LLM độc lập. Không dùng mức tăng ngân sách để cam kết đạt ngưỡng.

**Tổng hai giai đoạn:** tiền API từ usage **0.546633 USD**; tổng tính vào ngân sách gồm giá không cache, request timeout và dự phòng hai request model bị từ chối **0.817478 USD < 1 USD**. Đây là ước tính theo token/giá, không phải đối soát hóa đơn.

**Trần tạm thời cho cả yêu cầu**, với GPT-5 nano, cùng cấu trúc context/registry và giới hạn output của phép thử:

| Phạm vi yêu cầu | Lượt ML tối đa | Trần cả phiên (USD) | Chi phí đã đo (USD/phiên) | Căn cứ |
| --- | ---: | ---: | --- | --- |
| Khởi tạo/khảo sát | 4 | **0.03** | 0.00171–0.00260 | Replay guard từ ledger, làm tròn lên 1 cent |
| Tìm kiếm/cải thiện trong phạm vi thử | 10 | **0.04** | 0.00571–0.00855 | Replay guard từ ledger, làm tròn lên 1 cent |
| Tìm kiếm mở rộng, khai báo từ đầu | 20 | **0.05** | 0.01373–0.01573 | Chạy xác nhận trực tiếp ở trần này |

Hai mức đầu được suy ra bằng `max(chi phí không cache trước call + reservation của call)` trên các phiên đã hoàn tất, rồi làm tròn lên 1 cent. Replay ledger xác nhận các call đã quan sát đều được phép dưới trần tương ứng; **chưa chạy mới ở đúng hai trần đó**. Mức 0,05 USD được kiểm tra trực tiếp trong giai đoạn xác nhận 20 lượt. [Số liệu và công thức máy đọc được](../artifacts/week7/budget_confirmation_20/budget_recommendations.json), [script tạo khuyến nghị](../scripts/build_budget_recommendations.py).

Đây là ba mức cho **phạm vi yêu cầu đã khai báo trước**, chưa phải bảng “dễ/vừa/khó” được xác thực khoa học. Dữ liệu chưa chứng minh các mục tiêu khó cần 0,12 hay 0,25 USD. Với ca lệch lớp, baseline mạnh, nhiều feature hoặc mục tiêu 0,99 chưa đạt, **chưa xác định được ngân sách đủ để đạt mục tiêu**. Mức đề xuất giới hạn chi, không bảo đảm chất lượng.

Phân nhóm hiện là thủ công dựa trên mục tiêu/phạm vi yêu cầu; **chưa tích hợp bộ phân loại hay policy tự động vào runtime benchmark chính**. Không tự cấp thêm tiền khi kết quả thấp. Không áp mức của một snapshot sang model khác: chi phí và guard khác nhau; GPT-5.4 nano có phí đo được thấp nhưng reservation toàn context lớn, đây là giới hạn kỹ thuật của guard hiện tại.

## Đầu ra

- [Cấu hình các yêu cầu/model/giá/trần](../configs/budget_calibration.json), [contract và checksum nguồn](../artifacts/week7/budget_calibration_v2_20261025/contract.json).
- [Bảng tổng hợp](../artifacts/week7/budget_calibration_v2_20261025/comparison.csv), [phân tích từng phiên và chi phí đạt mục tiêu](../artifacts/week7/budget_calibration_v2_20261025/analysis.json), [ledger từng API attempt](../artifacts/week7/budget_calibration_v2_20261025/ledger.jsonl).
- [Harness chạy](../scripts/run_budget_calibration.py), [tiếp tục với khoản dự phòng lỗi](../scripts/continue_budget_calibration.py), [kiểm chứng/tổng hợp offline](../scripts/summarize_budget_calibration.py).
- [Lỗi model đầu tiên](../artifacts/week7/budget_calibration_20261025/diagnostic_error.json), [policy tiếp tục](../artifacts/week7/budget_calibration_v2_20261025/continuation_policy.json).

## Kiểm tra và bằng chứng

[Verification](../artifacts/week7/budget_calibration_v2_20261025/verification.json) kiểm tra checksum mã/cấu hình, cùng dữ liệu/fold và LR đầu cho cùng ca/seed, best score từ kết quả gốc, cấu hình hợp lệ, đề xuất khớp cấu hình chạy, liên kết response ID, các claim số liệu, từng checkpoint mục tiêu, chi phí tính lại từ input/cached/output token và trần tổng. Không gọi API khi kiểm tra offline.

Năm [test calibration](../tests/test_budget_calibration.py) đạt: dữ liệu/fold/tiêu chí mục tiêu; chặn call vượt trần; giữ reservation sau lỗi network; khoản chưa rõ được trừ ở cả guard phiên và toàn đợt khi tiếp tục; phần xác nhận 20 lượt dùng ngân sách còn lại của cùng trần tổng. [Log test](../artifacts/week7/budget_calibration_v2_20261025/calibration_tests.log).

## Hạn chế và việc chưa làm

- Hai seed dữ liệu/ML, không cố định API seed; phần lớn dữ liệu tổng hợp quy mô nhỏ; chưa đủ khẳng định tổng quát hoặc suy ra trần cho dataset lớn. Các ngưỡng là yêu cầu ví dụ, không bảo đảm khả thi.
- Guard giữ chỗ theo toàn bộ context: 0,0216 USD/call cho 4o-mini/5-nano và 0,085 USD/call cho 5.4-nano. **Đây là dự phòng kỹ thuật, không phải chi phí đo được cần cho nhiệm vụ**. Có thể khiến trần thấp chặn sớm dù request thực tế rẻ.
- Ma trận so model dùng 4/10 lượt; xác nhận 20 lượt chỉ gồm hai ca với GPT-5 nano. Chưa có đối chứng đủ rộng để kết luận chi thêm làm tăng tỷ lệ đạt.
- Chưa chấm rubric định tính, chưa so 5 phương pháp trên benchmark chính, chưa sử dụng test score. Không chọn model chỉ vì giá rẻ nhất.

## Bước tiếp theo

Dùng bảng trên làm khuyến nghị trần tạm thời cho phạm vi tương ứng; giữ các mục tiêu chưa đạt là câu hỏi mở. Sau khi thống nhất hướng tiếp theo, đánh giá reasoning của ứng viên, đưa policy đã chọn vào runtime chính và đóng băng ma trận benchmark. Không chạy benchmark chính trong đầu việc này.
