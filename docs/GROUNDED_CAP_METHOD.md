# Cách chốt trần của bộ case có cấu hình chứng minh

Phép hiệu chỉnh này kết thúc bằng một bảng sáu trần USD vận hành, sau đó kiểm tra trên các dataset riêng. Trần giới hạn khoản chi của phiên tối ưu; không hứa rằng mọi target đều đạt hoặc maximize tìm được tối ưu toàn cục.

## Thiết kế khóa trước các phiên bổ sung

- Giữ GPT-5 mini snapshot, reasoning low, Agent v4, registry tám model, dữ liệu/fold/metric và target có witness. Không sửa prompt theo kết quả xác nhận.
- Dùng 18 phiên hiệu chỉnh (MAGIC maximize có 21 kết quả rồi timeout API, được giữ là quỹ đạo bị giới hạn): tái sử dụng sáu phiên v4 đã chạy và bổ sung 12 phiên, ba phiên mỗi nhóm, trên tổng cộng năm dataset. Seed/target khác nhau trên cùng dataset không được đếm như dataset độc lập.
- Khóa policy sau hiệu chỉnh, trước khi chạy 13 phiên xác nhận thuộc sáu dataset khác. Phía xác nhận có bảy target và sáu maximize; một nhóm chỉ có một target khả dụng. Không tăng trần sau khi nhìn thấy kết quả xác nhận.
- Bộ đầy đủ có 64 yêu cầu; 31 phiên được chọn ở đây là pilot ngân sách, không tuyên bố đã chạy đủ 64. ID được khóa trong [kế hoạch](../configs/grounded_budget_completion_v3.json).

## Cách biến số đo thành trần

1. **Đạt ngưỡng:** lấy chi phí tích lũy tới lần đầu đạt target. Phiên chưa đạt giữ nguyên chi phí cả quỹ đạo và ghi là quan sát bị giới hạn; không bỏ khỏi mẫu hoặc coi số đó là đủ để đạt.
2. **Maximize:** từ quỹ đạo hoàn tất 24 kết quả, lấy lần đầu giữ được ít nhất 95% phần cải thiện so với LR của cả phiên. 95% là tiêu chí chấp nhận do project chọn trước các phiên mới, không phải kết quả nghiên cứu bên ngoài. Nếu không cải thiện, không suy ra cần thêm tiền sẽ cải thiện.
Riêng MAGIC maximize bị gián đoạn: dùng toàn bộ phí bảo thủ của phiên, gồm 0,022548 USD dự phòng request chưa rõ usage; không dùng 95% của quỹ đạo thiếu như thể đó là đầy đủ. Quy tắc xử lý gián đoạn được ghi ngày 08/11 trước mọi phiên Agent xác nhận. Không gửi lại request timeout hoặc bỏ phí của nó.

3. Lấy **giá trị lớn nhất trong ba phiên của nhóm**, cộng dự phòng một request tối đa được phép gửi, rồi làm tròn lên cent. Không ép nhóm “khoảng cải thiện cao” phải có trần lớn hơn nhóm khác nếu dữ liệu không cho thấy vậy.
4. Chạy phía xác nhận dưới trần đã khóa. Báo riêng target đạt/chưa đạt, điểm/gain maximize, lỗi ML, lỗi đề xuất và chi phí. Không dùng kết quả xác nhận để đổi trần trong cùng phiên bản.

Chi phí chọn trần dùng giá không cache để không phụ thuộc vào may mắn cache. Số thực trả ước tính theo usage có cache được báo riêng. Các số này chỉ gồm API lập kế hoạch, chưa quy thành tiền thời gian train CPU; baseline và witness được tái sử dụng và không tính thành API mới.

## Chặn tiền trước khi gọi API

Payload JSON gồm messages và schema sau factorization tối đa 50.000 byte UTF-8; cộng allowance 8.192 token cho serialization/overhead. Output tối đa 4.000 token. Với bảng giá đã khóa, reservation là:

