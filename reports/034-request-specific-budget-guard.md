# 034 — Sửa cách giữ ngân sách trước call và tính lại trần ứng viên

> **Cập nhật tiếp theo:** đã hoàn tất hai quỹ đạo; Maximize A tính được ứng viên 0,041 USD nhưng không đạt chất lượng trên tập xác nhận. Xem [báo cáo 035](035-budget-timeout-recovery.md). Các số bên dưới giữ kết quả tại thời điểm trước khôi phục.

**Ngày:** 2026-11-15  
**Liên quan roadmap:** hiệu chỉnh ngân sách trước benchmark  
**Trạng thái:** hoàn thành mã v2 và replay offline; chưa kích hoạt thay thế sáu trần v1.

## Kết quả chính

Đã bỏ cách tính ứng viên `max chi phí quan sát + 0,022548 USD`. Mã mới xét từng request thực tế trước khi cho phép gọi. Trên 356 response lưu sẵn, khoản giữ trước call nằm trong **0,009331–0,0106745 USD**, trung vị **0,010017875 USD**, thay cho 0,022548 USD cố định. Không gọi thêm API, không chạy lại ML.

| Nhóm | Trần v1 (USD) | Trần ứng viên v2 (USD) | Bằng chứng hiệu chỉnh |
| --- | ---: | ---: | --- |
| Target thấp hơn — A | 0,04 | 0,021 | Giữ 3/3 mốc target |
| Target cao hơn — A | 0,09 | 0,071 | Giữ 3/3 mốc target |
| Target thấp hơn — B | 0,06 | 0,041 | Giữ 3/3 mốc target |
| Target cao hơn — B | 0,04 | 0,022 | Giữ 3/3 mốc target |
| Maximize — A | 0,14 | Chưa chốt lại | 2 phiên đủ quỹ đạo; MAGIC bị gián đoạn |
| Maximize — B | 0,10 | 0,080 | Giữ 3/3 mốc 95% cải thiện quan sát |

Các số v2 là **ứng viên tính bằng replay**, không phải kết quả chạy live với trần mới. Ba case/nhóm không cho phép suy ra xác suất thành công trên người dùng mới. Không tự nâng số để ép mọi case thành công.

## Công việc và quyết định

### 1. Đếm request cụ thể thay cho 50.000 byte + 8.192 token

Dùng tiktoken `o200k_base` trên messages và response format chứa schema đã factor đúng như gửi đi. Tập hiệu chỉnh có 203 response: sai lệch dương lớn nhất giữa usage API và số token local bằng **0**, nên **không cộng allowance input**. Trên 153 response xác nhận cũ, chưa gặp lần nào usage input lớn hơn ước lượng này.

Đây là phép đếm local của bản tuần tự hóa request, không phải bộ đếm Chat Completions chính xác được nhà cung cấp cam kết. Kết quả phụ thuộc snapshot GPT-5 mini, schema và cách đóng gói hiện tại. Đổi model/payload phải kiểm tra lại; không áp profile này cho model khác.

Giữ nguyên output tối đa 4.000 token; không cắt output để làm bảng chi phí đẹp hơn. Phần này tương ứng tối đa 0,008 USD theo giá output đang đóng băng trong nghiên cứu. Mức giữ trước call vì vậy vẫn lớn hơn chi phí output trung bình; nó là điều kiện thực thi, không phải khoản cộng cố định vào trần nhóm.

### 2. Tính trần từ thời điểm được phép gọi và chất lượng đạt được

Với call i:

`reservation_i = (input_estimate_i × giá_input + 4000 × giá_output) / 1.000.000`

`cap_required(k) = max(cost_before_i + reservation_i), với i từ 1 đến k`

k là call đầu đạt target, hoặc đầu đạt 95% phần cải thiện của phiên Maximize hoàn tất. `cost_before_i` dùng usage đã ghi, tính giá input không-cache như quy tắc nghiên cứu cũ; không phải cộng thêm một call ngoài số thí nghiệm.

Từ các mức cap này dựng đường chi phí–số case đạt mốc. Ứng viên trong bảng là mức nhỏ nhất giữ toàn bộ mốc chất lượng đã quan sát của tập hiệu chỉnh, làm tròn lên 0,001 USD (phần làm tròn dưới 0,001 USD). Đây là quy tắc lựa chọn của dự án, không phải hằng số lấy từ bài báo. File replay còn giữ các mức thấp hơn và số case đạt tương ứng để xem đánh đổi, thay vì che đi các lựa chọn rẻ hơn.

Maximize A: hai mốc quan sát đủ quỹ đạo cần lần lượt 0,01725925 và 0,04075525 USD. Không dùng chúng để tuyên bố trần chung 0,041 USD đã xác nhận cho nhóm, vì phiên MAGIC thiếu phần cuối. Cũng không dùng chi phí của phiên gián đoạn làm đại diện chất lượng phiên hoàn tất như cách cũ.

