# Sáu nhóm yêu cầu và bộ case hiện hành

**Rà soát 22/11/2026:** giữ partition lịch sử để truy vết, nhưng đang kiểm tra lại khả năng phân tầng chi phí. Bộ witness cũ có 10 cặp target cùng dataset/seed; chỉ 3 cặp MAGIC đi qua ranh giới thấp/cao, nhóm B chưa có cặp đi qua ranh giới. Xem [thiết kế v3](BUDGET_RECALIBRATION_V3.md) trước khi dùng sáu nhãn như các mức chi phí có khả năng tổng quát hóa.

**13/11/2026 — đã chốt trần vận hành:** giữ nguyên phân nhóm, policy USD hiện hành ở [grounded_cost_policy_v1.json](../configs/grounded_cost_policy_v1.json); xem [bảng trần và xác nhận](BUDGET_POLICY.md). Các mô tả “chưa gán trần” phía dưới phản ánh mốc khóa phân nhóm 05/11, không phải trạng thái hiện tại.

**Cập nhật runner cùng ngày:** v4 đã chạy sáu case thuộc sáu nhóm: 69 API call / 68 ML mới, 0,28429445 USD; 4/4 target đạt, hai maximize hoàn tất 24 kết quả/phiên. Phân nhóm bên dưới giữ nguyên, chưa gán trần nhóm; một case/nhóm chưa đủ xác nhận mức tiền. [Báo cáo 027](../reports/027-protocol-repair-and-grounded-trajectories.md).

**05/11/2026 — đã khóa phân nhóm và thành viên bộ case để chuẩn bị pilot.** Có **64 yêu cầu trên 11 dataset: 31 target có witness và 33 maximize**. Cả sáu nhóm đều có case ở hiệu chỉnh và xác nhận. **Chưa gán trần USD**; một số nhóm chỉ có một dataset, chưa đủ cơ sở kết luận ngân sách tổng quát.

## 1. Sáu nhóm được xác định thế nào?

Đầu tiên phân dữ liệu numeric thành hai profile:

- **A (`numeric`):** không có giá trị thiếu trên development, tối đa 30 feature, tỷ lệ lớp thiểu số ít nhất 20%.
- **B (`structured`):** có giá trị thiếu, hoặc trên 30 feature, hoặc tỷ lệ lớp thiểu số dưới 20%. Đây vẫn là feature numeric; phiên bản này từ chối categorical.

Các mốc 30 feature / 20% là quy ước thiết kế kế thừa pilot, **chưa được chứng minh là ranh giới chi phí tối ưu**. Sau đó phân mục tiêu thành đạt ngưỡng với khoảng cải thiện tương đối thấp hơn/cao hơn, hoặc maximize:

`p = (target macro-F1 − baseline macro-F1) / (1 − baseline macro-F1)`

`p` là phần khoảng cách từ baseline tới điểm 1 mà yêu cầu muốn cải thiện; không phải dự đoán tiền, độ khó hoặc xác suất thành công. Không tạo target từ công thức này: target đã được đo từ một cấu hình hợp lệ trước khi tính `p`.

| Nhóm | Mục tiêu và điều kiện | Hiệu chỉnh: request / dataset | Xác nhận: request / dataset |
| --- | --- | ---: | ---: |
| 1. Đạt ngưỡng, khoảng cải thiện thấp hơn — A | `p ≤ 0,40963828987535333` | 3 / 1 | 7 / 2 |
| 2. Đạt ngưỡng, khoảng cải thiện cao hơn — A | `p > 0,40963828987535333` | 9 / 2 | 3 / 1 |
| 3. Đạt ngưỡng, khoảng cải thiện thấp hơn — B | `p ≤ 0,24869281414083166` | 3 / 1 | 1 / 1 |
| 4. Đạt ngưỡng, khoảng cải thiện cao hơn — B | `p > 0,24869281414083166` | 3 / 1 | 2 / 1 |
| 5. Maximize — A | Tìm điểm tốt nhất trong ngân sách, không có target cố định | 9 / 3 | 12 / 4 |
| 6. Maximize — B | Tìm điểm tốt nhất trong ngân sách, không có target cố định | 6 / 2 | 6 / 2 |

