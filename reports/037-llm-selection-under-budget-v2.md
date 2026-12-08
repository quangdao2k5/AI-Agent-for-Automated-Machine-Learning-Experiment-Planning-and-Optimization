# 037 — Tận dụng và hoàn thiện benchmark chọn LLM dưới trần v2

**Ngày:** 2026-11-16  
**Liên quan roadmap:** chọn LLM sau khi chốt trần ngân sách  
**Trạng thái:** hoàn tất 18 cặp model–case bằng replay có kiểm tra và một nhánh bổ sung; chưa chạy lại benchmark năm phương pháp.

## Kết quả chính

**GPT-5 mini low vẫn được chọn: 76,19/100**, tiếp theo GPT-4.1 mini **73,61**, GPT-5.4 nano low **60,55**. Giữ T/G/V = **50/30/20**, ngân sách không tính điểm. [Bản trình bày hiện hành](../docs/LLM_SELECTION_BENCHMARK.md), [cấu hình chọn model v2](../configs/selected_llm_v2.json).

| Xử lý dữ liệu cũ | Số cặp |
| --- | ---: |
| Giữ nguyên phần được chấm | 14 |
| Cắt tiền tố khi guard v2 không cho gọi tiếp | 2 |
| Dùng thêm response sẵn có trong log gốc | 1 |
| Chạy tiếp phần thiếu | 1 |

Không phải bỏ cả benchmark. GPT-5 mini/Diabetes có chi phí cũ 0,10234825 USD vượt cap mới 0,089; nano/Madelon có 0,02565675 vượt 0,022. Hai trường hợp chỉ được chấm tiền tố trước khi hết ngân sách, lần lượt 19 và 7 response. GPT-5 mini/Breast-w dùng thêm 4 response gốc được guard mới cho phép.

## Công việc và quyết định

- Giữ nguyên ba snapshot, cùng sáu case/fold/seed/target có witness, prompt, registry, validator và 24 slot ML. Không lấy bốn case xác nhận trần mới làm bộ chọn model hoặc fit lại trần để thay đổi thứ hạng.
- Dùng profile token riêng từng snapshot để replay admission trước từng request; không chỉ so chi phí cuối phiên. Profile fit từ log cũ, giữ cố định trước phần gọi bổ sung; không khẳng định có xác nhận độc lập về độ chính xác bộ đếm token.
- Chỉ mở nhánh GPT-4.1 mini/Breast-w vốn dừng vì guard cũ. Giữ nguyên 20 kết quả đã commit, xác minh không có request chưa rõ usage ở điểm dừng cũ: client kiểm tra cap trước khi gửi/ghi reservation, các response trong quyết định khớp toàn bộ ledger.
- Thêm 4 response: 2 experiment thành công, rồi 2 output liên tiếp bị từ chối với lỗi `Action type does not match actual configuration changes`. Dừng đúng giao thức tại 22 kết quả, không sửa prompt riêng hoặc gọi tiếp để làm đẹp V. Best không tăng.
- Không chạy lại các phiên kết thúc vì output lỗi: đó là kết quả benchmark hợp lệ. Không thay dữ liệu v1, không gắn lại benchmark hệ thống cũ thành v2.

## Kiểm tra và bằng chứng

[Analysis](../artifacts/week7/model_selection_v2/analysis.json) có 18 dòng case và điểm từng thành phần; [RESULTS](../artifacts/week7/model_selection_v2/RESULTS.md) dẫn tới quyết định gốc cho từng dòng.

Kiểm tra đã đạt: hash mã nguồn/parent cũ khớp; checksum kết quả commit đúng; lịch sử/memory được dựng lại và khớp context; evidence và cấu hình của quyết định thực thi được kiểm chứng; số lượt còn lại đúng `24 − số kết quả trong lịch sử`; chỉ giữ các response trước điểm admission thất bại; cả 18 tiền tố nằm trong cap. Prefix 20 kết quả của nhánh bổ sung giữ nguyên byte. Bốn response mới có usage hợp lệ, không có call chưa đối soát hoặc `budget_anomaly`.

V lần lượt là **63/64, 48/53, 71/75**. Các output bị từ chối không được loại khỏi mẫu số. Trọng số và cách đo G không thay: không chuẩn hóa để người thắng nhận tự động 30/30. Không chấm thêm reasoning bằng suy đoán từ kết quả tăng điểm.

## Chi phí

Đợt này chỉ thêm **0,01454680 USD theo usage**; **0,01665880 USD tính vào ngân sách** (giá không giảm cache). Không cộng lại chi phí log tái sử dụng vào chi tiêu mới. Tổng nghiên cứu **4,24144285/5 USD**, còn **0,75855715 USD**. Không tăng ngân sách.

## Đầu ra

- [Benchmark chọn model v2](../docs/LLM_SELECTION_BENCHMARK.md), [bản v1 lưu riêng](../docs/LLM_SELECTION_BENCHMARK_V1.md).
- [Selected LLM v2](../configs/selected_llm_v2.json), [verification](../artifacts/week7/model_selection_v2/verification.json).
- [Mã replay/chấm điểm](../scripts/rebenchmark_selection_v2.py), [extension](../scripts/extend_selection_v2.py), [xuất bằng chứng và lựa chọn](../scripts/publish_selection_v2.py).
- [Guard nhiều snapshot](../scripts/selection_v2/guard.py), [client](../scripts/selection_v2/client.py). Runtime v1 và guard đã đóng băng của nghiên cứu ngân sách không bị sửa.

## Giới hạn và bước tiếp theo

Đây là chọn lại model theo trần v2 bằng tiền tố lịch sử và phần bổ sung, không phải 18 lần chạy độc lập mới. Model tốt nhất quan sát trong ba cấu hình trên sáu case/seed 42 chưa phải ưu thế có ý nghĩa thống kê, cũng chưa phải tốt nhất về reasoning. Cap được hiệu chỉnh bằng GPT-5 mini; cần giữ giới hạn này khi trình bày tính công bằng ngân sách.

Lựa chọn cho các lượt chạy tiếp theo vẫn là GPT-5 mini low theo `selected_llm_v2.json`. Benchmark năm phương pháp và test score cũ vẫn thuộc policy v1; nếu muốn kết luận hiệu năng hệ thống dưới v2 thì đó là đầu việc riêng, không dùng việc đã chọn lại model để thay thế.
