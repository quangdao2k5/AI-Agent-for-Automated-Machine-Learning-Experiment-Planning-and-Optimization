# Hiệu chỉnh lại trần — thiết kế v3

**Cập nhật 27/11/2026:** người dùng yêu cầu giữ đúng sáu nhóm và bổ sung thực nghiệm. Giao thức đang chạy được khóa riêng tại [kiểm chứng sáu nhóm v4](BUDGET_REPAIR_V4.md): 117 kết quả tham chiếu đã kiểm tra, 24 phiên hiệu chỉnh và 21 phiên xác nhận. Dùng quỹ đạo tối ưu chung và bộ dừng target bên ngoài, không gửi target/witness cho LLM. Các mục dưới đây giữ lịch sử thiết kế v3; chưa có policy mới thay v2.

**22/11/2026: đã triển khai kiểm tra offline; chưa có sáu trần v3 đã xác nhận.** Policy v2 giữ nguyên cho lịch sử và giới hạn vận hành đã duyệt. Không tăng tiền theo kết quả phiên đang chạy. [Kiểm tra ghép cặp](../artifacts/budget_pair_audit_v1/RESULTS.md).

**Cập nhật 25/11:** đã đo và kiểm tra 54 kết quả 9 fold trên sáu dataset, tìm được 12 cặp target trên bốn dataset; chỉ ba cặp qua ranh giới cũ (MAGIC seed 42/137, Breast-w seed 42). Profile B mới có một dataset đủ cặp. Đã khóa giao thức CPU, chưa khóa ma trận API vì coverage chưa đạt và chưa có tập xác nhận mới. [Báo cáo 055](../reports/055-public-witness-screen-and-matched-targets.md), [bảng witness](../artifacts/budget_witness_v3/RESULTS.md). Không trộn điểm mới với điểm 3 fold để fit chung một trần.

## Vấn đề cần sửa

**Cập nhật 26/11:** đã kiểm tra mọi khoảng ngưỡng có thể thay đổi độ phủ trên bộ witness mới. Đổi điểm chia đơn thuần chỉ ghép được tối đa 1 dataset A và 0 dataset B ở đủ ba seed; ba khoảng phù hợp cho Blood/MAGIC/Phoneme không giao nhau. Vì vậy chưa fit lại ngưỡng trung vị hoặc mở ma trận API. Phải sửa thiết kế phân tầng/bổ sung nguồn trước; chưa tự gộp nhóm hoặc thay policy. [Phép tính và giới hạn kết luận](../reports/056-budget-partition-feasibility.md).

Trần target thấp B từng chủ yếu dựa trên Breast-w, còn target cao B chủ yếu dựa trên Madelon. Chênh lệch 0,041/0,022 USD trộn ảnh hưởng dataset với mức target. `p=(target−LR)/(1−LR)` mô tả mức cải thiện yêu cầu, không phải mô hình dự đoán chi phí. A/B gộp nhiều đặc điểm; ngưỡng 30 feature/20% lớp thiểu số chưa có bằng chứng dự đoán giá tốt.

Vì vậy **sáu nhóm là giả thuyết phân tầng cần kiểm tra**, không phải sáu mức độ khó đã chứng minh. Không nâng trần nhóm cao chỉ để bảng có thứ tự đẹp; cũng không đổi tên hai target cùng nằm trong nhóm thấp thành hai nhóm thấp/cao.

## Bước 1 — đối chiếu cùng bài toán bằng log cũ

Ghép hai target có witness trên cùng dataset, seed, split, metric, registry. Chọn điểm thấp nhất/cao nhất trong các witness hợp lệ của cùng bài toán; không tạo target bằng tỷ lệ khoảng cách tới 1. Giữ thông tin nguồn công khai và cấu hình witness ở evaluator.

Trên **một quỹ đạo Maximize chung**, tìm thời điểm đầu best-so-far chạm từng target. Target cao không thể được chạm trước target thấp trên cùng quỹ đạo. Đây là kiểm tra tác động của mốc chất lượng; không chứng minh LLM nhận hai yêu cầu target khác nhau sẽ tạo cùng quỹ đạo.

