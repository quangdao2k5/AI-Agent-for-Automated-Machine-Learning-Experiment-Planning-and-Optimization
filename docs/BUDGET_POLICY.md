# Trần API — policy v4, phạm vi pilot

**Cập nhật 28/11/2026:** đã hoàn tất 54 phiên × 24 lượt. Giữ đúng sáu nhóm; sáu mức dưới đây đạt tiêu chí pilot 80% ở lần kiểm tra riêng tương ứng. [Báo cáo 058: phép tính, kết quả và giới hạn](../reports/058-six-group-cap-validation-results.md), [cấu hình v4](../configs/grounded_cost_policy_v4.json).

| Loại yêu cầu | Trần USD/cả phiên | Đạt / yêu cầu kiểm tra |
| --- | ---: | ---: |
| Target thấp hơn — A | **0,011** | 1/1 |
| Target cao hơn — A | **0,051** | 6/6 |
| Target thấp hơn — B | **0,012** | 3/3 |
| Target cao hơn — B | **0,027** | 3/3 |
| Maximize — A | **0,036** | 5/6 |
| Maximize — B | **0,066** | 3/3 |

Trần là giới hạn API, không gồm CPU. Tỷ lệ đạt được tính cân bằng dataset; mức tiền không bảo đảm thành công trên mọi dữ liệu. **Target thấp A mới kiểm tra riêng được một target trên Banknote**, bằng chứng còn mỏng. Banknote từng dùng trong pilot lịch sử, không phải dataset hoàn toàn mới của cả dự án.

Giữ Agent v7 có feedback, GPT-5 mini snapshot 2025-08-07, reasoning low, 9 fold CV, tối đa 24 lượt gồm LR. Target/witness và số USD không gửi LLM; bộ điều khiển áp dừng bên ngoài. Maximize kiểm tra giữ 95% phần cải thiện của quỹ đạo 24 lượt, không phải tối ưu toàn cục. Ba mức chỉnh được khóa trước chín phiên bổ sung; giữ nguyên các kết quả không đạt trước đó.

Policy v4 được xuất riêng để dùng cho lần chạy mới khi chọn rõ phiên bản. **Chưa tự chuyển các runner/benchmark lịch sử sang v4**; các bảng so sánh đã công bố vẫn gắn với trần và phiên bản cũ. Không dùng resolver v1 để đọc v4. Khi đổi Agent/model/giao thức, phải kiểm tra lại khả năng đáp ứng dưới trần.

Đợt kiểm chứng này: 3,99658670 USD theo usage đã biết; 4,28956925 USD tính vào ngân sách, gồm 0,02900175 USD giữ cho ba request timeout chưa rõ usage; dưới tổng 4,680 USD đã duyệt. Không cộng khoản cố định vào mỗi nhóm.

## Lịch sử policy v2

**Rà soát 22/11/2026:** sáu mức bên dưới vẫn là trần pilot đã dùng, chưa phải bằng chứng mức tiền tổng quát theo độ khó. Thành phần dataset của hai nhóm target thấp/cao chưa cân bằng. Đang hiệu chỉnh theo [thiết kế v3 và kiểm tra ghép cặp](BUDGET_RECALIBRATION_V3.md); chưa kích hoạt trần mới hoặc sửa kết quả cũ.

**Chốt ngày 16/11/2026, phạm vi pilot.** Đã bỏ phép cộng cố định 0,022548 USD; dùng guard theo request thực tế. [Báo cáo 036](../reports/036-expanded-budget-confirmation.md), [cấu hình v2](../configs/grounded_cost_policy_v2.json).

| Loại yêu cầu | Trần API/cả phiên |
| --- | ---: |
| Target thấp hơn — A | **0,021 USD** |
| Target cao hơn — A | **0,071 USD** |
| Target thấp hơn — B | **0,041 USD** |
| Target cao hơn — B | **0,022 USD** |
| Maximize — A | **0,089 USD** |
| Maximize — B | **0,104 USD** |

