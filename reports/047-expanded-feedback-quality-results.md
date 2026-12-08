# 047 — Kết quả đầy đủ sau sửa Agent và nối tiếp các phiên bị ngắt

**Ngày:** 19/11/2026  
**Liên quan roadmap:** cải thiện chất lượng và kiểm chứng feedback, sau tuần 8  
**Trạng thái:** hoàn tất ma trận và kiểm tra số liệu; **chưa đạt mục tiêu chứng minh lợi ích của feedback**.

## Kết quả chính

Đã hoàn tất 36 phiên LLM và 27 phiên baseline CPU, thu được 72 kết quả CV kiểm tra sau khóa cấu hình, gồm 9 LR khởi tạo. Agent có feedback hơn LR khởi tạo trên cả 9 cặp dataset/seed, nhưng **chưa hơn Random Search hoặc nhánh không feedback về trung bình**. Tín hiệu tăng nhỏ của pilot ở báo cáo 046 không giữ được khi mở rộng.

Macro-F1 CV kiểm tra, thang 0–1:

| Phương pháp | Haberman | PC1 | Climate | Trung bình |
|---|---:|---:|---:|---:|
| LLM có feedback | 0,631471 | 0,684095 | 0,693477 | **0,669681** |
| LLM không feedback | 0,636315 | 0,683187 | 0,696612 | **0,672038** |
| Random Search | 0,642518 | 0,666443 | 0,701046 | **0,670002** |
| Optuna TPE | 0,646620 | 0,661457 | 0,689259 | **0,665779** |
| Theo luật | 0,638099 | 0,678700 | 0,690342 | **0,669047** |
| LR khởi tạo | 0,551841 | 0,585076 | 0,620591 | **0,585836** |

Đây là **development**, không phải test độc lập. Không lấy các điểm này trừ trực tiếp điểm test trong báo cáo 044 để tuyên bố mức cải thiện trước/sau: phép đo đã khác. Các bảng test cũ được giữ nguyên.

So sánh feedback sau khi trung bình hai lần lặp LLM trong mỗi cặp dataset/seed:

| Đối chứng | Chênh macro-F1 | Thắng / hòa / thua trên 9 cặp |
|---|---:|---:|
| Không feedback | −0,002357 | 3 / 2 / 4 |
| Random Search | −0,000321 | 3 / 1 / 5 |
| TPE | +0,003902 | 4 / 0 / 5 |
| Theo luật | +0,000634 | 4 / 2 / 3 |
| LR khởi tạo | +0,083845 | 9 / 0 / 0 |

Ở cấp từng lần lặp, feedback thắng/hòa/thua không feedback **5/5/8 trên 18 cặp**. Các khoảng cách với Random, luật và không feedback đều nhỏ; chưa có căn cứ gọi đó là khác biệt có ý nghĩa thống kê. Không kết luận Agent thắng TPE nói chung chỉ từ trung bình cao hơn trong bảng này.

## Đã sửa và kiểm chứng những gì?

- Hoàn tất ma trận **3 dataset × 3 seed × 2 lần lặp × 2 nhánh LLM**, cộng 27 baseline CPU. Tận dụng toàn bộ 15 phiên pilot; không chọn bỏ kết quả xấu hoặc chạy lại để lấy điểm tốt hơn.
- Giữ phép đo chung: mỗi cấu hình có ba bộ CV ba fold, tổng chín fold. Cấu hình cuối được chọn bằng trung bình chín fold, khóa trước bước CV kiểm tra seed 1103/2207. Không dùng điểm kiểm tra để đổi cấu hình.
- Hai nhánh LLM cùng snapshot GPT-5 mini, prompt nền, schema, chính sách khám phá và giới hạn. Chỉ nhánh feedback thấy kết quả/chẩn đoán. Nhánh không feedback vẫn được bộ đánh giá bên ngoài chọn cấu hình tốt nhất, nhưng không nhìn metric khi đề xuất.
- Khắc phục gián đoạn API bằng segment nối tiếp: giữ nguyên kết quả đã chạy, ledger gốc, số lượt còn lại và trần cũ. Năm request chưa rõ usage vẫn được giữ khoản tiền trong ngân sách; không nhận là miễn phí.
- Bổ sung lưu mã lỗi HTTP an toàn để phân biệt giới hạn tốc độ với hết số dư. Lần kiểm tra trả `429 / credit_balance_exhausted`; bốn lỗi trước chỉ có tên `RateLimitError`.

