# 032 — Làm rõ benchmark lựa chọn LLM và tiêu chí còn thiếu

**Ngày:** 2026-11-15  
**Liên quan roadmap:** chọn model và đánh giá reasoning tuần 7–8  
**Trạng thái:** hoàn tất tổng hợp tiêu chí/số liệu vận hành đã đo; chưa chấm đủ rubric reasoning giữa ba LLM.

## Kết quả chính

Đã tạo [benchmark lựa chọn LLM](../docs/LLM_SELECTION_BENCHMARK.md) gồm định nghĩa và vai trò từng tiêu chí, bảng ba ứng viên trên sáu case, điểm mạnh/yếu và link bằng chứng. Tách khỏi phần đánh giá hệ thống sau lựa chọn model. Không gọi thêm API và không gán điểm reasoning chưa đo.

## Công việc và quyết định

- Giữ nguyên thứ tự tiêu chí trước chạy T → G → V → C: đạt target, cải thiện maximize chuẩn hóa, proposal thực thi/response, chi phí. Đây là quy tắc xếp hạng, không phải điểm tổng có trọng số.
- GPT-5 mini đạt 4/4 target, G 21,6843%, V 64/65; GPT-4.1 mini 4/4, 18,3301%, 46/49; GPT-5.4 nano 3/4, 13,7170%, 74/78. Mini 4.1 có chi phí thấp nhất. GPT-5 mini thắng theo tiêu chí cũ, chưa được chứng minh thắng reasoning.
- Bổ sung đặc tả chấm E/H/A/F/U, thang 0–2 và quy tắc lấy mẫu, N/A, tổng hợp theo case. Ghi rõ đặc tả bổ sung sau kết quả, không giả là tiêu chí đã dùng để chọn model trước đó.

## Đầu ra

[Tiêu chí, bảng benchmark và phạm vi kết luận](../docs/LLM_SELECTION_BENCHMARK.md). Báo cáo tổng hợp 031 được dẫn tới tài liệu này để tránh nhầm bảng so phương pháp với bảng chọn LLM.

## Kiểm tra và bằng chứng

Đọc lại [analysis](../artifacts/week7/model_selection_v1/analysis.json), [verification](../artifacts/week7/model_selection_v1/verification.json), đối chiếu số response, proposal, claim và tổng tiền theo model trên 18 cặp. Tổng claim 247 + 140 + 224 = 611; không biến số claim thành tỷ lệ đúng reasoning. Đã kiểm tra các link local của tài liệu mới. Không sửa mã/prompt/model hoặc artifact thực nghiệm đã khóa.

## Hạn chế và việc chưa làm

Sáu case, chưa lặp sampling LLM; GPT-5 mini dùng lịch sử và trần hiệu chỉnh bằng chính model đó. Chưa chấm đủ reasoning theo bộ tiêu chí đồng nhất giữa ba model, chưa có người chấm độc lập, chưa thử cùng snapshot context cho mọi ứng viên. 64 mẫu của đánh giá hệ thống không thay thế được phép so sánh nhiều LLM.

## Bước tiếp theo

Chấm log offline theo đặc tả bổ sung, xuất điểm từng tiêu chí và minh chứng; sau đó đánh giá lại mức độ đủ căn cứ của quyết định chọn model. Không thay benchmark đã chạy hay coi minh họa chọn lọc là điểm đại diện.

## Bổ sung theo yêu cầu quy đổi điểm /100

Ngày 15/11/2026: thêm bảng T 40 + G 30 + V 20 + C 10 và công thức cụ thể vào tài liệu benchmark. Đây là quy tắc cộng điểm sau kết quả, không thay giao thức cũ. GPT-4.1 mini 70,670095; GPT-5 mini 70,526279; GPT-5.4 nano 59,203724. Thứ hạng mới cho 4.1 mini dẫn khoảng 0,14 điểm, chưa đủ bằng chứng khẳng định hơn ổn định. Không đổi trọng số để giữ người thắng cũ; chưa đổi cấu hình model hoặc chấm giả điểm reasoning. Script `scripts/score_llm_selection.py` tái tạo điểm từ analysis đã có, không gọi API.

## Điều chỉnh tiếp theo theo yêu cầu người dùng

Bản điểm hiện hành v2: T/G/V = 50/30/20; bỏ điểm chi phí, yêu cầu từng case trong trần trước khi xếp hạng. GPT-5 mini 76,197604; GPT-4.1 mini 74,274538; Nano 60,589468. V được giải thích bằng tỷ lệ đề xuất thực thi trên API response, không phải reasoning đúng hoặc CV cải thiện. Lưu điểm v1 riêng, không sửa artifact thực nghiệm; tính lại v2 offline.
