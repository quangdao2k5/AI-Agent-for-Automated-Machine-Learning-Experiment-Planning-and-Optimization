# Hiệu chỉnh trần theo loại yêu cầu — giao thức v1

**03/11/2026: giao thức bên dưới là lịch sử.** Target sinh bằng `baseline + p × (1 − baseline)` chưa chứng minh khả thi; không dùng tiếp để đánh giá khả năng đạt mục tiêu. Giao thức mới yêu cầu nguồn công khai và cấu hình thực chạy cùng fold/metric trước khi khóa target, theo [ATTAINABLE_TARGETS.md](ATTAINABLE_TARGETS.md). Các cap cũ đang tạm ngừng áp dụng cho yêu cầu mới; chưa có hiệu chỉnh ngân sách cho bộ target mới.

Ngày 27/10/2026. Người dùng duyệt **5 USD cho đợt mới**, chạy từng giai đoạn. Trọng tâm: chất lượng trước, chi phí sau. Chưa có trần theo nhóm được nghiệm thu; bảng 4/10/20 lượt ở báo cáo 019 là lịch sử đo vận hành, không phải chính sách phân loại yêu cầu.

[Vì sao chia sáu nhóm, nguồn nghiên cứu và phần thiết kế riêng](REQUEST_GROUPING_RATIONALE.md).

## Phân nhóm trước khi tối ưu

Mọi nhóm đều chạy quy trình chung: khởi tạo → lập kế hoạch → thực thi → phản hồi → giữ kết quả tốt nhất. Nhóm được xác định bằng yêu cầu và metadata đầu vào, không dùng kết quả Agent để đổi nhóm.

- **Mục tiêu:** tìm tốt nhất có thể; đạt ngưỡng tương đối gần baseline; đạt ngưỡng xa baseline. Hai nhóm đạt ngưỡng dùng `pressure = (target − baseline)/(1 − baseline)`: ≤0,10 và (0,10; 0,40]. Baseline phải được cung cấp từ phép CV tương thích, không chạy một phiên Agent để quyết định trần. Các nhiệm vụ sinh trước dùng LR CV làm baseline này.
- **Đặc tính dữ liệu:** numeric thông thường; hoặc có biến phân loại/thiếu, hơn 30 feature, hay tỷ lệ lớp thiểu số dưới 20%. Đây là những tín hiệu nhìn được trước khi train Agent.
- Kết hợp thành **sáu nhóm**. Các ngưỡng 0,10/0,40/30/20% là giả thuyết thiết kế để kiểm chứng, không phải quy luật khoa học hoặc căn cứ tự gán tiền.
- Yêu cầu thiếu baseline cho mục tiêu định lượng, vượt miền pressure, metric khác hoặc ràng buộc chưa hỗ trợ bị báo ngoài phạm vi v1; không tự gán trần. Chưa có bằng chứng cho bài toán ngoài phạm vi dữ liệu đã thử.

[Hàm phân nhóm, replay và chọn trần](../scripts/request_policy_core.py), [cấu hình đóng băng](../configs/request_policy_study_v2.json).

## Bộ bài toán tự tạo và cách tách dữ liệu

Sáu họ dữ liệu: phân tách tương đối rõ, two moons phi tuyến, nhiễu nhãn, số/phân loại có thiếu, lệch lớp và 80 feature có nhiều feature nhiễu. Mỗi họ có ba yêu cầu: tìm best CV, đạt ngưỡng đóng 10% và 40% khoảng cách từ baseline tới 1. Mục tiêu được ghi trước khi chạy LLM; không tự gọi chúng là dễ/khó hoặc khả thi.

- Kiểm tra chất lượng model: ba ca riêng, seed 201, 8 lượt ML.
- Hiệu chỉnh: 6 họ × 3 mục tiêu × 2 seed (301, 302) = **36 phiên**, sáu bài toán/nhóm.
- Xác nhận: 6 họ × 3 mục tiêu × seed 901 = **18 phiên**, ba bài toán/nhóm. Khác seed và tham số sinh dữ liệu: 1.200 thay vì 1.000 dòng, thay mức nhiễu moons, tỷ lệ lệch lớp, missing và độ phân tách của các họ tương ứng.
- Mỗi dataset được chia riêng; chỉ 80% development dùng 3-fold CV. Không đánh giá phần 20% giữ lại, không dùng Adult/Credit Default/Spambase hay benchmark chính. Đây là kiểm tra chuyển sang bài toán tổng hợp mới, chưa chứng minh hiệu lực trên mọi dữ liệu thực tế.

