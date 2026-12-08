# 028 — Chốt trần ngân sách cho bộ case có witness

**Cách đọc chi phí:** “Chi phí theo usage” là tiền quy đổi từ token API báo về, có áp giá cache khi có. “Chi phí tính vào ngân sách” dùng giá không giảm do cache và cộng khoản giữ lại cho request chưa rõ usage, nếu có. Khoản này không đồng nghĩa tiền đã thanh toán, và khác khoản cộng thêm một request khi tính trần nhóm.

**Ngày:** 2026-11-13  
**Liên quan roadmap:** tuần 7 — ngân sách trước benchmark  
**Trạng thái:** hoàn thành policy vận hành sáu nhóm và phép kiểm tra held-out của pilot; chưa benchmark chính

## Kết quả chính

| Nhóm yêu cầu | Trần API/phiên | Căn cứ chi phí tính vào ngân sách | Xác nhận trên dataset riêng |
| --- | ---: | ---: | --- |
| Đạt ngưỡng, khoảng cải thiện thấp hơn — A | **0.04 USD** | 0.01383725 USD | 2/2 đạt ngưỡng |
| Đạt ngưỡng, khoảng cải thiện cao hơn — A | **0.09 USD** | 0.06424625 USD | 2/2 đạt ngưỡng |
| Đạt ngưỡng, khoảng cải thiện thấp hơn — B | **0.06 USD** | 0.03465650 USD | 1/1 đạt ngưỡng |
| Đạt ngưỡng, khoảng cải thiện cao hơn — B | **0.04 USD** | 0.01514625 USD | 1/2 đạt ngưỡng |
| Maximize — A | **0.14 USD** | 0.10905275 USD | 4/4 tăng điểm so với LR |
| Maximize — B | **0.10 USD** | 0.07347925 USD | 2/2 tăng điểm so với LR |

Xác nhận: **6/7 target đạt**, **6/6 maximize cải thiện LR**; **13/13 trường hợp nằm trong trần** (QSAR bị API timeout sau 18 kết quả, giữ trong mẫu; không đủ dự phòng để gọi tiếp). Có **147/151 lượt train mới thành công**. Trần vận hành đã chốt; các tỷ lệ này mô tả chất lượng quan sát, không bảo đảm thành công cho mọi yêu cầu mới.

Tổng đợt mới: **1.89725835 USD theo usage đã biết / 1.99105275 USD tính vào ngân sách**, còn **3.00894725 USD** trong hạn mức 5 USD. Có **3 request lỗi kết nối/timeout chưa rõ usage**, đã giữ toàn bộ reservation, không tính như miễn phí. Đây là quy đổi theo bảng giá khóa, không phải đối soát hóa đơn nhà cung cấp.

A: dữ liệu numeric không thiếu, tối đa 30 feature, lớp thiểu số ít nhất 20%. B: vẫn numeric nhưng có thiếu, nhiều hơn 30 feature hoặc lớp thiểu số dưới 20%. Khoảng cải thiện thấp/cao phân theo `(target − LR)/(1 − LR)`, với điểm chia đã khóa riêng từng profile. Không dùng nhãn nhóm để mặc định nhóm nào đắt hơn.

## Công việc và quyết định

- Giữ Agent v4, GPT-5 mini snapshot, reasoning low, tám model ML và target có cấu hình chứng minh trên cùng dữ liệu/fold/metric. Không gửi witness cho Agent.
- Có **18 case hiệu chỉnh trên năm dataset**, ba case mỗi nhóm; **13 case xác nhận trên sáu dataset khác**. Một phiên hiệu chỉnh bị gián đoạn, được giữ trong mẫu và chi phí. Không gọi 31 case này là toàn bộ bộ 64 yêu cầu.
- Khóa policy trước mọi lần gọi Agent phía xác nhận; không sửa prompt/model/trần từ kết quả xác nhận. Ba nhóm target hiệu chỉnh chỉ có một dataset; seed và target khác nhau không biến thành dataset độc lập.
- Ngày 05/11, đợt bổ sung có tám target đạt và MAGIC maximize bị API timeout. Ngày 08/11 tiếp tục ba maximize còn lại trong ledger mới, không chạy lại các phiên cũ; tăng thời gian chờ API lên 180 giây, vẫn tắt retry HTTP tự động của SDK (retry đề xuất bị validator từ chối vẫn theo giới hạn đã khóa). Sau lỗi kết nối ở request đầu Breast-w, kiểm tra kết nối không sinh completion thành công rồi mở phiên Breast-w mới từ baseline; chưa có train mới ở phiên bị lỗi, chi phí không rõ vẫn giữ đủ reservation. Chi phí lỗi validator ở các giai đoạn trước cũng giữ nguyên trong tổng.

Trần = làm tròn lên cent của **chi phí căn cứ lớn nhất trong nhóm + 0,022548 USD dự phòng một request**. Với target, căn cứ là phí tới lần đầu đạt. Với maximize hoàn tất, căn cứ là phí lần đầu giữ 95% phần cải thiện của cả quỹ đạo. Riêng MAGIC maximize gián đoạn sau 21 kết quả: dùng toàn bộ chi phí tính vào ngân sách của phiên, gồm reservation timeout, không coi đó là quỹ đạo 24 kết quả hoàn chỉnh. Vì vậy trần maximize A bị ảnh hưởng bởi chi phí dự phòng hạ tầng; không kết luận A khó hơn B từ mức tiền này.

Đây là quy tắc vận hành có số đo làm căn cứ, không phải ước lượng đảm bảo một xác suất thành công thống kê. Tiêu chí 95%, giới hạn request và làm tròn là lựa chọn kỹ thuật được ghi rõ; không gán cho bài báo bên ngoài.