`58.192 × 0,25 / 1.000.000 + 4.000 × 2 / 1.000.000 = 0,022548 USD`.

Giá trị `model.context=58192` trong cấu hình đợt này là **giới hạn đầu vào nội bộ để tính reservation**, không phải tuyên bố về context window tối đa của GPT-5 mini.

Đây là **dự phòng kỹ thuật bảo thủ**, không phải chi phí thực của một quyết định hoặc trần nhóm tự đặt. Token usage thực luôn được đối chiếu với envelope; thiếu usage, sai snapshot hoặc vượt envelope sẽ dừng và giữ reservation. Đây không phải cam kết hóa đơn của nhà cung cấp. Dự phòng đầu vào dựa trên byte và allowance, không phải API đếm token có bảo đảm chính thức.

Trước mỗi call phải còn đủ reservation trong cả trần phiên, trần giai đoạn và tổng 5 USD đã duyệt. Vì vậy một phiên có thể dừng khi còn tiền nhưng không đủ dự phòng cho call tiếp theo. Khi target đạt thì dừng ngay. Retry, đề xuất bị từ chối và lỗi vẫn được tính tiền. Agent giữ context tối đa 24 kết quả như lúc hiệu chỉnh; trần USD được lớp client thực thi, chưa phải một Agent đã được huấn luyện hoặc bổ sung chiến lược lập kế hoạch theo từng đồng USD.

## Căn cứ bên ngoài và phần tự thiết kế

[COCO — Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/) phân biệt fixed-target (chi phí tới ngưỡng) với fixed-budget (chất lượng trong ngân sách), đồng thời lưu ý trường hợp không đạt target trong thời gian quan sát. Project mượn cách đo này, không lấy USD từ COCO.

[Auto-sklearn 2.0](https://jmlr.org/papers/v23/21-0992.html) nghiên cứu lựa chọn cách vận hành AutoML và phân bổ tài nguyên qua meta-learning/bandit. Đây là căn cứ cho hướng chính sách thích ứng; không phải nguồn công bố sáu nhóm hoặc các mức tiền của project.

Sáu nhóm là thiết kế của project, dùng loại mục tiêu và metadata biết trước tối ưu. Hai điểm chia khoảng cải thiện được fit từ các target khả thi của phía hiệu chỉnh; chi tiết phép tính ở [phân nhóm](GROUNDED_CASE_GROUPS.md). Không có nguồn nào công bố đúng sáu nhóm, mốc 95%, allowance token hay số USD của project. Các lựa chọn thiết kế được tách rõ khỏi số đo thực.

## Giới hạn cần nói với giảng viên

- Policy chỉ được hiệu chỉnh cho Agent/model/prompt/registry và bảng giá đã khóa; đổi model cần đo lại. Không lấy chi phí GPT-5 mini làm bằng chứng rằng model khác có cùng xác suất đạt target.
- Ba phiên/nhóm là mẫu pilot nhỏ, một số nhóm chỉ một dataset hiệu chỉnh. Không gán khoảng tin cậy tổng quát từ các seed phụ thuộc.
- Trên xác nhận maximize, chỉ đo chất lượng dưới trần. Chưa có đối chứng chạy dài hơn trên chính các phiên đó để chứng minh giữ 95% lợi ích ngoài mẫu.
- CV cố định phục vụ tối ưu; không dùng test giữ riêng trong Agent. Đạt target với chênh lệch nhỏ không chứng minh ý nghĩa thống kê hoặc tổng quát hóa.

Ngày 08/11, thêm một lỗi kết nối trước response đầu tiên của Breast-w. Giữ riêng phiên không có lượt ML mới và dự phòng 0,022548 USD; kiểm tra kết nối rồi mở phiên mới từ baseline, không sửa ledger lỗi. Hai request chưa rõ usage luôn được cộng đủ dự phòng vào tổng đợt.
