# 023 — Mở rộng bộ bài toán có lời giải thực đo

**Ngày:** 2026-11-04  
**Liên quan roadmap:** tuần 7 — xác minh target trước hiệu chỉnh ngân sách và benchmark  
**Trạng thái:** hoàn thành nguồn, phép đo và xuất request trên 11 dataset; chưa đủ độ phủ sáu nhóm, chưa chạy Agent/hiệu chỉnh lại ngân sách

## Kết quả chính

Đã chạy thành công **78/78 experiment ML**, gồm 33 LR khởi tạo và 45 cấu hình tham chiếu × seed. Từ đó tạo **28 yêu cầu đạt ngưỡng trên 7 dataset**, mỗi ngưỡng bằng kết quả thực đo của cấu hình nằm trong action space. Thêm **33 yêu cầu maximize** có mốc tốt nhất đã biết để đánh giá, không coi mốc đó là tối ưu toàn cục.

Ví dụ seed 42, cùng macro-F1 CV và split: Phoneme tăng từ LR **0,683973** lên RF **0,879555**; MAGIC từ **0,756448** lên **0,858100**; APS Failure từ **0,851810** lên **0,891890**. Đây là kết quả chạy cấu hình tham chiếu, chưa phải thành tích Agent.

Giữ cả kết quả không cải thiện: 17/45 witness chưa hơn LR, không sinh target cải thiện từ chúng. Trong đó Diabetes, Breast-w, KC2 và QSAR chưa có target hợp lệ từ các reference đã thử. Banknote chỉ cải thiện ở seed 2026. Không tự nâng/hạ ngưỡng để đủ số case.

**Kết luận thực dụng:** đã có bằng chứng tồn tại lời giải cho 28 ngưỡng, giải quyết yêu cầu không thử Agent trên điểm tự đặt. Chưa thể dùng ngay bộ phân nhóm cũ: 12 target khả thi nằm ngoài miền pressure của nó, và các nhóm cải thiện nhỏ còn thiếu dữ liệu. Cần sửa/bổ sung phần này trước khi đo ngân sách; không dùng kết quả cũ để nói Agent phải được cấp thêm tiền.

## Công việc và quyết định