## Kiểm tra và bằng chứng

- **57 test liên quan đã chạy lại và đạt**; [log kiểm tra](../artifacts/week7/grounded_budget_final_tail/tests_final.log). Sửa test fixture để không tranh khóa ledger thật với phiên đang chạy; không thay runner/Agent đã khóa. Kiểm tra chặn trước transport, nguồn cũ bất biến, tiền dự phòng không bị bỏ, phân vai trò và định tuyến các case.
- [Đối soát cuối](../artifacts/week7/grounded_budget_final_v3/verification.json) kiểm tra source archive, hash policy, ledger và liên kết. Audit tái dựng **361 bản ghi đề xuất** (gồm hai lần bị chặn trước transport), kiểm tra **1.304 claim số liệu** và đối chiếu cấu hình với phản hồi thực tế. Chi tiết số quyết định/claim, lỗi ML và từng phiên ở [kết quả thực nghiệm](../artifacts/week7/grounded_budget_final_v3/RESULTS.md) và [kết luận JSON](../artifacts/week7/grounded_budget_final_v3/conclusions.json).
- Không có call tiếp sau khi đạt target; cost mỗi phiên xác nhận không vượt policy. Kiểm tra numeric/ID/schema không chứng minh toàn bộ văn bản reasoning đúng.
- Ba request không có usage (MAGIC, Breast-w và QSAR) giữ tổng reservation 0,067644 USD; không tự suy luận đã trả 0 USD, không lặp lại cùng request để làm đẹp kết quả. Dùng [quy tắc phương pháp](../docs/GROUNDED_CAP_METHOD.md) để phân biệt số đo, lựa chọn thiết kế và phần chưa quan sát.

## Phiên target chưa đạt trong trần

- `case_41138_42_target_1`: best 0.880085, target 0.891890; chi phí tính vào ngân sách 0.02063750 USD / trần 0.04 USD. Còn 0.01936250 USD, không đủ reservation 0,022548 USD cho call kế tiếp. 3/5 lượt train mới thành công. Không kết luận target bất khả thi hoặc tăng tiền chắc chắn giải quyết được.

## Căn cứ nghiên cứu

[COCO](https://numbbo.github.io/coco-doc/perf-assessment/) phân biệt chi phí tới target với chất lượng dưới ngân sách, có cách trình bày các phiên chưa đạt. [Auto-sklearn 2.0](https://jmlr.org/papers/v23/21-0992.html) nghiên cứu cách lựa chọn/vận hành AutoML và phân bổ tài nguyên. Đây là căn cứ phương pháp, **không nguồn nào công bố đúng sáu nhóm hoặc mức USD của project**. Phép chia cụ thể và cách fit hai điểm chia nằm trong [phân nhóm](../docs/GROUNDED_CASE_GROUPS.md).

## Đầu ra

- [Policy hiện hành](../configs/grounded_cost_policy_v1.json), [bảng trần ngắn](../docs/BUDGET_POLICY.md), [kế hoạch và ID case](../configs/grounded_budget_completion_v3.json).
- [Runner có chặn trần](../scripts/finalize_grounded_budget_v3.py), [định tuyến yêu cầu](../scripts/resolve_grounded_budget.py), [tổng hợp kết quả](../scripts/report_grounded_caps_v3.py).
- [Ledger hiệu chỉnh tiếp nối](../artifacts/week7/grounded_budget_final_v3/calibration/ledger.jsonl), [ledger xác nhận](../artifacts/week7/grounded_budget_final_v3/validation/ledger.jsonl), source archive/live contract tương ứng.
- `configs/grounded_partition_v1.json` là snapshot phân nhóm cũ, giữ nguyên các trường cap `null` để bảo toàn hash. Trần hiện hành nằm ở policy riêng, không đọc cap từ snapshot này.

## Hạn chế và việc chưa làm

- Mẫu nhỏ, chọn theo độ phủ và dữ liệu có reference thực thi được, không đại diện ngẫu nhiên cho mọi bài toán. Policy chỉ áp dụng phạm vi numeric binary classification, phiên bản Agent/model/registry/giá đã khóa.
- Phần maximize xác nhận đo gain trong trần; chưa chạy đối chứng dài hơn trên cùng phiên để xác nhận giữ 95% lợi ích ngoài mẫu. Không khẳng định tối ưu toàn cục hoặc kết quả test giữ riêng.
- API cap được client thực thi; Agent vẫn nhận tối đa 24 kết quả trong context, chưa có chiến lược reasoning mới theo USD. Chi phí CPU/baseline/witness không gộp thành phí API của yêu cầu mới.
- Phiên target không đạt được giữ nguyên trong tỷ lệ. Kết quả đó không chứng minh target bất khả thi; có witness, nhưng Agent có thể không tìm thấy trong giới hạn.

QSAR xác nhận bị API timeout sau 18 kết quả. Tổng chi phí tính vào ngân sách 0,09571550 USD / trần 0,10 USD; còn 0,00428450 USD, không đủ reservation 0,022548 USD để gọi thêm. Giữ trạng thái gián đoạn và phí chưa rõ, không chạy lại hoặc tăng trần. Phiên APS maximize cuối chạy riêng trong [ledger tiếp nối](../artifacts/week7/grounded_budget_final_tail/validation/ledger.jsonl).

## Bước tiếp theo

Dùng sáu trần đã khóa để thiết kế benchmark lựa chọn LLM/phương pháp. So sánh chất lượng đạt mục tiêu, reasoning, lỗi và chi phí thực; nếu đổi Agent/model/prompt thì ghi phiên bản mới, không tuyên bố chất lượng của model mới đã được policy hiện tại xác nhận. Không tự mở benchmark trong đầu việc này.