**Kết quả vận hành:** 62 phiên đủ 24 cấu hình; một phiên Haberman seed 137, feedback lần lặp 2, dừng ở 22 cấu hình do trần 0,089 USD. Tổng **1.510 lượt ML đều thành công**. Không còn phiên kết thúc vì chuỗi đầu ra không hợp lệ trong ma trận này. Đây là cải thiện độ tin cậy thực thi, chưa chứng minh chất lượng tối ưu đã đạt.

## Những điểm yếu đã thấy từ bằng chứng

### 1. Đề xuất trùng vẫn tiêu tốn nhiều lời gọi

| Nhánh | Response API | Đề xuất đã thực thi ML | Bị từ chối | Usage của đầu ra bị từ chối |
|---|---:|---:|---:|---:|
| Có feedback | 465 | 412 | 53 | 0,15716640 USD |
| Không feedback | 416 | 414 | 2 | 0,01067675 USD |

Trong 53 đầu ra bị từ chối của feedback: **51 cấu hình tương đương đã thử**, hai đầu ra chưa hoàn chỉnh/bị từ chối. Nhánh không feedback có một cấu hình trùng và một đầu ra chưa hoàn chỉnh/bị từ chối. Lỗi hạ tầng chưa có response được tách riêng, không tính thành lỗi đề xuất của model.

Validator đã ngăn chạy lại thí nghiệm vô ích, nhưng LLM vẫn lặp đề xuất. Sửa điểm này chủ yếu giúp giảm phí gọi lại và nguy cơ dừng sớm; không tự suy ra F1 sẽ tăng, vì 17/18 phiên feedback hiện đã đủ 24 cấu hình.

### 2. Tăng điểm tìm kiếm chưa đồng nghĩa tăng điểm kiểm tra

Sau tám cấu hình đầu, feedback cải thiện thêm best-CV ở **15/18 phiên**, tăng trung bình **0,007496**; không feedback là **11/18 phiên**, tăng **0,005966**.

Tuy nhiên, chênh giữa điểm CV dùng tìm kiếm và CV kiểm tra của cấu hình được chọn là **+0,007049** ở feedback, so với **+0,003088** ở không feedback. Kết quả này phù hợp với giả thuyết Agent đang tận dụng tốt hơn điểm CV đã quan sát nhưng lựa chọn chưa ổn định khi đổi lần chia. **Chưa chứng minh đây là nguyên nhân duy nhất**, hoặc chỉ cần thêm fold là sẽ sửa được.

### 3. Dẫn đúng ID không bảo đảm diễn giải đúng

Đã lưu sáu ví dụ ở vị trí cố định: lượt 10 và 20, seed 42/lần lặp 1, trên cả ba dataset; kèm quyết định tiếp theo. Đây là minh họa, không phải điểm rubric đại diện toàn ma trận.

- **Haberman lượt 10:** incumbent ExtraTrees có train–CV gap khoảng 0,204. LLM viện dẫn khả năng underfitting để tăng độ sâu/capacity; dữ kiện này chưa chứng minh underfitting. Điểm lượt mới giảm từ mức incumbent 0,640968 xuống 0,534685. Lượt 11 có nhắc lại thất bại lượt 10 và đổi cấu hình, nhưng chỉ đạt 0,553232, vẫn thấp hơn incumbent. Có dùng thông tin phản hồi trong lời giải thích chưa đồng nghĩa cập nhật hiệu quả.
- **PC1 lượt 20:** reflection gọi lượt 17 là kết quả mới nhất, trong khi lượt 19 mới là kết quả vừa chạy. Lượt 17 thực tế là incumbent. Schema/ID hợp lệ không phát hiện được sự nhầm lẫn này trong văn bản tự do.

