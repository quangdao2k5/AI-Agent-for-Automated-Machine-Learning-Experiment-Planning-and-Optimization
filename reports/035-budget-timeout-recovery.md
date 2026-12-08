# 035 — Khôi phục hai phiên xác định ngân sách bị timeout

> **Bước tiếp theo đã hoàn tất 16/11:** hiệu chỉnh mở rộng và xác nhận mới đã chốt v2. Xem [báo cáo 036](036-expanded-budget-confirmation.md). Các mức bị loại ở báo cáo này là ứng viên trước đó.

**Ngày:** 2026-11-15  
**Liên quan roadmap:** xác định trần theo nhóm yêu cầu  
**Trạng thái:** hoàn tất khôi phục hai quỹ đạo và kiểm chứng; chưa kích hoạt hai trần Maximize ứng viên vì không đạt kiểm tra chất lượng.

## Công việc và quyết định

Hai phiên lỗi hạ tầng được xác định từ log: MAGIC seed 42 dừng sau 21/24 kết quả, QSAR seed 42 dừng sau 18/24; cả hai ghi `APITimeoutError`. Lỗi này khác với phiên chạy đầy đủ nhưng không tìm được cấu hình tốt hơn LR. Không có bằng chứng đủ để kết luận timeout xuất phát từ gateway, mạng hay xử lý phía nhà cung cấp.

Chạy lại đúng hai case đã chọn trước, trong thư mục riêng. Giữ model GPT-5 mini snapshot 2025-08-07, reasoning low, output 4.000, dữ liệu/fold/seed, không gian hành động và 24 kết quả ML bao gồm LR. Không lấy lần nào điểm cao hơn: quỹ đạo chạy lại hoàn tất thay cho quỹ đạo thiếu trong bản phân tích sửa đổi, nhưng log và chi phí phiên cũ vẫn được giữ.

Transport mới dùng timeout 180 giây và không tự retry HTTP. MAGIC trước đây chạy với timeout 60 giây; QSAR trước đây đã có 180 giây nên lần chạy mới của QSAR là kiểm tra lại lỗi gián đoạn, không khẳng định đã tìm được hoặc sửa nguyên nhân gốc.

Giới hạn thu thập bổ sung là 0,60 USD cho hai phiên, tối đa 0,30 USD mỗi phiên. Đây là **hạn mức vận hành đợt khôi phục**, không phải trần nhóm được suy ra từ số liệu. Tổng đợt nghiên cứu trước lần này là 3,59981980/5 USD tính vào ngân sách. Các khoản chưa có usage ở phiên cũ vẫn giữ reservation; không coi là miễn phí.

## Đầu ra và kiểm tra

- [Runner khôi phục](../scripts/recover_budget_v2.py), [phân tích kết quả](../scripts/analyze_budget_recovery_v2.py).
- [Contract trước khi chạy](../artifacts/week7/budget_recovery_v2/contract.json): hash mã nguồn, profile, ledger cũ; khóa độc quyền ledger khi thực thi.
- [Mã transport](../scripts/budget_v2/client.py) dùng request-specific reservation; có STOP trước call, lưu toàn bộ usage kể cả khi vượt ước lượng rồi chặn gọi tiếp.
- 15 test guard và runtime v4 đạt. Tập kiểm thử bao gồm timeout không tự gọi lại, không gửi request khi thiếu ngân sách hoặc có STOP, hạch toán usage và kiểm tra quyết định trước thực thi.

## Cách xử lý kết quả không cải thiện

Giữ nguyên phiên hoàn tất mà best vẫn là LR. Ghi “không quan sát thấy cải thiện trong phiên”; không gọi là lỗi hạ tầng, không chạy lại để ép có gain. Khi gain bằng 0, chỉ số giữ 95% phần cải thiện không giúp đánh giá tối ưu, nên báo riêng thay vì biến thành một thất bại hoặc một cải thiện thành công. Điều này cũng không chứng minh LR là tối ưu toàn cục trên dataset.

## Kết quả thực tế

| Case | Kết quả ML | Best CV macro-F1 | Xử lý |
| --- | ---: | ---: | --- |
| MAGIC seed 42 | 24/24 thành công | 0,8639253 | Chạy lại hoàn chỉnh; 0,09670150 USD theo usage |
| QSAR seed 42 | 24/24 thành công | 0,8630320 | Chạy mới đến lượt 14, tiếp tục đến 15, rồi hoàn tất 9 lượt còn lại; không train lại prefix |

QSAR gặp một `APIConnectionError` ở lượt đề xuất sau kết quả 14 và một `APITimeoutError` sau kết quả 15. Thay vì lặp lại toàn phiên, tạo các nhánh continuation, lưu hash parent, giữ toàn bộ kết quả đã commit, đóng request lỗi với usage chưa biết và ghi tiền giữ lại trong ledger trước đó. Các request tiếp theo là lần gọi mới, không giả định request cũ chưa bị tính phí.

Nhánh cuối tắt HTTP keep-alive (không tái sử dụng kết nối), vẫn timeout 180 giây và không retry tự động. Kiểm tra không sinh completion bằng endpoint models thành công; sau đó **9 call tiếp theo và 9 experiment hoàn tất**. Chưa đủ bằng chứng kết luận lỗi gốc do keep-alive; đây là biện pháp giảm rủi ro đã thử thành công trong nhánh này.

