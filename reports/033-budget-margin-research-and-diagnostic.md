# 033 — Rà lại trần chi phí: bỏ căn cứ cộng cố định một request

**Ngày:** 15/11/2026  
**Liên quan roadmap:** hiệu chỉnh lại ngân sách trước lựa chọn model  
**Trạng thái:** hoàn tất khảo sát nguồn và phân tích offline 18 case hiệu chỉnh; chưa áp dụng policy mới hoặc xác nhận trần mới bằng API.

## Kết quả chính

Khoản cộng cố định 0,022548 USD không có căn cứ chất lượng–chi phí đủ mạnh. Hơn nữa guard trước call dùng chính con số này, nên chỉ xóa khoản cộng ở bảng trần mà không sửa guard sẽ khiến phiên bị chặn sớm. Cần sửa cả cách chọn trần và cách kiểm tra tiền trước call; không giảm số trên tài liệu rồi tuyên bố hệ thống đã hoạt động dưới trần mới.

Đã xuất [bảng 18 case và tác động guard](../artifacts/week7/budget_revision_v2/RESULTS.md), [đường cong độ phủ theo ngân sách](../artifacts/week7/budget_revision_v2/analysis.json), [mã phân tích offline](../scripts/analyze_budget_revision.py). Không gọi API, không thay dữ liệu hoặc model đã chạy.

## Nghiên cứu bên ngoài hỗ trợ điều gì?

| Nguồn gốc | Nội dung liên quan | Cách áp dụng / giới hạn |
| --- | --- | --- |
| [FrugalGPT, Chen, Zaharia, Zou; TMLR 2024](https://lchen001.github.io/papers/2024_FrugalGPT_TMLR.pdf) | Nghiên cứu đánh đổi chất lượng–chi phí và chọn chuỗi LLM theo ngân sách | Tham khảo việc đo chất lượng tại nhiều mức tiền. Bài toán cascade trả lời truy vấn khác phiên Agent tối ưu ML; không lấy định mức USD hoặc coi ràng buộc chi phí trung bình là bảo đảm trần từng phiên |
| [COCO — Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/) | Đo chi phí tới target, chất lượng theo budget và phân phối thực nghiệm; giữ các trường hợp chưa đạt | Dùng đường cong tỷ lệ đạt theo chi phí, không biến phiên chưa đạt/gián đoạn thành mức đủ tiền. COCO đo số lần đánh giá hàm, ta theo dõi USD API |
| [Hyperband, Li và cộng sự; JMLR 2018](https://jmlr.org/papers/v18/16-558.html) | Phân bổ tài nguyên thích nghi và dừng sớm trong tối ưu hyperparameter | Củng cố hướng phân bổ theo kết quả quan sát; không cung cấp công thức cộng dự phòng API. Không áp successive halving ở đây vì sẽ thay protocol ML |

Không nguồn nào ở trên quy định cộng một request tối đa, cộng 10% hay dùng percentile 95 cho dự án này. Chọn mức bao phủ/chất lượng vẫn phải được công khai là tiêu chí dự án, rồi kiểm tra ngoài mẫu. Không tìm nguồn chỉ để hợp thức hóa 0,022548 USD.

## Bằng chứng cho thấy cần sửa guard

| Case hiệu chỉnh | Chi phí tới mốc chất lượng | Trần ít nhất để guard cũ cho phép tiền tố đó |
| --- | ---: | ---: |
| MAGIC seed 42 target 2 | 0,004036 USD | 0,022548 USD |
| Breast-w seed 137 target 1 | 0,003123 USD | 0,022548 USD |
| MAGIC seed 137 target 2 | 0,01383725 USD | 0,032783 USD |
| Phoneme seed 137 target 2 | 0,06424625 USD | 0,08249925 USD |

Các số là tiền quy đổi không giảm giá cache. Cột guard được tính từ max(chi phí tích lũy trước call + reservation cũ), không phải thực nghiệm mới. Ví dụ case đầu chỉ tiêu 0,004036 USD để đạt, nhưng guard yêu cầu có ít nhất 0,022548 USD ngay trước call đầu tiên. Lý do tăng trần đang bị ảnh hưởng bởi cách lập guard, không chỉ do nhiệm vụ cần nhiều tiền.

MAGIC maximize gián đoạn chưa quan sát đủ quỹ đạo 24 kết quả: bản phân tích mới ghi mốc 95% gain hoàn chỉnh là **chưa xác định**, không lấy phí timeout làm bằng chứng cho một trần đủ chất lượng. Case vẫn ở mẫu số, không bỏ để tăng tỷ lệ.

## Phương pháp sửa được đề xuất

1. **Chọn trần theo đường cong chất lượng–chi phí, không cộng khoản request cố định.** Với mỗi ngân sách B, báo tỷ lệ target đạt, gain maximize giữ được, tỷ lệ gián đoạn và tiền thực tiêu. Không gọi điểm cuối quan sát được là tối ưu toàn cục.
2. **Giữ riêng guard từng request.** Tính từ request cụ thể và giới hạn output thực sự gửi, thay vì mặc định payload tối đa cho mọi request. Cách đếm input phải đối chiếu usage và tài liệu endpoint; nếu chỉ là ước lượng thì ghi đúng giới hạn, không gọi là bảo đảm hóa đơn. Không lấy percentile chi phí call làm mức tối đa bảo đảm không vượt tiền.
3. **Không tự giảm output token để vừa tiền rồi replay câu trả lời cũ như còn nguyên.** Thay giới hạn output có thể cắt reasoning/JSON, cần đánh giá lại chất lượng và lỗi. Nếu không đủ tiền cho request hợp lệ thì dừng, không nới trần ngầm.
4. **Đánh giá độ phủ theo dataset.** Ba case/nhóm chỉ cho tỷ lệ 0, 1/3, 2/3, 3/3. “Ít nhất 80%” hoặc “90%” đều yêu cầu 3/3; đổi sang percentile không tự giải quyết mẫu nhỏ. Cần trình bày đường cong và độ nhạy, chưa gán ý nghĩa “đủ cho hầu hết bài toán” từ ba case.
5. **Phiên bản mới, xác nhận mới.** Dùng hiệu chỉnh để phát triển; kết quả xác nhận cũ đã xem chỉ dùng phân tích hồi cứu. Muốn khẳng định xác nhận độc lập sau sửa cần bộ chưa dùng để điều chỉnh. Giữ nguyên kết quả chọn model/hệ thống cũ, không gán chúng cho trần mới.

## Kiểm tra và đầu ra

Script đọc đúng 18 case `calibration`, không đọc phần `validation` để chọn trần; xuất mọi điểm ngân sách thay vì tự chọn người thắng. Giữ checksum nguồn/policy. Kiểm tra guard theo tiền tố và mốc chất lượng, không gọi API. Bảng chưa phải policy triển khai, không có thay đổi ở cấu hình trần đã đóng băng.

## Hạn chế và bước tiếp theo

Đã xác định nguyên nhân khoản cộng lớn và có dữ liệu hồi cứu để sửa phương pháp; **chưa chốt sáu trần thay thế**. Bước kế tiếp là triển khai guard theo request có kiểm chứng token, đối chiếu input/output thực tế và replay dưới guard đó; sau đó chọn ứng viên trần bằng tiêu chí chất lượng minh bạch, khóa phiên bản và xác nhận trong ngân sách còn lại. Không coi trần thấp hơn từ cộng tiền hồi cứu là đã chạy thành công thực tế.
