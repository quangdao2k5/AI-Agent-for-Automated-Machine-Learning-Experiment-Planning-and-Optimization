# 024 — Bổ sung witness và khóa sáu nhóm case cho pilot

**Ngày:** 2026-11-05  
**Liên quan roadmap:** tuần 7 — chuẩn bị case/phân nhóm trước hiệu chỉnh ngân sách  
**Trạng thái:** hoàn thành bộ pilot có đủ sáu nhóm ở hai phía; chưa tích hợp runner mới hoặc đo lại trần USD

## Kết quả chính

Đã bổ sung **12/12 lượt ML thành công**; ba lượt trên Breast-w tạo được target cải thiện có witness. Tổng bộ hiện hành có **90/90 ML thành công, 31 target có lời giải trên 8 dataset và 33 maximize**, thuộc 11 dataset. Cả sáu nhóm hiện có case ở hiệu chỉnh và xác nhận. Bộ trước và các báo cáo cũ được giữ nguyên để truy vết.

Phân nhóm đã được sửa và khóa: bỏ miền loại `p > 0,40`; thay điểm chia 0,10 tự quy ước bằng trung vị tính từ các yêu cầu hiệu chỉnh, cân bằng theo dataset. Điểm chia A **0,40963828987535333**, B **0,24869281414083166**. Đây là ranh giới khoảng cải thiện tương đối, **không phải trần USD hoặc độ khó được chứng minh**.

Có thể dùng bộ này để chuẩn bị pilot ngân sách; chưa đủ để suy rộng một trần cho mọi bài toán. Một số nhóm chỉ có một dataset, đặc biệt hai nhóm target B xác nhận đều từ APS Failure.

## Công việc và quyết định

- Tra thêm run/pipeline công khai OpenML. Chạy SVC/KNN trên Diabetes và Extra Trees/KNN trên Breast-w; giữ cả chín kết quả không cải thiện. Loại RF10/RF500 và các cấu hình QSAR ngoài registry, không tự sửa chúng thành cấu hình khác.
- Breast-w seed 42: LR 0,964171; Extra Trees 0,972395; KNN 0,970163. Seed 137: LR 0,952089; KNN 0,952367. JSON giữ float đầy đủ. Diabetes vẫn chưa có target cải thiện từ các reference đã thử.
- Tính `p=(target−baseline)/(1−baseline)` sau khi target đã được đo. Trong mỗi profile, lấy trung vị theo dataset rồi trung vị giữa dataset hiệu chỉnh. Không dùng điểm/chi phí LLM hoặc bản ghi xác nhận để fit.
- Đổi tên nhánh thành khoảng cải thiện thấp hơn/cao hơn trong profile để không gọi chúng là dễ/khó. Profile A/B giữ quy ước 30 feature, 20% lớp thiểu số, có/không missing; chưa chứng minh đây là cách tách chi phí tối ưu. Categorical vẫn ngoài phạm vi.
- Giữ vai trò 5 dataset hiệu chỉnh / 6 xác nhận; không chuyển dataset. Request Agent không chứa cấu hình lời giải; evaluator giữ witness riêng. Mốc maximize được cập nhật bằng max(LR, mọi reference đã đo), không gọi là tối ưu toàn cục.
- Khóa file phân nhóm và thành viên case; lệnh tái tạo phải cho kết quả giống hệt. Mọi trần USD là `null`; policy lịch sử vẫn suspended. **0 API call, 0 USD chi phí API mới**.

## Đầu ra

- [Giải thích sáu nhóm, phép tính và căn cứ nghiên cứu](../docs/GROUNDED_CASE_GROUPS.md).
- [Manifest đợt bổ sung](../configs/grounded_extension_v1.json), [log 12 lượt](../artifacts/week7/grounded_extension_v1/run.log), [bằng chứng bổ sung](../artifacts/week7/grounded_extension_v1/evidence.json).
- [Cấu hình phân nhóm đã khóa](../configs/grounded_partition_v1.json), [64 case hiện hành](../configs/grounded_requests_v2.json).
- [Bảng độ phủ và 31 target có link kết quả](../artifacts/week7/grounded_partition_v1/CATALOG.md), [audit](../artifacts/week7/grounded_partition_v1/audit.json), [bằng chứng evaluator](../artifacts/week7/grounded_partition_v1/evidence.json).
- [Mã reference bổ sung](../scripts/grounded_extension.py), [phân nhóm](../scripts/grounded_groups.py), [khóa bộ case](../scripts/freeze_grounded_cases.py), [test](../tests/test_grounded_groups.py).

