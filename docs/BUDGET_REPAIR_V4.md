# Kiểm chứng lại sáu nhóm và trần chi phí

Ngày khóa giao thức: 27/11/2026. **Hoàn tất 28/11/2026:** đủ 45 phiên ban đầu và chín phiên bổ sung, tất cả 24 lượt. Sáu trần v4 đạt tiêu chí pilot ở lần kiểm tra riêng tương ứng; Target thấp A chỉ có 1/1 mẫu mới. [Kết quả đầy đủ và phép tính từng số tiền](../reports/058-six-group-cap-validation-results.md). **Chưa thay cấu hình của benchmark cũ**.

**Kết quả 45 phiên:** đủ 1.080 lượt ML, 1.215 request; usage 3,34763315 USD, tính vào ngân sách 3,57045875 USD. Ba nhóm đạt kiểm tra riêng; Target thấp A, Maximize A/B chưa đạt 80%. [Kết quả xác nhận lần đầu](../artifacts/budget_repair_v4/study/cap_completion/confirmation.json), [audit toàn bộ](../artifacts/budget_repair_v4/study/cap_completion/audit_all.json). Không sửa các kết quả này khi điều chỉnh trần.

## 1. Giữ sáu nhóm, sửa cách kiểm chứng

Theo yêu cầu người dùng, giữ nguyên ba loại mục tiêu × hai profile dữ liệu:

| Mục tiêu | A — numeric | B — structured |
| --- | --- | --- |
| Target có khoảng cải thiện thấp hơn | `p ≤ 0,40963828987535333` | `p ≤ 0,24869281414083166` |
| Target có khoảng cải thiện cao hơn | `p` lớn hơn ngưỡng A | `p` lớn hơn ngưỡng B |
| Maximize | Tối ưu trong giới hạn phiên | Tối ưu trong giới hạn phiên |

`p = (target − LR khởi tạo)/(1 − LR khởi tạo)`. Profile B có ít nhất một dấu hiệu: dữ liệu thiếu, hơn 30 feature, hoặc tỷ lệ lớp nhỏ dưới 20%; còn lại là A. Không gọi A/B là dễ/khó. Các ngưỡng là lựa chọn thiết kế từ pilot cũ, **không phải quy luật được một bài báo xác nhận**.

Phép kiểm tra ở báo cáo 056 đúng với điều kiện đã đặt ra: mỗi dataset phải có cặp target qua cùng một ngưỡng ở đủ cả ba seed. Tuy nhiên, đó là một điều kiện thiết kế quá chặt, không phải điều kiện bắt buộc để kiểm chứng ngân sách. Lần này kiểm tra hai câu riêng:

- Trên **cùng dataset, seed, quỹ đạo**, đạt target cao cần chi phí ít nhất bằng đạt target thấp. Không dùng hai dataset khác nhau để chứng minh quan hệ này.
- Trần học cho một nhóm có đạt tỷ lệ đáp ứng đã đặt trước trên **dataset xác nhận riêng** không? Câu này kiểm tra khả năng áp dụng nhóm, thay vì yêu cầu mọi dataset phải có target ở cả hai phía ngưỡng.

## 2. Target có lời giải kiểm chứng

Cấu hình công khai được kiểm tra toàn bộ pipeline với registry, sau đó đo lại macro-F1 trên đúng dữ liệu và 9 fold development của dự án. Accuracy công bố chỉ là thông tin nguồn. Không dùng nó làm target macro-F1 và không tạo target bằng phần trăm khoảng cách tới 1. Cấu hình lời giải nằm ở evaluator, không đưa cho Agent.

Đã xác minh **117 kết quả 9 fold từ 351 khối 3 fold**, gồm LR và cấu hình tham chiếu trên 15 dataset × 3 seed. Trong đó 54 kết quả cũ được giữ lại, bổ sung 63 kết quả. Không đo test. Các nguồn không vượt LR vẫn được lưu, không tạo target cải thiện giả từ chúng.

| Vai trò | Dataset |
| --- | --- |
| Hiệu chỉnh — 24 phiên | Breast-w, Madelon, QSAR, MAGIC, Phoneme, Blood Transfusion, Sonar, Spambase |
| Xác nhận — 21 phiên | Ionosphere, Banana, Vertebra-column bản hai lớp, Wilt, Ringnorm, KC1, Parkinsons |

Sonar bổ sung được cặp target thấp/cao nhóm B trên ba seed. Việc sàng lọc thêm Ringnorm, KC1 và Parkinsons diễn ra trước khi có kết quả chi phí Agent. Giữ cả các nguồn đo không cải thiện LR. Haberman bị loại trước khi train vì có feature nominal và chưa kiểm chứng pipeline encoding tương ứng.