Bốn nhóm Target: replay giữ cả sáu thành công trước đó; không có xác nhận Target mới trong đợt này. Hai nhóm Maximize: khóa cap trước khi chạy bốn case mới trên ba dataset, rồi đối chiếu prefix dưới cap với quỹ đạo 24 lượt; 4/4 giữ ≥95% phần cải thiện. Tỷ lệ giữ lần lượt 96,51%, 100%, 100%, 100%. Đây không phải tỷ lệ thành công được bảo đảm cho mọi dataset.

Model tham chiếu: GPT-5 mini snapshot 2025-08-07, reasoning low, tối đa 4.000 token output. Phân nhóm A/B và partition giữ nguyên. Trần B có tính khoản 0,019998 USD giữ cho hai call lỗi QSAR trong tập hiệu chỉnh; không gọi khoản này là chi phí usage đã đo. Giá/guard/profile phải phù hợp model khi triển khai. Không áp v2 bằng client cũ còn giữ tiền cố định mỗi call.

Policy v2 đã được dùng để đối chiếu benchmark chọn model ([037](../reports/037-llm-selection-under-budget-v2.md)) và benchmark hệ thống ([038](../reports/038-main-benchmark-under-budget-v2.md)); các artifact v1 giữ nguyên lịch sử. Tổng ngân sách nghiên cứu tại mốc sau xác nhận trần là **4,22478405/5 USD**, không phải tổng chi phí project đến hiện tại. [Báo cáo tổng hợp cập nhật 19/11](../reports/048-comprehensive-budget-model-and-system-results.md).

## Lịch sử v1 và quá trình rà soát

Các nội dung bên dưới là lịch sử của v1; không dùng bảng trần cũ thay cho v2 ở đầu trang.

# Phiên bản v1 đã dùng trong thực nghiệm cũ

> **Cập nhật sau khôi phục 15/11:** MAGIC và QSAR đã đủ 24/24 kết quả. Bốn trần Target v2 giữ được sáu target từng đạt; hai trần Maximize ứng viên không đạt kiểm tra chất lượng nên chưa kích hoạt. Xem [báo cáo 035](../reports/035-budget-timeout-recovery.md). Các bảng v1 bên dưới là kết quả lịch sử, không phải sáu trần mới đã xác nhận.

**Rà soát 15/11/2026:** policy v1 bên dưới là phiên bản đã dùng trong thực nghiệm cũ. Đã sửa guard trước call và bỏ công thức cộng cố định 0,022548 USD ở bản v2; kiểm tra hồi cứu cho thấy chưa đủ căn cứ thay toàn bộ sáu trần. Không mở phiên mới theo một bảng trần giảm chỉ bằng phép trừ. [Nghiên cứu và chẩn đoán 033](../reports/033-budget-margin-research-and-diagnostic.md).


**Tổng kết ngày 13/11/2026, phạm vi pilot.** Đã khóa trần trước khi chạy 13 case xác nhận trên sáu dataset riêng. Đây là trần vận hành theo giá/model đã khóa, không phải cam kết luôn đạt target.

| Nhóm yêu cầu | Trần API/phiên | Căn cứ chi phí tính vào ngân sách | Xác nhận trên dataset riêng |
| --- | ---: | ---: | --- |
| Đạt ngưỡng, khoảng cải thiện thấp hơn — A | **0.04 USD** | 0.01383725 USD | 2/2 đạt ngưỡng |
| Đạt ngưỡng, khoảng cải thiện cao hơn — A | **0.09 USD** | 0.06424625 USD | 2/2 đạt ngưỡng |
| Đạt ngưỡng, khoảng cải thiện thấp hơn — B | **0.06 USD** | 0.03465650 USD | 1/1 đạt ngưỡng |
| Đạt ngưỡng, khoảng cải thiện cao hơn — B | **0.04 USD** | 0.01514625 USD | 1/2 đạt ngưỡng |
| Maximize — A | **0.14 USD** | 0.10905275 USD | 4/4 tăng điểm so với LR |
| Maximize — B | **0.10 USD** | 0.07347925 USD | 2/2 tăng điểm so với LR |

Xác nhận: **6/7 target đạt**, **6/6 maximize cải thiện LR**; **13/13 trường hợp nằm trong trần** (QSAR bị API timeout sau 18 kết quả, giữ trong mẫu; không đủ dự phòng để gọi tiếp). Có **147/151 lượt train mới thành công**. Trần vận hành đã chốt; các tỷ lệ này mô tả chất lượng quan sát, không bảo đảm thành công cho mọi yêu cầu mới.

