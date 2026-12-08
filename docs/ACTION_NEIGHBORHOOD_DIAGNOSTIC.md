# Kiểm tra khả năng cải thiện bằng thay đổi cấu hình

## Mục tiêu

Kiểm tra tại sáu trạng thái của probe v8: trong một tập thay đổi hợp lệ được chốt trước, có cấu hình nào vượt incumbent theo cùng phép đo CV không? Kết quả giúp phân biệt việc chưa tìm được cải thiện với việc bộ kiểm tra chưa chứng minh có cải thiện khả thi.

Đây là **chẩn đoán bằng CPU**, không phải một phương pháp AutoML được đưa vào bảng so sánh công bằng. Nó thử nhiều cấu hình hơn một quyết định LLM, rồi nhìn kết quả để xác định khả năng cải thiện; không được dùng điểm tốt nhất này như điểm của Agent.

## Quy tắc chọn 134 hành động

Giữ Haberman, PC1, Climate seed 42, prefix 9 và 19. Dùng đúng lịch sử đã khóa ở probe v8; không thêm trạng thái sau khi xem kết quả mới.

1. Xác định incumbent từ các kết quả có trong prefix.
2. Giữ nguyên các thành phần còn lại và đổi **một trường**: mọi lựa chọn rời rạc khác trong registry; với tham số liên tục, thử một nửa và gấp đôi giá trị hiện tại, giới hạn trong miền cho phép; thử class weight và preprocessing còn lại.
3. Với các họ model khác được phép ở lượt đó, lấy cấu hình mặc định của registry cùng từng lựa chọn class weight, median imputation và standard scaling. Đổi họ model là một thay đổi pipeline, không mô tả là phép so sánh một siêu tham số.
4. Giữ quy tắc khám phá/đổi họ của v7; loại cấu hình không hợp lệ, đã thử hoặc tương đương theo cùng hàm chuẩn hóa đang dùng.
5. Lưu `reference_id`, cấu hình đầy đủ và `changes` gồm trường, giá trị trước/sau. Với hành động `single_setting`, kiểm tra đúng một trường thay đổi.

| Trạng thái | Đổi một trường | Đổi họ theo template | Tổng |
|---|---:|---:|---:|
| Haberman prefix 9 | 14 | 10 | 24 |
| Haberman prefix 19 | 11 | 10 | 21 |
| PC1 prefix 9 | 14 | 10 | 24 |
| PC1 prefix 19 | 13 | 10 | 23 |
| Climate prefix 9 | 10 | 11 | 21 |
| Climate prefix 19 | 10 | 11 | 21 |
| **Tổng** | **72** | **62** | **134** |

Đây là tập hữu hạn do dự án thiết kế để chẩn đoán. Hệ số một nửa/gấp đôi là bước dò cục bộ, không có bảo đảm tối ưu và không bao phủ mọi giá trị liên tục. Không tự động sửa registry hay thay chính sách của Agent.

## Đo và diễn giải

- Mỗi cấu hình dùng cùng ba lần CV ba fold như lịch sử nguồn. Tái sử dụng cache chỉ khi cấu hình hiệu dụng, dataset/seed và folds khớp; kiểm tra nguồn và checksum.
- Các action ở hai prefix có thể trùng cấu hình mới; dùng chung phép đo, nhưng vẫn báo cả hai so sánh vì incumbent khác nhau. Không coi 134 action là 134 mẫu độc lập.
- Báo số hành động chạy thành công, số vượt incumbent và mức tăng; giữ cả lỗi và kết quả kém. “Vượt” ở đây là chênh số học trên CV, không phải ý nghĩa thống kê hoặc cải thiện test độc lập.
- Nếu có phương án tốt hơn: đã có bằng chứng khả thi trong tập thử; chưa chứng minh LLM biết chọn nó.
- Nếu không tìm thấy: chỉ kết luận không tìm thấy trong tập hữu hạn này, không kết luận incumbent tối ưu toàn cục.
- Pool được xây quanh incumbent, tức có dùng kết quả trước đó. Không được đưa pool này cho một nhánh “không feedback” rồi nói nhánh đó hoàn toàn không nhận thông tin kết quả. Một ablation sau này phải thiết kế pool độc lập với metric hoặc công bố rõ lượng feedback dùng chung.

## Truy vết

- [Contract khóa trước khi đo](../artifacts/action_neighborhood_v1/contract.json).
- [Tạo và mô tả thay đổi](../scripts/action_changes_v1.py), [bộ chạy CPU](../scripts/run_action_neighborhood_probe.py), [bộ kiểm chứng](../scripts/verify_action_neighborhood_probe.py).
- [Probe v8 trước đó](FEEDBACK_V8_DIAGNOSTIC.md), [báo cáo 050](../reports/050-feedback-facts-repair-and-controlled-probe.md).

Không gọi API LLM ở bước này.

## Kết quả và đính chính sau kiểm chứng

Đã đo đủ 134 action ban đầu. Phát hiện cách tạo chữ ký cũ phân biệt `C=10` và `C=10.0` dù đây là cùng giá trị tham số liên tục; một action Climate prefix 19 thực chất trùng lượt 9. Bản nhận diện v2 chỉ chuẩn hóa miền liên tục, giữ nguyên kiểu của các lựa chọn rời rạc có ý nghĩa thực thi khác nhau.

[Kết quả đã lọc](../artifacts/action_neighborhood_v2/results.json) còn **133 action**, tìm được cải thiện số học trên CV tại **4/6 trạng thái**. Giữ nguyên contract, số đo và [kết quả gốc](../artifacts/action_neighborhood_v1/results.json); việc lọc không cần train lại. Đây là đính chính tính hợp lệ, không phải loại một kết quả xấu để đổi kết luận. Kết luận 4/6 không đổi.

Chi tiết và bằng chứng cấu hình cụ thể trong [báo cáo 051](../reports/051-attainable-action-neighborhood-results.md).