- Lưu manifest 11 dataset với vai trò dự kiến 5 hiệu chỉnh / 6 xác nhận trước đo local; chạy ba seed 42, 137, 2026. Không gộp Spambase của báo cáo 022 vào số liệu đợt mới.
- Lấy cấu hình từ 15 run OpenML có nguồn, pipeline, tham số và dataset ID kiểm chứng được. Tham khảo phương pháp benchmark từ [Bischl và cộng sự, NeurIPS 2021](https://arxiv.org/abs/1708.03731). Các run cụ thể là đóng góp cộng đồng OpenML, không tự gọi là kết quả paper phản biện.
- Chạy lại trong giao thức project: development CV ba fold, test riêng không chấm, giữ group dòng trùng feature. Không lấy accuracy/folds gốc làm target macro-F1 của project.
- Viết adapter offline riêng; kiểm tra toàn bộ pipeline và tham số với registry. Giữ tám model Agent, giữ nguyên `src` và các nguồn đã đóng băng. Các witness chọn được lần này thuộc DT/RF.
- Lưu request không chứa cấu hình lời giải; evaluator giữ riêng nguồn/config/score/checksum. Maximize so với max(LR, các witness), ghi rõ nếu LR khởi tạo đã đạt mốc.
- Đo độ phủ theo classifier cũ chỉ để phát hiện thiếu sót. Không phát hành policy mới hay kích hoạt lại policy đang suspended. Đợt này **0 API call, 0 USD chi phí API mới**.

## Đầu ra

- [Tổng hợp dễ đọc: dataset, nguồn, điểm và giới hạn](../docs/GROUNDED_TASK_SUITE.md).
- [Manifest trước phép đo](../configs/grounded_suite_v1.json) và [61 request](../configs/grounded_requests_v1.json).
- [Bảng chi tiết 45 witness, link tới từng kết quả thô và độ phủ](../artifacts/week7/grounded_suite_v1/CATALOG.md).
- [Bằng chứng riêng cho evaluator](../artifacts/week7/grounded_suite_v1/evidence.json), [contract](../artifacts/week7/grounded_suite_v1/contract.json), [log 78 lượt](../artifacts/week7/grounded_suite_v1/run.log), [audit](../artifacts/week7/grounded_suite_v1/audit.json).
- [Mã đo/verify](../scripts/grounded_suite.py), [mã audit/export bảng](../scripts/report_grounded_suite.py), [test](../tests/test_grounded_suite.py).

## Kiểm tra và bằng chứng

1. `.venv/bin/python scripts/grounded_suite.py run`: hoàn tất 78/78 lượt thành công, xuất 28 target và 33 maximize. Các threshold giữ float đầy đủ; số làm tròn chỉ dùng trình bày.
2. `.venv/bin/python scripts/report_grounded_suite.py`: kiểm tra đủ ma trận, hash contract/kết quả, request khớp dataset/seed/role/metric/baseline/witness; không có cấu hình lời giải trong request. Kết quả 11 dataset, 7 dataset có target, chưa đủ sáu nhóm ở cả hai phía.
3. `.venv/bin/python -m unittest tests.test_grounded_suite tests.test_attainable_targets -v`: **14 test đạt**, gồm checksum, pipeline khác/thiếu bước, tham số ngoài registry, đổi dataset/seed/target và rò cấu hình lời giải. [Log](../artifacts/week7/grounded_suite_v1/tests.log).
4. Phép tổng hợp đối chiếu macro-F1 với confusion matrix và số mẫu từng fold, tái tạo split và so với split đã lưu. Kiểm tra nguồn ARFF bằng MD5 OpenML; pin nguồn/code/config/kết quả bằng SHA-256. Source archive giữ bản mã của phép đo.
5. [Kiểm tra toàn vẹn cuối](../artifacts/week7/grounded_suite_v1/integrity_check.json): 36 file nguồn của đợt policy cũ giữ nguyên hash; certificate nguồn/kết quả Spambase không đổi; 34 file source archive khớp contract; không có link nội bộ hỏng trong chín file Markdown được kiểm tra.

## Hạn chế và việc chưa làm

- Chỉ có numeric binary tabular; chưa có categorical. Madelon là benchmark tổng hợp công khai; MAGIC là mô phỏng Monte Carlo. APS dùng bản OpenML gộp train/test gốc rồi chia lại, không tuyên bố so với test chính thức của challenge.
- Các seed/cấu hình cùng dataset không là bài toán độc lập. Bộ chọn theo khả năng tìm reference tương thích và đa dạng miền, không phải mẫu ngẫu nhiên đại diện. Chưa chứng minh hiệu quả hoặc chi phí LLM trên bộ này.
- Phân nhóm cũ còn trống `target_modest__structured` ở cả hai phía và `target_modest__numeric` ở hiệu chỉnh. Có 9 target hiệu chỉnh + 3 target xác nhận vượt pressure 0,40. Một số nhóm có đúng một dataset mỗi phía.
- Vai trò xác nhận là dự kiến cho Agent/ngân sách; reference CV đã được xem để tạo task. Không dùng các điểm này để chỉnh prompt hoặc chọn trần. Chưa tích hợp dataset mới vào runner Agent đóng băng.
- Trần lịch sử vẫn tạm ngừng áp dụng cho task mới. Chưa chi thêm từ hạn mức 5 USD đã duyệt.

## Bước tiếp theo

1. Bổ sung reference/case vào phần độ phủ còn thiếu và rà lại miền classifier dựa trên target thực. Không tự bịa thêm điểm hoặc coi pressure là bằng chứng chi phí cao.
2. Khóa bộ hiệu chỉnh/xác nhận, schema request và cách phân nhóm; tích hợp loader vào phiên bản chạy mới, giữ bản lịch sử.
3. Đo lại Agent và ngân sách theo giai đoạn trong giới hạn được duyệt; sau khi xác nhận trần mới tiến hành benchmark.