## Kiểm tra và bằng chứng

- `.venv/bin/python scripts/grounded_extension.py run`: 12/12 thành công; kết quả, split, source/config và runtime được kiểm tra/hash. Không chấm test.
- `.venv/bin/python scripts/freeze_grounded_cases.py`: kiểm tra hash nguồn/kết quả, tính lại macro-F1 từ confusion matrix, kiểm tra baseline/witness, vai trò và split; xuất 31 target + 33 maximize. Chạy lại tái tạo đúng các file đã khóa.
- `.venv/bin/python -m unittest tests.test_grounded_groups tests.test_grounded_suite tests.test_attainable_targets -v`: **21 test đạt**. Có kiểm tra không fit trên validation, không dùng cost/kết quả LLM làm input, không để số request của một dataset chi phối số phiếu, nhận `p > 0,40` và kiểm tra đủ sáu tuyến thực tế. [Log](../artifacts/week7/grounded_partition_v1/tests.log).
- SVC source dùng `probability=False`; sklearn 1.9.1 ghi default là `deprecated` nhưng nội bộ đặt effective probability False. Đã kiểm tra mã cài đặt, giữ hash và test dự đoán/decision score tương đương. Các tham số khác vẫn so đầy đủ, không nới registry.
- Căn cứ nghiên cứu: [COCO](https://numbbo.github.io/coco-doc/perf-assessment/) cho cách đánh giá fixed-target/fixed-budget; [Auto-sklearn 2.0](https://jmlr.org/papers/v23/21-0992.html) cho hướng dùng metadata chọn chính sách. Sáu nhóm và quy tắc trung vị là thiết kế của project, không gán cho các paper này.
- [Kiểm tra toàn vẹn cuối ngày 05/11](../artifacts/week7/grounded_partition_v1/integrity_check.json): các contract phép đo, nguồn lịch sử và bằng chứng Spambase không đổi; archive phân nhóm khớp; liên kết nội bộ trong 10 file Markdown hợp lệ; trần mới vẫn chưa được gán.

## Hạn chế và việc chưa làm

- Đây là phân tầng khám phá từ reference, chưa phải mô hình dự báo chi phí. Phương pháp được chọn sau khi đã xem reference CV; chỉ phép fit ranh giới dùng hiệu chỉnh. Chưa có kết quả Agent trên bộ mới.
- Bốn dataset có target ở hiệu chỉnh quyết định hai điểm chia, hai dataset mỗi profile; ranh giới có thể nhạy với bộ dữ liệu. Nhiều seed không thay cho nhiều dataset. `all_groups_have_two_datasets_both_roles=false` được giữ trong audit, không giấu bằng cách đếm seed.
- Target Breast-w seed 137 chỉ hơn LR khoảng 0,000278; đó là ngưỡng đạt được trên CV cố định, không phải bằng chứng cải thiện có ý nghĩa thống kê hoặc tổng quát hóa.
- Feature mới vẫn numeric. Sonar/Heart Statlog chỉ được khảo sát nguồn, không được tính vào các lượt chạy hoặc số dataset. Không chấm heldout test; không thay bản runner đóng băng.
- Chưa chạy hiệu chỉnh chi phí, chưa gán trần, chưa benchmark. Hạn mức 5 USD của đợt đã duyệt vẫn được giữ.

## Bước tiếp theo

1. Tích hợp case/metadata/group đã khóa vào phiên bản runner mới; kiểm tra schema đầu vào, dừng theo target, resume và audit mà không gửi witness cho Agent.
2. Hiệu chỉnh trên phía calibration theo giai đoạn trong hạn mức được duyệt; chọn trần từ chất lượng và usage thực đo.
3. Áp nguyên model/prompt/trần lên phía validation; báo cả tỷ lệ đạt, reasoning và số dataset. Nếu cần kết luận rộng hơn pilot, bổ sung dataset độc lập bằng phiên bản nghiên cứu mới.