`scripts/budget_pair_audit.py` kiểm tra hash witness, registry và macro-F1 từ confusion matrix theo bộ chứng cứ cũ; dựng lại reservation từ request đã lưu. Xuất từng cặp, nhóm cũ, chi phí và những cặp thiếu quỹ đạo/chưa đạt. Không gọi API, không dùng test, không sửa artifact lịch sử. Dữ liệu đã xem đều là development, kể cả trước kia mang tên validation.

## Bước 2 — khóa tập chạy bổ sung trước API

1. Giữ model tham chiếu GPT-5 mini low để tránh mở lại benchmark chọn model lúc này. **Khóa một phiên bản agent, prompt/context, registry, giao thức CV, giá và giới hạn output trước khi thu log mới.** Không trộn chi phí v4 ba fold với v7/v9 chín fold thành một mẫu cùng policy; rubric mới không yêu cầu đổi agent.
2. Trên mỗi dataset/seed, chuẩn bị cặp target thấp/cao có witness và yêu cầu Maximize. Mục tiêu là cùng tập dataset góp mặt ở cả hai mức target trong từng profile. Những dataset chưa có cặp witness hợp lệ phải tìm thêm cấu hình công khai tương thích rồi đo lại trước, không bịa target cho đủ ô.
3. Để kiểm tra chính sáu nhóm cũ, cặp target phải nằm hai phía ranh giới cũ. Nếu không tìm được đủ cặp trên nhiều dataset, báo phân nhóm chưa được hỗ trợ và xét phương án gộp/đổi phân nhóm trên tập phát triển; không ép witness hoặc ranh giới theo phí mong muốn.
4. Mức sàn thiết kế: ít nhất **3 dataset hiệu chỉnh/profile**, mỗi dataset 3 seed; **2 dataset khác/profile** dành riêng xác nhận. Đây là sàn cho pilot sinh viên, không phải bảo đảm thống kê. Hai seed của cùng dataset không thay cho hai dataset. Số lần lặp LLM và trần thu thập phải khóa trong manifest trước khi gọi API.
5. Chạy theo giai đoạn: hoàn tất witness/coverage → probe tích hợp một cặp → thu hiệu chỉnh → khóa trần → xác nhận riêng. Với target, LLM nhận target thật và dừng khi đạt; cùng dataset/seed giữ mọi điều kiện khác. Đảo thứ tự các nhánh, giữ cả thất bại/lỗi. Maximize tối đa 24 ML gồm LR, không đồng nghĩa 24 API call.

Bộ case cũ chưa đáp ứng sàn trên. Chưa khóa ma trận live hoặc nâng hạn mức cho một đợt mới chỉ bằng tài liệu này. Không lặp lại toàn benchmark để bù cho một thiết kế ghép cặp chưa đủ.

## Bước 3 — chọn trần theo mức đáp ứng, không lấy max mặc định

Với mỗi phiên, chi phí theo usage báo riêng. Chi phí tính vào ngân sách dùng giá đã khóa, không giảm theo cache và giữ khoản request chưa rõ usage. Retry/rejection/lỗi vẫn tính; request chưa biết usage không được coi miễn phí.

Ở request `i`, guard cần đủ `S_trước_i + reservation_i`, với reservation theo input cụ thể và giới hạn output. Mức cần để đi tới target là:

`C_case = max(S_trước_i + reservation_i, S_sau_i)` trên các request tới lần đầu đạt target.

Không cộng thêm một khoản cố định vào chi phí cả phiên. Reservation là kiểm soát trước một request, không phải một lần gọi thêm ngoài 24 lượt ML. Khi số token ước lượng thiếu hoặc có bất thường, đánh dấu để xử lý; guard không thể hoàn tác tiền của request đã gửi.

Cho mỗi trần ứng viên `B`, tính:

`R(B) = trung bình theo dataset [số case đạt trong B / tổng case đã khóa của dataset đó]`.

Mỗi dataset có trọng số ngang nhau. Case chưa đạt vẫn trong mẫu, chi phí đạt là chưa biết — không dùng toàn bộ phí đã tiêu làm bằng chứng đã đạt. Không tính phân vị chỉ trên các case thành công. Chọn **mức nhỏ nhất làm tròn lên 0,001 USD có R(B) ≥ 80%** trên hiệu chỉnh. Báo thêm đường cong 70%/90% để thấy đánh đổi, không đổi mục tiêu 80% sau khi xem xác nhận. Nếu không đạt, trả về “chưa có ứng viên”, không tự nâng giá hoặc bỏ ca khó.

80%, sàn số dataset và bước làm tròn là **lựa chọn vận hành của dự án**, không phải số được tài liệu khoa học bảo đảm. Hàm `balanced_frontier()` đã thực hiện cách tính và chặn dùng validation để fit; chưa dùng nó để phát hành trần v3 từ bộ mẫu thiếu.

Với Maximize, giữ mốc phân tích 95% phần gain quan sát trong một quỹ đạo đủ 24 lượt để đối chiếu lịch sử; đó không phải tối ưu toàn cục. Phiên hoàn tất không tăng so với LR: báo riêng là giữ baseline, không tuyên bố tìm thấy cải thiện. Phiên gián đoạn chưa biết best đủ 24: không suy ra mốc 95%; chưa được chứng nhận đạt, vẫn giữ trong số case đã khóa.

## Bước 4 — xác nhận và kiểm tra phân nhóm

- Khóa cả partition lẫn trần trước khi chạy bộ xác nhận theo dataset riêng. Báo tỷ lệ đạt, chi phí, dừng vì cap/lỗi, số dataset và từng dataset; không chỉ nêu trung bình hoặc sáu con số.
- Kiểm tra độ nhạy bỏ từng dataset trên hiệu chỉnh. Nếu một dataset quyết định gần hết trần hoặc nhóm không cải thiện đánh đổi chất lượng–chi phí, giữ nhãn “pilot chưa đủ căn cứ” hoặc thiết kế lại trên development. Không đổi policy theo bộ xác nhận rồi tiếp tục gọi chính bộ đó là độc lập.
- Đối chiếu prefix của quỹ đạo dài là hồi cứu. Cần xác nhận vận hành live với cap đã khóa; nếu USD còn lại được gửi vào prompt, replay không tái hiện được hành vi live.
- Sau khi trần và agent ổn định mới rà lại benchmark chọn model. Đánh giá chất lượng cuối cùng của năm phương pháp cần dataset chưa dùng sửa; không ghép điểm cũ và mới khác giao thức thành một bảng thắng/thua.

## Tham khảo và phần tự thiết kế

[COCO Performance Assessment](https://numbbo.github.io/coco-doc/perf-assessment/) đánh giá chi phí số lần gọi hàm mục tiêu tới các mốc chất lượng và tổng hợp theo tập bài toán/target. Dự án tham khảo cách đo *first hitting cost*, chuyển đơn vị sang USD API; COCO không đưa ra sáu nhóm, 80%, 95% hay số tiền cho dự án này.

[Tài liệu cross-validation của scikit-learn](https://scikit-learn.org/stable/modules/cross_validation.html) giải thích nguy cơ dùng test để điều chỉnh mô hình và cần tách đánh giá cuối. Ở đây áp dụng thêm tách **dataset dùng sửa policy** khỏi dataset xác nhận; đây là thiết kế thực nghiệm của dự án.

Việc ghép cặp, cân bằng trọng số dataset và kiểm tra phân nhóm là lựa chọn phương pháp nhằm xử lý trực tiếp confounding đã thấy; không tuyên bố một bài báo đã xác nhận các ngưỡng hoặc bảo đảm ngân sách của ta.