A: dữ liệu numeric không thiếu, tối đa 30 feature, lớp thiểu số ít nhất 20%. B: vẫn numeric nhưng có thiếu, nhiều hơn 30 feature hoặc lớp thiểu số dưới 20%. Khoảng cải thiện thấp/cao phân theo `(target − LR)/(1 − LR)`, với điểm chia đã khóa riêng từng profile. Không dùng nhãn nhóm để mặc định nhóm nào đắt hơn.

## Vì sao ra các số tiền này?

Trần = làm tròn lên cent của **chi phí căn cứ lớn nhất trong nhóm + 0,022548 USD dự phòng một request**. Với target, căn cứ là phí tới lần đầu đạt. Với maximize hoàn tất, căn cứ là phí lần đầu giữ 95% phần cải thiện của cả quỹ đạo. Riêng MAGIC maximize gián đoạn sau 21 kết quả: dùng toàn bộ chi phí tính vào ngân sách của phiên, gồm reservation timeout, không coi đó là quỹ đạo 24 kết quả hoàn chỉnh. Vì vậy trần maximize A bị ảnh hưởng bởi chi phí dự phòng hạ tầng; không kết luận A khó hơn B từ mức tiền này.

Dùng giá không cache để fit trần; phí usage có cache báo riêng. Một request chỉ được gửi khi còn đủ reservation trong trần phiên, giai đoạn và tổng đợt. Vì vậy có thể dừng trước khi tiêu hết tiền. Target đạt thì dừng ngay; retry/lỗi vẫn tính phí.

## Bằng chứng và cách dùng

- [Từng case, điểm, phí và quỹ đạo](../artifacts/week7/grounded_budget_final_v3/RESULTS.md).
- [Policy máy đọc được](../configs/grounded_cost_policy_v1.json) và [báo cáo 028](../reports/028-grounded-budget-ceilings.md).
- [Phép chia sáu nhóm](GROUNDED_CASE_GROUPS.md), [quy tắc chọn trần và nguồn nghiên cứu](GROUNDED_CAP_METHOD.md).
- `scripts/resolve_grounded_budget.py` nhận JSON gồm `request` và `metadata`, phân nhóm rồi trả trần. Router không tự chứng minh target khả thi; evaluator của bộ thực nghiệm kiểm tra witness riêng. Agent không nhận witness.
- Registry/prompt/model/giá thay đổi phải đo lại. Không áp cho categorical hoặc tự coi đây là trần đảm bảo thành công ngoài phạm vi pilot.

Tại mốc chốt trần 13/11/2026, tổng đợt mới: **1.89725835 USD theo usage đã biết / 1.99105275 USD bảo thủ**, còn **3.00894725 USD** trong hạn mức 5 USD. Có **3 request lỗi kết nối/timeout chưa rõ usage**, đã giữ toàn bộ reservation, không tính như miễn phí. Đây là quy đổi theo bảng giá khóa, không phải đối soát hóa đơn nhà cung cấp.

Snapshot phân nhóm giữ nguyên `cap=null` để truy vết; dùng `configs/grounded_cost_policy_v1.json` cho trần hiện hành. [Các quyết định và số liệu lịch sử](BUDGET_POLICY_HISTORY_20261105.md) giữ nguyên, không áp policy target tổng hợp cũ cho bộ case mới.

## Sau bước chọn LLM — 14/11/2026

Đã so sánh ba cấu hình trên sáu case và chọn **GPT-5 mini low**, giữ nguyên sáu trần. [Kết quả chọn model](MODEL_SELECTION.md), [cấu hình](../configs/selected_llm_v1.json). Chi mới 0,34500392 USD usage / 0,35203880 USD bảo thủ; tổng bảo thủ hiện **2,34309155 USD**, còn **2,65690845 USD** trong 5 USD đã duyệt. Ba request chưa rõ usage từ giai đoạn trước vẫn giữ đủ reservation; giai đoạn chọn model không có request mới chưa rõ usage.
