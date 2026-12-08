# 057 — Giữ sáu nhóm, bổ sung bằng chứng và đo lại trần

**Ngày:** 27/11/2026  
**Trạng thái cập nhật 28/11:** đã hoàn tất 24 phiên hiệu chỉnh và 21 phiên xác nhận, tất cả đủ 24 lượt; lần đầu ba nhóm đạt tiêu chí 80%, ba nhóm chưa đạt. Sau điều chỉnh và chín phiên bổ sung, sáu trần đạt tiêu chí pilot tương ứng; xem [kết quả cuối ở báo cáo 058](058-six-group-cap-validation-results.md). Các phần “năm ứng viên/chờ duyệt” bên dưới là lịch sử. Không sửa kết quả xác nhận lần đầu.

**Sau nối tiếp:** chỉ thêm ba request, usage 0,01120865 USD. Tổng hiệu chỉnh: 24 phiên × 24 lượt = 576 lượt ML, 648 request; usage 1,81174295 USD. Maximize A có trần ứng viên **0,034 USD**, đạt 88,89% trên hiệu chỉnh; năm mức còn lại không đổi. [Sáu ứng viên đã khóa](../artifacts/budget_repair_v4/study/cap_completion/frozen_caps.json), [đối soát 648 context và 1.656 khối CV](../artifacts/budget_repair_v4/study/cap_completion/audit_calibration.json).

**Kết quả xác nhận lần đầu:** Target thấp A 50%; Target cao A 100%; Target thấp B 100%; Target cao B 100%; Maximize A 66,67%; Maximize B 77,78%. [Kết quả đầy đủ, giữ cả case không đạt](../artifacts/budget_repair_v4/study/cap_completion/confirmation.json). Tổng 45 phiên: 1.080 lượt ML, 1.215 request, usage **3,34763315 USD**, tính ngân sách **3,57045875 USD**. [Audit toàn bộ 45 phiên](../artifacts/budget_repair_v4/study/cap_completion/audit_all.json).

## Kết quả chính

Giữ đúng sáu nhóm theo yêu cầu người dùng. Đã kiểm tra **117 kết quả 9 fold, tương ứng 351 khối 3 fold** trên 15 dataset × 3 seed; bổ sung 63 kết quả ngoài 54 kết quả trước đó. Target lấy từ cấu hình công khai trong registry, đo lại trên đúng fold/metric của dự án. Không dùng accuracy công bố làm macro-F1.

Đã khóa **24 phiên hiệu chỉnh và 21 phiên xác nhận**. Bộ xác nhận có case thuộc đủ sáu nhóm; các nguồn không cải thiện LR vẫn được lưu. Đã chạy hết giai đoạn hiệu chỉnh: **573 lượt ML, 645 request; usage 1,80053430 USD, tính vào ngân sách 1,92895350 USD**. Có 21 phiên đủ 24 lượt và ba phiên dừng tại 23 lượt. Tổng cộng 30 kiểm thử đạt, gồm hai kiểm thử nối tiếp phiên bổ sung.

Đây chưa phải kết luận có sáu trần đủ bằng chứng: năm ứng viên đã được khóa ở bản đầu; cần hoàn tất ba lượt tham chiếu còn thiếu để tính Maximize A, khóa bộ trần hoàn chỉnh rồi kiểm tra trên bộ xác nhận riêng. Trần v2 và các kết quả benchmark lịch sử chưa thay đổi.

## Bảng ứng viên sau hiệu chỉnh

| Nhóm | Trần ứng viên USD/phiên | Tỷ lệ đạt cân bằng dataset tại trần | Dataset / yêu cầu |
| --- | ---: | ---: | ---: |
| Target thấp hơn — A | 0,009 | 83,33% | 2 / 10 |
| Target cao hơn — A | 0,051 | 88,89% | 2 / 11 |
| Target thấp hơn — B | 0,012 | 83,33% | 2 / 8 |
| Target cao hơn — B | 0,027 | 91,67% | 4 / 10 |
| Maximize — A | Chưa có | Tối đa 66,67% trong mẫu hiện tại | 3 / 9 |
| Maximize — B | 0,038 | 80,00% | 5 / 15 |

Các tỷ lệ là trên hiệu chỉnh, **chưa phải xác nhận độc lập**. “Yêu cầu” gồm các target trên từng dataset/seed; một quỹ đạo có thể cung cấp bằng chứng cho nhiều yêu cầu. Hai target cao của Phoneme seed 42 không đạt vẫn nằm trong mẫu. Không có phiên Maximize nào được tính đạt nhờ LR là best từ đầu.

Không cần áp tăng trần do ràng buộc thứ tự ở kết quả này: trần target cao đã lớn hơn trần target thấp ở cả A và B. Số tiền là điểm nhỏ nhất trên đường coverage đã đo đáp ứng tiêu chí 80%, có kiểm tra request admission; không phải max chi phí cộng một khoản tiền cố định.