### 3. Sửa hạch toán và dừng khi bất thường

Transport v2 kiểm tra cap phiên, cap giai đoạn và cap tổng trước call; ghi reservation trước IO. Timeout giữ trạng thái chưa đối soát và chặn gọi tiếp, không tự retry. Khi API trả usage vượt ước lượng, lưu **toàn bộ chi phí thực đã biết** rồi mới chặn các call tiếp theo; không để ledger chỉ giữ số reservation thấp hơn tiền đã phát sinh.

Cơ chế này phát hiện và dừng sau một lần ước lượng sai, **không thể hoàn tác chi phí của call đã gửi**. Vì input là ước lượng, không gọi đây là bảo đảm tuyệt đối không bao giờ vượt cap. Transport là opt-in, caller phải giữ khóa độc quyền ledger như runner hiện hành. Chưa nối vào runner chính hoặc tự mở đợt API mới.

## Kiểm tra và bằng chứng

- `python -m unittest tests.test_budget_v2`: **7 test đạt**, gồm chặn call trước IO; ba cấp ngân sách; timeout không gọi lại; và usage vượt reservation được lưu trước khi dừng.
- Replay **18 case hiệu chỉnh + 13 case xác nhận**, tổng **356 response có usage**. Hai khoản call chưa đối soát ở cuối quỹ đạo được lưu riêng `unreplayed_tail`, không biến thành response/chi phí đã biết.
- Với 7 target trong tập xác nhận: **6/7 đạt** tại trần ứng viên; giữ nguyên cả **6 target từng đạt** trong log cũ. Case APS seed 42 target 1 vốn không đạt, không thể quy thất bại đó cho việc giảm trần.
- Maximize B xác nhận: QSAR bị gián đoạn; APS dừng ở trần ngân sách sau 19/24 kết quả, best CV tăng từ 0,8568368 lên 0,9067834. APS có cải thiện nhưng thiếu quỹ đạo đủ 24 lượt để tính mốc 95% cuối phiên. Bản đầu đã diễn giải nhầm giá trị threshold thiếu thành không cải thiện; đối chiếu log ngày 15/11 đã sửa. Không ghi “0/2 do trần thấp”. Maximize A chưa có trần ứng viên được chốt, không có kết luận xác nhận trần mới.
- Đây là đối chiếu hồi cứu với log cũ, không phải tập xác nhận mới chưa từng xem. Replay giữ nguyên prompt và response cũ, không sinh lại quyết định dưới ngân sách mới; không chứng minh response tương lai hoặc quỹ đạo live sẽ giống log.

## Tham khảo ở đâu, phần nào do dự án thiết kế?

- [COCO — Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/) là căn cứ đánh giá cả hai chiều: chi phí để đạt target và chất lượng tại ngân sách cố định. COCO dùng tài nguyên đánh giá hàm; việc thay bằng USD API và sáu nhóm là thiết kế của dự án.
- [FrugalGPT, TMLR 2024](https://lchen001.github.io/papers/2024_FrugalGPT_TMLR.pdf) nghiên cứu đánh đổi chất lượng–chi phí dưới ngân sách. Không cung cấp công thức cộng 0,022548 USD, cũng không chứng minh sáu cap của dự án.
- [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create): `max_completion_tokens` giới hạn token sinh ra, gồm reasoning token; usage cung cấp token đã dùng. Giá, giới hạn output 4.000, cách đếm local và quy tắc chọn cap là cấu hình/phương pháp của dự án, không phải mức chi phí được OpenAI khuyến nghị.

Không có nguồn nào đã đọc bảo đảm một tỷ lệ cộng dư phù hợp cho mọi case. Vì vậy bản sửa dùng log và đường đánh đổi thực tế, thay vì thay 0,022548 bằng một tỷ lệ cộng dư khác.

## Đầu ra

- [Guard](../scripts/budget_v2/guard.py), [transport opt-in](../scripts/budget_v2/client.py), [dependency riêng](../scripts/budget_v2/requirements.txt).
- [Script replay](../scripts/replay_budget_v2.py), [test](../tests/test_budget_v2.py).
- [Profile input và hash nguồn](../artifacts/week7/budget_revision_v2/input_profile.json), [quỹ đạo, frontier và trần ứng viên](../artifacts/week7/budget_revision_v2/replay.json).

## Hạn chế và bước tiếp theo

Phải hoàn tất hoặc thay thế có kiểm soát case Maximize A bị gián đoạn, xác nhận chất lượng ở hai nhóm Maximize, rồi mới quyết định kích hoạt sáu cap mới. Không tăng cap để che case không cải thiện. Kết quả benchmark cũ tiếp tục ghi rõ dùng v1; không gắn nhãn đã chạy dưới v2. Mọi call mới phải nằm trong phần ngân sách đã duyệt còn lại và chạy theo giai đoạn.