Các dataset được tách theo vai trò của nghiên cứu ngân sách; đây không phải khẳng định mọi dataset chưa từng xuất hiện trong dữ liệu huấn luyện LLM. Parkinsons ở bản numeric này không có mã người nói để chia theo người; kết quả chỉ áp dụng giao thức chia theo dòng/nhóm feature trùng, không chứng minh khả năng tổng quát sang người mới.

## 3. Chạy một quỹ đạo, đo nhiều mục tiêu

Giữ GPT-5 mini snapshot `2025-08-07`, reasoning effort `low`, Agent v7 có feedback, 9 fold CV, tối đa 24 thí nghiệm **tính cả LR**. Sau bốn đề xuất không hợp lệ, dùng nhánh sửa v7 đã có; không retry lỗi API tự động. Giới hạn output bình thường 4.000 token, nhánh sửa 2.000 token; tối đa 46 request/phiên.

**Thay đổi thiết kế cần nói rõ:** Agent tối ưu macro-F1 theo lịch sử và feedback; target, trần USD và cấu hình witness không nằm trong prompt. Bộ điều khiển bên ngoài dừng khi đạt target hoặc không còn đủ ngân sách. Do đó có thể dùng cùng phần đầu quỹ đạo để đo nhiều target/trần. Không mô tả nghiên cứu này là Agent thay đổi kế hoạch theo mức target được gửi vào prompt.

Tư tưởng đo lần đầu chạm target và tỷ lệ đạt theo ngân sách tham khảo [COCO — Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/). COCO không quy định sáu nhóm, mức 80%, 24 lượt, hệ số 95% hoặc số USD của dự án; những phần này là lựa chọn giao thức được khóa trước khi đo.

## 4. Tính trần, không cộng khoản tiền cố định

Với target có witness, lấy thời điểm đầu tiên incumbent đạt target. Tại thời điểm đó lưu riêng:

1. Chi phí theo usage: tính input/output và giảm giá cache đã ghi nhận.
2. Chi phí tính vào ngân sách: không trừ giảm giá cache; giữ khoản tiền cho request chưa rõ usage.
3. Trần tối thiểu để bộ kiểm tra trước request cho phép đi tới thời điểm đó: `max(chi phí đã tính trước request + mức giữ chỗ của chính request đó)` trên các request của phần đầu phiên.

Mức giữ chỗ tính từ **payload thực tế của từng request**, tokenizer đã hiệu chỉnh và giới hạn output đang áp dụng. Đây là yêu cầu của bộ thực thi để không gửi request không đủ ngân sách; không phải cộng thêm một lượt LLM vào cuối phiên. Báo cáo phải hiển thị riêng chi phí đo và trần thực thi, không gọi hai số này là một.

Request bị từ chối vẫn tính tiền; chỉ request hợp lệ rồi chạy ML mới có kết quả ML. Case không đạt target giữ `unreached`, không biến thành chi phí 0 và không bỏ khỏi mẫu.

Với Maximize, chỉ khi có đủ 24 kết quả mới lấy mốc giữ 95% phần cải thiện đã quan sát: `LR + 0,95 × (best phiên − LR)`. Phiên chưa đủ 24 không có mốc tham chiếu hoàn chỉnh. Nếu LR vẫn tốt nhất thì ghi riêng `flat_baseline`; không gọi đó là thành công cải thiện. Mốc này không phải tối ưu toàn cục hay xác suất thành công 95%.

Chọn trần nhỏ nhất đạt **80% tỷ lệ đáp ứng cân bằng dataset** trên hiệu chỉnh, làm tròn lên 0,001 USD. Cân bằng theo dataset → seed → các target của seed; dataset nhiều witness không có trọng số lớn hơn. Mỗi nhóm target cần ít nhất hai dataset hiệu chỉnh, mỗi nhóm Maximize ít nhất ba. 80% là tiêu chí vận hành của pilot, không phải bảo đảm thống kê cho 80% mọi yêu cầu tương lai.

Áp ràng buộc vận hành `trần target cao ≥ trần target thấp` trong cùng profile; lưu cả kết quả trước ràng buộc. Ràng buộc này không chứng minh p dự báo được chi phí và không sửa số đo thực tế. Nếu không đạt coverage yêu cầu thì ghi rõ nhóm chưa có trần đủ bằng chứng, không tự nâng số tiền hay hạ chuẩn.

## 5. Xác nhận và điều kiện công bố

Khóa các trần ứng viên trước khi thu kết quả Agent trên bộ xác nhận. Sau đó thu quỹ đạo xác nhận riêng và phát lại bộ kiểm tra ngân sách trên đúng phần đầu quỹ đạo. Đây là **xác nhận từ quỹ đạo mới sau khi khóa trần**, không phải chạy riêng một Agent nhận target ở từng case.