Trước API, chạy bộ tham chiếu cố định: tám model mặc định cùng registry, preprocessing và folds. Dùng best CV của bộ này làm mốc chất lượng kiểm tra, **không phải tối ưu toàn cục**. Chỉ LR baseline được cấp cho Agent; kết quả tám model tham chiếu không nằm trong prompt. Baseline và tham chiếu được lưu riêng để kiểm toán.

## Chất lượng và lựa chọn model

Ứng viên đầu: `gpt-5-mini-2025-08-07`, reasoning effort low, output tối đa 4.000 token gồm reasoning. Low là cấu hình khởi đầu cần kiểm chứng, không được bảo vệ nếu chất lượng kém. Giá Standard xác minh 27/10: input 0,25, cached input 0,025, output 2 USD/triệu token. [Model](https://developers.openai.com/api/docs/models/gpt-5-mini), [giá OpenAI](https://developers.openai.com/api/docs/pricing).

Chặn trước chạy rộng nếu: một ca có <90% lượt ML thành công; tỷ lệ đề xuất không hợp lệ/trùng >25%; ít hơn 2/3 ca đạt trong 0,02 macro-F1 so với tham chiếu; hoặc ít hơn 2/3 ca tăng ít nhất 0,02 so với LR. Các ngưỡng là tiêu chí nghiệm thu kỹ thuật đặt trước, không phải số đo đã đạt.

Sau hiệu chỉnh, kiểm tra thêm: ít nhất 80% các yêu cầu tìm best ở trần cao nhất phải đạt trong 0,01 F1 của tham chiếu. Không qua thì dừng trước xác nhận trần. Nếu đổi model/prompt, tạo version mới và hiệu chỉnh lại; không gộp các model vào một bảng trần. Model thay thế có thể rẻ hoặc đắt hơn, dựa vào lỗi thực tế và khả năng đáp ứng, trong ngân sách được duyệt. Validator số liệu vẫn không thay thế chấm rubric định tính.

## Thử ngân sách và chọn trần

Lưới **ứng viên**: 0,12 / 0,16 / 0,24 USD/phiên. Đây chưa phải trần khuyến nghị. Mức 0,12 có mốc tham khảo nghiên cứu ở [lịch sử lựa chọn lưới](BUDGET_POLICY_20261027_HISTORY.md); 0,16/0,24 là các điểm khảo sát thiết kế, không phải số liệu từ paper. Lưới nằm trên reservation kỹ thuật 0,108 USD/call của client hiện hành, tạo khoảng chi sử dụng được từ 0,012 tới 0,132 USD. Số đo cũ nhân đơn giá mới chỉ dùng định hướng lưới; lượng token thực của model này phải đo lại. Không gọi phần reservation là mức tiền bài toán cần.

Giai đoạn hiệu chỉnh chạy mỗi yêu cầu một quỹ đạo tối đa 24 lượt ML, 32 API attempts, trần 0,24. Replay ledger với ba trần để xác định prefix nào thật sự được guard cho phép. Tiền request sửa lỗi/trùng vẫn tính. Bất kỳ call không rõ usage làm replay không dùng được.

**Điều kiện để replay hợp lệ:** LLM không được nhận trần USD; prompt, mục tiêu và chân trời 24 lượt giống nhau, USD do executor chặn. Replay chỉ lấy kết quả của các response đã được phép gọi, không nhìn kết quả tương lai. Đây là thí nghiệm prefix tiết kiệm số lần chạy, **không phải ba lần gọi API độc lập**. Nếu sau này để Agent biết trần USD để đổi chiến lược, phải chạy lại nhiều mức thực sự.

Tiêu chí chất lượng theo yêu cầu:

- Đạt ngưỡng: best CV ≥ target đã ghi trước, có ít nhất hai ML experiment thành công.
- Tìm tốt nhất: best CV ≥ tham chiếu tám model − 0,01, có ít nhất hai ML experiment thành công. Không hứa đạt optimum.

Chọn mức thấp nhất đạt ≥80% bài toán hiệu chỉnh trong nhóm; không mức nào đạt thì nhóm **chưa có trần**. Sau đó khóa bảng này, chạy thực sự trên 18 yêu cầu xác nhận ở trần đã chọn. Chỉ nhận trần nhóm nếu ≥80% ở bộ xác nhận (với ba ca cần 3/3). Không sửa ngưỡng hay tăng trần theo kết quả xác nhận; thất bại phải giữ lại và cần version/bộ xác nhận mới. Các nhóm có thể nhận cùng trần nếu bằng chứng như vậy; không cố tạo số khác nhau để minh họa phân loại.

## Giới hạn và thực thi

[Runner theo giai đoạn](../scripts/run_request_policy_study_v2.py): `--stage prepare` không gọi API; `gate` kiểm tra model; `train` chạy hiệu chỉnh; `validate` chạy xác nhận bảng đã khóa. `all` đi qua các gate, dừng khi chất lượng không đạt. Không tự chạy benchmark chính.

Giữ ledger trước dispatch, giới hạn tổng **5 USD** theo giá không cache và reservation cho request chưa rõ. Trần tổng hết thì dừng, không công bố các nhóm thiếu phép thử là đã xác nhận. 5 USD là giới hạn được người dùng duyệt, không phải chi phí dự đoán phải tiêu hết. Bộ kiểm tra, hiệu chỉnh, xác nhận dùng chung ledger này. Khóa file ngăn chạy song song gây vượt trần.

Sáu mẫu hiệu chỉnh và ba mẫu xác nhận mỗi nhóm chỉ cho bằng chứng pilot, chưa đủ bảo đảm tỷ lệ thành công 80% ngoài mẫu. Trần cuối phải kèm phạm vi, tỷ lệ quan sát, số mẫu, model/giá/prompt/registry và các nhóm chưa hỗ trợ. Quy tắc này nhằm cấp trần trước cho yêu cầu mới, không chạy dò bài toán người dùng rồi mới gán ngân sách.


## Phát hiện và sửa tại gate — phiên bản v2

Gate v1 đạt cải thiện F1 và mốc tham chiếu ở cả ba ca, nhưng ca nhiều feature chỉ có 7/8 lượt thành công. Bốn đề xuất bị từ chối do `max_features=1` từ JSON, trong khi registry cần float `1.0`; JSON Schema coi hai biểu diễn số này tương đương, scikit-learn phân biệt kiểu Python. Đây chưa phải bằng chứng model chọn kế hoạch kém.

V2 dùng [adapter biên JSON](../scripts/policy_json_adapter.py): khi một giá trị số chỉ khớp duy nhất một lựa chọn trong registry thì chuyển về kiểu của lựa chọn đó. Không đổi registry/validator, không ép boolean hoặc chuỗi, không đoán khi có hai cách hiểu. Giữ raw response và quyết định gốc; cấu hình thực thi đã chuẩn hóa được audit đối chiếu lại với raw response qua adapter. Chạy lại toàn bộ ba ca gate cùng tiêu chí trước khi hiệu chỉnh.

Bản v1 giữ nguyên nguồn/artifact để truy vết. Phí v1 0,08006575 USD theo usage, 0,08467375 USD bảo thủ được trừ trước; v2 còn tối đa 4,91532625 USD. Hai version dùng khóa và checksum ledger cũ để bảo vệ cùng trần 5 USD. Các trường `duplicates` trong harness lịch sử đếm mọi cấu hình bị từ chối; từ v2 tách trùng thật và cấu hình sai, không diễn giải số cũ là số trùng thuần túy.

## Bảng phân loại dùng khi tiếp tục ngày 31/10/2026

Phân loại đã khóa trước các lần gọi API tiếp theo; không thay nhóm để khớp kết quả.
`B` là macro-F1 của baseline CV được cung cấp, `T` là ngưỡng người dùng yêu cầu,
`p=(T−B)/(1−B)`. Ví dụ B=0,80: T=0,82 có p=0,10; T=0,88 có p=0,40.

| Nhóm | Mục tiêu đầu vào | Đặc tính dữ liệu biết trước |
| --- | --- | --- |
| `target_modest__numeric` | Đạt T, 0 < p ≤ 0,10 | Toàn số, không thiếu, ≤30 feature, lớp thiểu số ≥20% |
| `target_modest__structured` | Đạt T, 0 < p ≤ 0,10 | Có ít nhất một yếu tố: categorical, thiếu, >30 feature, lớp thiểu số <20% |
| `target_stretch__numeric` | Đạt T, 0,10 < p ≤ 0,40 | Nhóm dữ liệu numeric ở trên |
| `target_stretch__structured` | Đạt T, 0,10 < p ≤ 0,40 | Nhóm dữ liệu có yếu tố bổ sung ở trên |
| `maximize__numeric` | Tìm CV tốt nhất trong ngân sách | Nhóm dữ liệu numeric ở trên |
| `maximize__structured` | Tìm CV tốt nhất trong ngân sách | Nhóm dữ liệu có yếu tố bổ sung ở trên |

Tên `structured` ở đây chỉ là mã nhóm; cả hai đều là dữ liệu dạng bảng.
Không khẳng định mọi bài toán trong nhóm thứ hai khó hơn nhóm thứ nhất.
Mỗi nhóm có 6 yêu cầu hiệu chỉnh và 3 yêu cầu xác nhận độc lập; các ngưỡng
phân loại là giả thuyết thiết kế đã công bố, còn số tiền phải được chọn từ kết quả.

## Khôi phục lỗi hạ tầng — 31/10/2026

Có 25/36 phiên hiệu chỉnh đã đóng; phiên `train_noisy_0p1`, seed 302 bị
`credit_balance_exhausted` sau 21 kết quả ML. Không có usage của request lỗi,
vì vậy giữ nguyên reservation 0,108 USD trong tổng trần 5 USD. Không xóa hoặc
coi request đó miễn phí. Phiên cũ và 0,07385375 USD usage đã biết vẫn được giữ.

Chạy đúng một phiên thay thế với cùng dữ liệu, seed, mục tiêu, model, prompt
(ngoại trừ nhãn case có hậu tố thay thế), miền hành động và trần. Quyết định thay
thế do lỗi hạ tầng, không dựa trên điểm F1; không chạy lại các phiên đã đóng để
chọn kết quả đẹp. Phiên mới dùng session ID riêng để replay không trộn request
lỗi vào một quỹ đạo hoàn chỉnh. Tổng chi nghiên cứu tính cả hai phiên.
[Quy tắc và checksum trước khi chạy](../artifacts/week7/request_policy_v2/recovery_plan.json),
[wrapper khôi phục](../scripts/recover_request_policy_v2.py).

Đơn giá GPT-5 mini được đối chiếu lại ngày 31/10/2026 với
[OpenAI pricing](https://developers.openai.com/api/docs/pricing): Standard input
0,25; cached input 0,025; output 2 USD/triệu token, khớp contract đã khóa.
Đây là quy đổi usage theo bảng giá, không phải hóa đơn của nhà cung cấp API.

## Bổ sung quyết định vận hành cho đủ sáu nhóm — 31/10/2026

Người dùng yêu cầu một trần cụ thể cho cả sáu nhóm. Vì trần chi là quyết định
cấp tài nguyên, còn đạt ngưỡng điểm là kết quả chất lượng, bổ sung một đầu ra
**trần vận hành** riêng; giữ nguyên đầu ra **trần đạt tiêu chí pilot** ban đầu.
Không thay tiêu chí ≥80%, không xóa case thất bại, không đổi model để gộp điểm.

Quy tắc được ghi trước khi chạy bất kỳ case xác nhận nào:

1. Nếu nhóm có mức đạt tiêu chí trên hiệu chỉnh, trần vận hành là mức nhỏ nhất
   đó, kể cả khi mức cao hơn cho điểm cao hơn.
2. Nếu không mức nào đạt tiêu chí, chọn mức có nhiều case đạt mục tiêu nhất;
   hòa thì chọn mean best CV cao hơn; hòa tiếp thì chọn mức tiền thấp hơn.
   Gắn nhãn **best effort, không đạt gate hiệu chỉnh**, không gọi là đạt 80%.
3. Giữ nguyên lựa chọn khi xác nhận. Các nhóm đã có validation ở đúng mức thì
   dùng lại; nhóm bị bỏ qua bởi policy nghiêm ngặt được chạy bổ sung trên ba
   case xác nhận đã tạo trước. Không chọn lại mức từ kết quả xác nhận.
4. Bảng cuối ghi đủ số tiền, số đạt trên hiệu chỉnh/xác nhận và trạng thái
   chất lượng. Khi không đạt mục tiêu, trả incumbent thực đo và ghi chưa đạt,
   không tự tăng ngân sách.

[Đăng ký quy tắc, checksum và số phiên xác nhận bằng 0](../artifacts/week7/request_policy_v2/operating_protocol.json),
[mã chọn trần vận hành](../scripts/operating_request_caps.py).
Đây là bổ sung mục tiêu ra quyết định theo yêu cầu người dùng sau khi đã có
một phần training, **không phải giao thức gốc đã đăng ký từ đầu**. Quy tắc chỉ
đọc training; không sử dụng validation để chọn cap. Cả hai đầu ra đều giữ lại.

Trong phép đo này, phiên có target vẫn chạy tiếp sau lần đầu đạt ngưỡng cho tới
horizon/guard; các checkpoint lưu được thời điểm đạt lần đầu. Điều này cho
phép so cùng prefix và xem chất lượng cuối, nhưng không được gọi tiền cuối
phiên là chi phí tối thiểu để đạt target. Nếu triển khai dừng sớm ngay khi đạt
mục tiêu, tiền thực chi có thể giảm; cần đánh giá riêng, không tự sửa quỹ đạo
đang hiệu chỉnh hoặc trộn vào số đo hiện tại.

## Khôi phục timeout xác nhận — 01/11/2026

36 phiên hiệu chỉnh đã hoàn tất và bảng chọn được khóa. Sau hai phiên xác
nhận hoàn tất, `validation_moons_maximize`, seed 901 gặp APITimeoutError sau
11 kết quả ML. Giữ nguyên 0,03386775 USD usage và reservation lỗi 0,108 USD;
không xóa hoặc coi request miễn phí. Một phiên thay thế có ID riêng, giữ cùng
model/target/seed/fold/cap và chỉ đổi nhãn case để truy vết. Giữ cả phiên cũ;
không chọn kết quả tốt hơn giữa hai phiên. Checksum bảo vệ cả selected caps
và quy tắc chọn trần vận hành. [Manifest khôi phục](../artifacts/week7/request_policy_v2/validation_recovery_plan.json).

Hai phiên thay thế là xử lý sự cố của **đợt nghiên cứu**, chi phí cộng vào
trần tổng 5 USD; không ngụ ý policy phục vụ người dùng sẽ tự retry vượt trần
phiên. Client dừng khi lỗi hoặc không còn đủ reservation, không tăng cap.

## Giữ kết quả xác nhận bị timeout lần hai — 01/11/2026

Case `validation_noisy_0p1`, seed 901 có 11 lượt ML đã lưu, best CV 0,844763
so với target 0,847994, rồi API timeout. Phiên này được đóng với trạng thái
`infrastructure_interrupted` và **chưa đạt mục tiêu**, không chạy lại. Giữ
usage đã biết 0,0345245 USD; cộng toàn bộ reservation 0,108 USD, tổng bảo thủ
phiên 0,1425245 USD vẫn trong trần 0,16. Số liệu usage của case này là cận dưới,
không phải tổng hóa đơn đã biết.

Đây là điều chỉnh xử lý hạ tầng sau hai timeout: từ đây các phiên validation
lỗi transport được giữ như kết quả quan sát bị gián đoạn, không retry theo
điểm. Hai phiên thay thế trước đó vẫn giữ lịch sử riêng. Không loại case này
khỏi mẫu số, không tăng cap hoặc sửa target, và không kết luận rằng thất bại
này hoàn toàn do thiếu ngân sách/chất lượng model. [Manifest và checksum](../artifacts/week7/request_policy_v2/validation_interruption_retained.json).

## Điều chỉnh transport và dừng target — 01/11/2026

Sau timeout tiếp theo tại `validation_imbalanced_0p1`, đóng phiên với ba ML
đã lưu, best 0,885829 và chưa đạt mục tiêu; usage 0,0065215 USD, trần bảo thủ
0,1145215 USD gồm reservation lỗi. Không chạy lại phiên này.

Cho các phiên xác nhận chưa bắt đầu: timeout HTTP từ 60 lên 180 giây, SDK
vẫn retry=0; không tăng output token hoặc trần tiền. Yêu cầu target dừng ngay
khi incumbent đạt target sau ít nhất hai ML thành công; maximize không dừng
bằng điểm tham chiếu vì Agent không được biết điểm đó. Prompt/horizon gửi LLM
không đổi trước thời điểm dừng, không chọn lại cap từ validation.

Căn cứ: best-so-far không giảm, nên dừng sau khi đạt target giữ nguyên cờ đạt
mục tiêu của prefix đó và tránh phí gọi tiếp không cần cho yêu cầu. Điểm cuối
cao hơn target và thực chi có thể khác nếu chạy tiếp, do đó không gộp chế độ
này vào một phép so sánh chi phí/điểm cuối như thể mọi phiên cùng quy tắc dừng.
Giữ phiên cũ, công bố thay đổi; không mô tả đây là giao thức gốc từ đầu.
[Manifest và checksum](../artifacts/week7/request_policy_v2/validation_execution_protocol.json),
[các phiên gián đoạn được giữ](../artifacts/week7/request_policy_v2/validation_interruptions.json).