Không coi một giả thuyết ML thất bại là hành động sai mặc định; điều cần sửa là căn cứ, cách hiểu kết quả và việc cập nhật kế hoạch.

## Chi phí

Các số dưới đây tính từ usage và bảng giá đã khóa, chưa đối soát hóa đơn nhà cung cấp; không tính tiền CPU.

| Phạm vi | USD theo usage |
|---|---:|
| Phát sinh sau khi người dùng bổ sung credit ngày 19/11 | **0,86168940** |
| Toàn bộ phần chạy thêm ngoài 15 phiên pilot | **1,85585725** |
| Toàn ma trận, gồm usage pilot được tận dụng | **2,22820270** |

Tổng tính vào ngân sách là **2,34105050 USD**, gồm phần không giảm giá cache và **0,044707 USD** giữ lại cho năm request cũ chưa có usage. Khoản giữ lại không phải khoản đã được xác nhận tính phí và không được cộng thành trần mới.

Từng phiên giữ trần **0,089 USD** cho Haberman và **0,104 USD** cho PC1/Climate; mọi phiên đều đạt kiểm tra trần. Tổng 3,564 USD là tổng hạn mức của ma trận, không cho phép chuyển tiền thừa giữa các phiên. Pilot được nhập lại không tạo ra lần thanh toán mới.

## Kiểm tra và đầu ra

- **16 unit test đạt**: không rò rỉ metric vào nhánh không feedback, chuẩn hóa/validation, CV lặp, nối tiếp đúng prefix, giữ ngân sách request lỗi; replay từ chối prompt hoặc score bị sửa.
- **63/63 phiên qua replay/audit**: đối chiếu context, schema, config thực thi, kết quả từng fold, nguồn cache, receipt và trần. **72/72 điểm CV kiểm tra hợp lệ**.
- [Bảng đầy đủ, từng seed và từng phiên](../artifacts/quality_study_v1/RESULTS.md).
- [Kiểm tra bản công bố](../artifacts/quality_study_v1/release_verification.json), [kết quả và kiểm chứng](../artifacts/quality_study_v1/comparison.json), [phân tích lỗi/chi phí/chênh lệch](../artifacts/quality_study_v1/analysis.json), [khóa cấu hình](../artifacts/quality_study_v1/audit_selection_lock.json).
- [Ví dụ quyết định và kết quả thật](../artifacts/quality_study_v1/fixed_decision_examples.json), [log kiểm thử](../artifacts/quality_study_v1/unit_tests.log).
- [Protocol và lịch sử nối tiếp](../docs/QUALITY_REPLICATION_STUDY.md), [bộ đánh giá](../scripts/evaluate_quality_study.py), [bộ xuất bảng](../scripts/report_quality_study.py).

## Giới hạn và bước tiếp theo

Đây là dữ liệu đã dùng để sửa Agent; các fold và lần chia có chồng lấp. Không tuyên bố khái quát hóa trên test mới. So với Random/TPE là so cả hệ thống, bao gồm chính sách khám phá; cặp có/không feedback kiểm soát các thành phần này tốt hơn. Chưa chấm rubric toàn bộ lời giải thích tự do.

**Chưa đưa bản này thành phiên bản chính với tuyên bố feedback có lợi.** Hướng sửa tiếp theo dựa trên kết quả, chưa phải cải thiện đã đo:

1. Phản hồi lỗi trùng cần chỉ rõ thí nghiệm trùng và cấu hình tương đương, thay vì chỉ yêu cầu chung “đổi tham số”; kiểm tra offline trước khi gọi lại API.
2. Làm context dễ phân biệt kết quả mới nhất và incumbent; bổ sung ý nghĩa chiều regularization và chẩn đoán precision/recall để giảm các diễn giải sai đã quan sát.
3. Kiểm tra độ ổn định của cách chọn cấu hình trên development bằng các kết quả sẵn có trước khi chạy một ma trận API lớn khác. Khi có ứng viên đủ tốt mới khóa phiên bản để xác nhận trên dữ liệu chưa dùng sửa hệ thống.

Không đổi tiêu chí kết luận hoặc loại trường hợp kém để biến kết quả hiện tại thành thành công.