### Vì sao Maximize A chưa có số?

Phoneme seed 2026, Blood Transfusion seed 42 và 2026 dừng ở 23/24 lượt. Giới hạn thu thập 0,089 USD chặn request cuối vì không đủ giữ chỗ theo giới hạn output hiện hành, dù chi phí đã tính mới khoảng 0,0806–0,0839 USD. Do giao thức cần best của đủ 24 lượt, ba phiên này chưa có mốc tham chiếu Maximize. Giữ chúng trong mẫu khiến mức coverage quan sát tối đa là 6/9, dưới 80%.

Đây là vấn đề của **giới hạn thu thập bằng chứng được chọn quá thấp**, không phải bằng chứng Agent không cải thiện được và không được sửa bằng cách loại ba case. Phương án đã chuẩn bị: giữ nguyên model, prompt, giới hạn output, folds và toàn bộ lịch sử; nối tiếp các phiên dưới giới hạn thu thập 0,104 USD/phiên, bằng mức B đang dùng. Tổng hạn mức tối đa của cả ma trận khi đó là 4,680 USD; không đồng nghĩa sẽ tiêu hết số tiền này.

Phương án đang chờ người dùng duyệt vì trước đó người dùng yêu cầu giữ đúng trần từng case. **Chưa gọi API thêm theo giới hạn mới.** Bản ứng viên đầu và các phiên cũ được giữ nguyên; phần nối tiếp có manifest và ledger riêng, khi tổng hợp chỉ tính prefix một lần.

### Các lỗi thực tế giữ lại trong kết quả

- 570/573 lượt ML thành công. Ba lượt RF 400 cây, `max_features=1.0` trên Madelon bị timeout trong các khối CV; giữ nguyên lỗi và chi phí, không điền điểm thay thế.
- 94 request đề xuất cấu hình tương đương đã thử và hai output không hoàn chỉnh/bị từ chối. Tất cả 96 request này được tính chi phí nhưng không tính là lượt ML. Đây là phần lãng phí cần nhìn thấy trong đánh giá Agent, không được bỏ khỏi việc tính trần.

## Sửa cách làm ở đâu?

1. **Không so target thấp của dataset này với target cao của dataset khác để giải thích độ khó.** Đo lần đầu chạm từng target trên cùng quỹ đạo. Kiểm tra độc lập việc trần của nhóm áp dụng được tới các dataset khác.
2. **Không cộng một khoản USD cố định vào cuối phiên.** Lưu chi phí thực đo và kiểm tra từng request có đủ ngân sách để gửi không. Tính cả request bị từ chối; case chưa đạt vẫn nằm trong mẫu.
3. **Không ép kết quả vào sáu nhóm.** Giữ ngưỡng/phân loại cũ; bổ sung nguồn trước khi có chi phí Agent. Điều kiện mọi dataset phải có cặp target qua ngưỡng ở đủ ba seed trong báo cáo 056 là điều kiện riêng quá chặt của thiết kế cũ, không phải yêu cầu thống kê bắt buộc.

## Dữ liệu và nguồn

| Vai trò | Dataset |
| --- | --- |
| Hiệu chỉnh | Breast-w, Madelon, QSAR, MAGIC, Phoneme, Blood Transfusion, Sonar, Spambase |
| Xác nhận | Ionosphere, Banana, Vertebra-column bản hai lớp, Wilt, Ringnorm, KC1, Parkinsons |

Các cấu hình mới gồm SVC/RF trên Sonar, DT/KNN/RF trên Spambase và DT công khai trên những dataset xác nhận. Các run OpenML và nguồn notebook được lưu trong contract. Đây là thực nghiệm công khai; không gọi tất cả là bài báo khoa học. Pipeline cũ chỉ được nhận khi các tham số tương thích đã kiểm tra; giữ rõ thay đổi thư viện, seed, fold và metric. Haberman bị loại trước train vì feature nominal chưa có pipeline encoding tương ứng được kiểm chứng.

Sonar có cặp target thấp/cao qua ngưỡng B ở đủ ba seed. Trong bộ xác nhận, target thấp A đến từ Parkinsons ở hai seed; target thấp B từ Ionosphere/KC1. Độ phủ này vẫn nhỏ, không đủ để tuyên bố bảo đảm cho mọi dataset tương lai. Parkinsons chỉ đánh giá theo giao thức chia dòng hiện tại, không khẳng định tổng quát sang người nói mới.

## Cách xác định và xác nhận trần