Bảng cuối phải có đủ sáu nhóm, số dataset/target, chi phí đo, trần ứng viên, tỷ lệ đạt hiệu chỉnh, tỷ lệ đạt xác nhận và case thất bại. Nhóm có quá ít dữ liệu chỉ là bằng chứng pilot; nhóm không đạt phải báo rõ. Không tự động thay policy khi mới có kết quả hiệu chỉnh.

Hạn mức thu thập ban đầu: A 0,089 USD/phiên, B 0,104 USD/phiên. Sau ba phiên A dừng ở lượt 23, người dùng đã duyệt 0,104 USD/phiên và tổng tối đa **4,680 USD**. Nối tiếp đúng ba request để đủ lượt tham chiếu, giữ mọi prefix đã trả tiền. Đây là giới hạn thu thập nghiên cứu, **không phải trần nhóm đã tìm được**.

## 6. Điều chỉnh sau kiểm tra lần đầu, rồi kiểm tra riêng lần nữa

Giữ ba trần đã đạt. Với ba nhóm chưa đạt, chọn mức thấp nhất trên bước 0,001 USD đạt ít nhất 80% trong **cả hai tập cũ**. Kết quả khóa trước API bổ sung: Target thấp A **0,011**, Target cao A **0,051**, Target thấp B **0,012**, Target cao B **0,027**, Maximize A **0,036**, Maximize B **0,066 USD**. Không cộng một số tiền hoặc một tỷ lệ dự phòng tùy ý.

**Tập xác nhận cũ đã trở thành dữ liệu phát triển đối với ba mức điều chỉnh.** Tỷ lệ tăng trên tập cũ không được gọi là xác nhận độc lập. Ba mức giữ nguyên vẫn giữ nguyên kết quả xác nhận ban đầu.

Khóa chín phiên kiểm tra bổ sung: Banknote, Heart Statlog, Climate, mỗi dataset ba seed; không nằm trong 15 dataset ở trên. Banknote từng dùng trong pilot lịch sử của dự án, nên không phải bộ dữ liệu hoàn toàn chưa từng sử dụng. Target thấp A của Banknote seed 2026 lấy từ Decision Tree công khai, đo lại 9 fold; các seed không có witness cải thiện chỉ kiểm tra Maximize. Pima bị loại khỏi ma trận API sau khi RF và NB tham chiếu không vượt LR; KC2 cũng không có target phù hợp. Giữ mọi kết quả sàng lọc, không tạo target từ giả định.

Đợt bổ sung tối đa 9 × 0,104 = **0,936 USD**; cộng số đã tính ngân sách là 4,50645875 USD nếu dùng hết, vẫn dưới tổng 4,680 USD. Không chỉnh tiếp trần theo kết quả đợt bổ sung; nhóm nào không đạt sẽ giữ nhãn không đạt. [Ba mức điều chỉnh và phép tính](../artifacts/budget_repair_v4/final_validation/revised_caps.json), [ma trận và bổ sung điều kiện chọn dataset trước API](../artifacts/budget_repair_v4/final_validation/contract.json).

**Kết quả đợt bổ sung:** Target thấp A 1/1, Maximize A 5/6 (83,33%), Maximize B 3/3. Heart seed 42 không đạt trần Maximize A vẫn được giữ trong mẫu. Ba phiên Heart bị timeout được nối tiếp trong phần ngân sách còn lại, không bỏ tiền giữ chỗ hoặc chạy lại ML cũ. Đối soát đủ 246 request (243 có response, 3 chưa rõ usage), 207 action và 621 khối CV. [Kết quả](../artifacts/budget_repair_v4/final_validation/confirmation.json), [audit](../artifacts/budget_repair_v4/final_validation/audit_all.json).

Toàn đợt: **3,99658670 USD theo usage đã biết; 4,28956925 USD tính vào ngân sách**. [Policy v4 và bằng chứng từng nhóm](../configs/grounded_cost_policy_v4.json) được xuất riêng, chưa đổi mặc định runner hoặc sửa bảng benchmark lịch sử.

## Minh chứng

- [Giao thức, vai trò dataset, target, hash và giới hạn đã khóa](../artifacts/budget_repair_v4/study/contract.json).
- [Kiểm tra 117 kết quả tham chiếu và 351 khối CV](../artifacts/budget_repair_v4/study/reference_verification.json).
- [Bộ chạy phiên](../scripts/budget_repair_v4/study.py), [tính chi phí/coverage](../scripts/budget_repair_v4/analysis.py), [bộ chạy theo giai đoạn](../scripts/budget_repair_v4/batch.py).
- [Kiểm thử chi phí và target](../tests/test_budget_repair_analysis.py), [kiểm tra nguồn](../tests/test_budget_repair_references.py).