“Thấp hơn/cao hơn” được so **trong cùng profile**, không xếp sáu nhóm thành một thang dễ–khó. Seed/cấu hình cùng dataset không là các dataset độc lập. Nhóm B đạt ngưỡng ở phía xác nhận hiện đều từ APS Failure, cần giữ giới hạn này khi trình bày.

## 2. Hai điểm chia lấy từ đâu?

Bỏ mốc 10% tự quy ước và giới hạn loại `p > 40%` của phiên bản cũ. Quy tắc mới tính **trung vị `p` của các target hợp lệ trong từng dataset hiệu chỉnh**, rồi lấy **trung vị các giá trị dataset** trong từng profile. Mỗi dataset có một giá trị ở bước cuối, tránh dataset có nhiều cấu hình/seed chi phối số phiếu.

| Profile | Dataset hiệu chỉnh có target | Trung vị `p` của dataset |
| --- | --- | ---: |
| A | MAGIC | 0,2890467817790514 |
| A | Phoneme | 0,5302297979716553 |
| B | Breast-w | 0,16723592137206353 |
| B | Madelon | 0,3301497069095998 |

Vì mỗi profile hiện có hai dataset có target, trung vị ở bước cuối bằng trung bình hai giá trị trên: **A = 0,40963828987535333; B = 0,24869281414083166**. Có 18 target hiệu chỉnh tham gia tính toán; 15 maximize không quyết định điểm chia. Diabetes vẫn thuộc hiệu chỉnh nhưng chưa có target cải thiện hợp lệ.

Đây là lựa chọn thống kê mô tả để phân tầng bộ pilot, chưa phải bộ phân loại chi phí đã học từ LLM. Quy tắc được chọn trong bước khám phá/xây dựng task, sau khi đã xem reference CV; không gọi đây là thiết kế đăng ký trước mọi phép đo reference. Hàm fit chỉ nhận hiệu chỉnh và từ chối bản ghi xác nhận. Không dùng kết quả Agent, token hoặc chi phí; tại thời điểm khóa phân nhóm chưa có Agent chạy trên bộ này.

Cấu hình đã khóa chứa cả điểm chia, trung vị từng dataset, ID đầu vào và checksum nguồn: [grounded_partition_v1.json](../configs/grounded_partition_v1.json). Mã xử lý: [grounded_groups.py](../scripts/grounded_groups.py). Các lần chạy lại phải tái tạo đúng cấu hình, nếu khác phải dùng phiên bản mới.

## 3. Căn cứ nghiên cứu và phần project tự thiết kế

[COCO: Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/) phân biệt đo chi phí để đạt mục tiêu chất lượng với đo chất lượng trong một ngân sách cố định. Project tham khảo hai cách nhìn đó cho `reach_target` và `maximize`; không chuyển số lượt đánh giá hàm của COCO thành USD.