- Giữ Agent v7 có feedback, GPT-5 mini snapshot, 24 thí nghiệm tính cả LR, 9 fold development. Target và witness không gửi cho LLM; bộ điều khiển dừng bên ngoài. Nhờ đó các target có thể dùng cùng phần đầu quỹ đạo. Đây không phải thử nghiệm Agent nhận target rồi lập kế hoạch theo target đó.
- Tìm trần nhỏ nhất đáp ứng **80% mẫu cân bằng dataset → seed → target**, làm tròn lên 0,001 USD. Giữ case không đạt trong mẫu. Với Maximize, chỉ dùng mốc 95% phần cải thiện khi đã có đủ 24 kết quả; tách rõ phiên LR vẫn tốt nhất.
- Giữ ràng buộc vận hành trần target cao không nhỏ hơn trần target thấp trong cùng profile, đồng thời công bố số trước ràng buộc. Không coi ràng buộc này là bằng chứng p dự đoán chi phí.
- Khóa trần trước kết quả Agent trên dataset xác nhận. Xác nhận bằng quỹ đạo thu mới và phát lại chính xác kiểm tra ngân sách trên phần đầu phiên. Nhóm không đạt chuẩn phải công bố không đạt, không điều chỉnh số liệu để bảng đẹp.

Tư tưởng lần đầu chạm target và đường tỷ lệ đạt theo ngân sách tham khảo [COCO](https://numbbo.github.io/coco-doc/perf-assessment/). Sáu nhóm, ngưỡng p, 80%, 24 lượt và mức giữ cải thiện 95% là **lựa chọn thiết kế của dự án**, không phải các con số do COCO quy định.

## Kết quả ba phiên hoàn tất đầu tiên

| Dataset, seed 42 | Lượt ML | Chi phí theo usage | Chi phí tính vào ngân sách | Target thấp / cao |
| --- | ---: | ---: | ---: | --- |
| Breast-w | 24 | 0,06940205 USD | 0,07182125 USD | Đạt sau 1 / 9 call |
| Sonar | 24 | 0,07463635 USD | 0,08062675 USD | Đạt sau 1 / 8 call |
| MAGIC | 24 | 0,06790845 USD | 0,06923325 USD | Cả hai đạt sau 1 call |

Call ở bảng là request LLM, không bao gồm LR khởi tạo. Chi phí là **toàn phiên 24 lượt**, không phải chi phí cần tới lúc chạm target. Chưa dùng ba phiên này để tự chốt một trần chung.

Giới hạn thu thập vẫn là 0,089 USD/phiên A và 0,104 USD/phiên B; tổng tối đa của 45 phiên là 4,365 USD. Đây là hạn mức thu thập, không phải chi phí đã tiêu hoặc trần mới đã học. Không ghi chi phí đợt này vào ledger $5 cũ.

## Kiểm tra và minh chứng

- [Giao thức chi tiết và sáu nhóm](../docs/BUDGET_REPAIR_V4.md).
- [Ma trận/target/nguồn/hash khóa trước API](../artifacts/budget_repair_v4/study/contract.json).
- [117 kết quả, 351 khối CV được đối soát](../artifacts/budget_repair_v4/study/reference_verification.json).
- [Breast-w: kết thúc phiên](../artifacts/budget_repair_v4/study/sessions/15_42/complete.json), [chi phí](../artifacts/budget_repair_v4/study/sessions/15_42/cost.json).
- [Sonar: kết thúc phiên](../artifacts/budget_repair_v4/study/sessions/40_42/complete.json), [chi phí](../artifacts/budget_repair_v4/study/sessions/40_42/cost.json).
- [Bộ tính trần và phát lại ngân sách](../scripts/budget_repair_v4/analysis.py), [kiểm thử](../tests/test_budget_repair_analysis.py).

30 kiểm thử bao gồm: nguồn/pipeline, ngưỡng, chi phí request bị từ chối, dừng trước request không đủ tiền, request chưa rõ usage, cân bằng dataset/seed, giữ case không đạt, không dùng xác nhận để fit trần, phát hiện ledger/cấu hình bị thay đổi, dừng hàng đợi khi lỗi và nối tiếp mà không bỏ response đã tính phí.

- [Kết thúc 24 phiên hiệu chỉnh](../artifacts/budget_repair_v4/study/calibration_stage.json).
- [Năm ứng viên, đường coverage và từng yêu cầu chưa đạt](../artifacts/budget_repair_v4/study/frozen_caps.json).
- [Phương án nối tiếp đang chờ duyệt](../artifacts/budget_repair_v4/study/cap_completion/amendment.json), [kiểm thử trước khi chạy](../artifacts/budget_repair_v4/study/cap_completion/preflight.json).

## Bước tiếp theo

Sau khi được duyệt giới hạn thu thập: nối tiếp ba phiên thiếu → kiểm tra và khóa lại bộ ứng viên hoàn chỉnh → chạy 21 phiên xác nhận → công bố tỷ lệ đạt, số tiền và giới hạn bằng chứng cho đủ sáu nhóm. Chưa thay benchmark chọn LLM, chưa chạy lại năm phương pháp và chưa sửa rubric trong đầu việc này.