Kiểm tra byte xác nhận prefix kết quả được giữ nguyên ở cả hai continuation; mỗi quỹ đạo cuối có 24 ID experiment duy nhất, 24 kết quả thành công. Đối chiếu toàn bộ quyết định với cấu hình thực thi đạt. [Verification](../artifacts/week7/budget_recovery_v2/verification.json), [kết quả và ledger tổng hợp](../artifacts/week7/budget_recovery_v2/results.json).

**Chi phí mới:** 0,19038990 USD theo usage; **0,21202950 USD tính vào ngân sách**, gồm **0,019998 USD** giữ cho hai call chưa rõ usage và phần không giảm giá cache. Tổng đợt nghiên cứu **3,81184930/5 USD**, còn **1,18815070 USD**. Các khoản lỗi từ những đợt cũ vẫn nằm trong tổng trước đợt khôi phục, không xóa hay cộng trùng.

## Sáu trần tính lại và quyết định

Giữ công thức v2 theo từng request của báo cáo 034, không cộng cố định 0,022548 USD. Chỉ dùng tập hiệu chỉnh để tính ứng viên. Không chọn quỹ đạo nào điểm cao hơn giữa cũ và mới: hai case bị gián đoạn đã được định danh trước khi khôi phục. Bảng dưới là đánh giá hồi cứu, không phải một benchmark mới chạy live dưới sáu trần.

| Nhóm | Trần ứng viên USD | Kết quả tập xác nhận | Quyết định |
| --- | ---: | --- | --- |
| Target thấp hơn — A | 0,021 | Giữ 2/2 target | Giữ làm ứng viên |
| Target cao hơn — A | 0,071 | Giữ 2/2 target | Giữ làm ứng viên |
| Target thấp hơn — B | 0,041 | Giữ 1/1 target | Giữ làm ứng viên |
| Target cao hơn — B | 0,022 | Giữ 1/2 target; case còn lại vốn chưa đạt ở phiên cũ | Giữ làm ứng viên, nêu đúng giới hạn |
| Maximize — A | 0,041 | Chỉ 1/4 giữ ≥95% phần cải thiện của phiên đầy đủ | **Không kích hoạt mức này** |
| Maximize — B | 0,080 | QSAR không giữ được mốc 95%; APS thiếu quỹ đạo đủ 24 vì dừng ngân sách | **Chưa đạt điều kiện kích hoạt** |

MAGIC đầy đủ: baseline 0,75644835 → best 0,86392528; mốc 95% là 0,85855143. Call thứ hai đã đạt 0,85930000 với chi phí 0,00681375 USD. Vì vậy sau sửa, căn cứ lớn nhất của Maximize A chuyển sang một case hiệu chỉnh khác; ứng viên 0,041 USD đủ cho ba case hiệu chỉnh nhưng không chuyển tốt sang các dataset xác nhận.

Cụ thể, dưới 0,041 USD, KC2 chỉ giữ khoảng 16,7% phần cải thiện của phiên đầy đủ, Blood Transfusion khoảng 74,7%, Banknote khoảng 74,9%. Không thể gọi đây là trần tốt chỉ vì tiết kiệm hơn. Với QSAR, mức 0,080 giữ best 0,860655 so với 0,863032 cuối phiên; chênh tuyệt đối khoảng 0,00238 nhưng chỉ giữ khoảng 38,0% phần cải thiện vì baseline đã khá cao. Đây cũng là giới hạn cần cân nhắc của tiêu chí 95% gain, không phải lỗi chương trình.

**Không tăng trần từ các số cần thiết trên tập xác nhận để rồi tuyên bố đã xác nhận độc lập.** Kết luận cụ thể: đã sửa và chạy được phần kỹ thuật; bốn ứng viên Target giữ cả sáu thành công cũ; quy tắc lấy mức đủ cho ba case hiệu chỉnh **chưa đủ tin cậy cho hai nhóm Maximize**.

### Đính chính APS

Báo cáo 034 ban đầu suy diễn sai “không có threshold” thành “không cải thiện LR”. Log thực tế của APS là `budget_exhausted`, 19/24 kết quả, best tăng từ **0,8568368 lên 0,9067834**. Đã sửa báo cáo 034. Không chạy lại APS để ép thêm cải thiện; việc dừng theo cap là kết quả của policy cũ, không phải timeout cần khôi phục.

## Hạn chế và bước tiếp theo

- Không thay bảng kết quả benchmark v1 bằng kết quả khôi phục hoặc gắn nhãn đã benchmark dưới trần mới.
- Giữ nguyên sáu nhóm. Trước khi kích hoạt v2, cần mở rộng case hiệu chỉnh Maximize và khóa trước quy tắc chọn trần/tiêu chí giữ chất lượng, rồi dùng tập xác nhận mới. Các kết quả xác nhận vừa dùng để phát hiện thiếu sót không còn là kiểm chứng độc lập cho lần chỉnh tiếp theo.
- Không chạy lại phiên hoàn tất chỉ vì best vẫn là LR. Chỉ phân biệt rõ: không cải thiện, hết ngân sách, và lỗi hạ tầng.