[Auto-sklearn 2.0, JMLR 2022](https://jmlr.org/papers/v23/21-0992.html) học chọn chính sách từ đặc điểm dataset, hỗ trợ hướng phân loại yêu cầu trước khi chạy. Project chưa triển khai bộ chọn chính sách học máy tương đương của họ.

**Không có nguồn trên công bố đúng sáu nhóm, các mốc 30/20%, hai trung vị hoặc trần tiền của project.** Sáu nhóm là thiết kế thực nghiệm của project; hai trung vị có phép tính truy vết được; trần tiền sẽ phải lấy từ phép đo Agent riêng. Chưa có căn cứ để khẳng định nhóm 2 phải đắt hơn nhóm 1, hay nhóm B phải đắt hơn A.

## 4. Bằng chứng mới bổ sung

Đã chạy thêm 12 lượt ML từ bốn cấu hình công khai, giữ nguyên dữ liệu/folds/seed/vai trò của bộ trước:

- Diabetes: [SVC](https://www.openml.org/search?type=run&id=10588014) và [KNN](https://www.openml.org/search?type=run&id=10587990); cả sáu lượt chưa hơn LR, không sinh target.
- Breast-w: [Extra Trees](https://www.openml.org/search?type=run&id=10592483) và [KNN](https://www.openml.org/search?type=run&id=10592523); có ba lượt hơn LR. Seed 42: LR **0,964171**, Extra Trees **0,972395**, KNN **0,970163**. Seed 137: LR **0,952089**, KNN **0,952367**. Ngưỡng cuối là cải thiện rất nhỏ trên CV cố định, không khẳng định khác biệt có ý nghĩa thống kê.

Nguồn là run cộng đồng OpenML; target dùng macro-F1 đo lại, không dùng accuracy của nguồn. Các reference QSAR đã xem có RF10/RF500 hoặc tham số ngoài registry được ghi loại trong [manifest](../configs/grounded_extension_v1.json). Sonar/Heart Statlog được khảo sát nguồn nhưng không chạy trong đợt này.

Một khác biệt thư viện được đối chiếu rõ: `SVC(probability='deprecated')` ở sklearn 1.9.1 thực thi như `False`, theo mã cài đặt được lưu hash và [tài liệu SVC](https://scikit-learn.org/stable/modules/generated/sklearn.svm.SVC.html). Có test so kết quả thực thi hai cách đặt; không bỏ qua mọi tham số khác biệt. Registry tám model và `src` giữ nguyên.

## 5. Mở file nào để kiểm tra?

- [Danh sách 64 case và nhóm](../configs/grounded_requests_v2.json): request + metadata + group; không có cấu hình lời giải. Đây là bộ hiện hành, thay vai trò sử dụng của bản 61 request trước.
- [Bảng 31 target, nguồn và link kết quả thực](../artifacts/week7/grounded_partition_v1/CATALOG.md): mở được từng kết quả để đối chiếu.
- [Bằng chứng evaluator](../artifacts/week7/grounded_partition_v1/evidence.json): witness/config tách khỏi request Agent.
- [Audit](../artifacts/week7/grounded_partition_v1/audit.json): 90/90 ML thành công tính cả đợt 023, độ phủ sáu nhóm và trạng thái chưa xác nhận chi phí.
- [21 test đạt](../artifacts/week7/grounded_partition_v1/tests.log): chống dùng validation để fit, kiểm tra target/witness, kiểm tra phân nhóm và tính tương đương SVC.

## 6. Phạm vi đã khóa và bước tiếp

Khóa bộ case và phân nhóm ở mức pilot, **không khóa một policy USD**. Giữ 5 dataset hiệu chỉnh / 6 xác nhận đã phân trước đo local; không chuyển dataset để lấp nhóm. Reference CV phía xác nhận đã được xem trong xây dựng task, còn kết quả Agent/ngân sách chưa được quan sát. Không dùng phía xác nhận để điều chỉnh prompt, chọn model hay chọn trần sau này.

Bộ case đã được tích hợp vào runner; v4 thêm protocol/typed plan/latest-test binding và đã đo sáu quỹ đạo ở phía hiệu chỉnh. Bước kế tiếp là mở rộng hiệu chỉnh trên các case/seed còn lại, khóa đề xuất rồi mở phía xác nhận. Mọi nhóm có trần hiện là `null`. Khi báo tiền, phải báo riêng số dataset và case, không dùng nhiều seed thay cho bằng chứng trên nhiều dataset. Muốn kết luận trần tổng quát hơn pilot cần thêm dataset độc lập ở các nhóm còn mỏng.
