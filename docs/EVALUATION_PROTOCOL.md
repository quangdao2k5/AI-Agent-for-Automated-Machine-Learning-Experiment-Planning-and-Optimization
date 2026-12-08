# Giao thức đánh giá — bản hiện hành

**Kết quả hiện hành 15/11/2026:** đã hoàn tất 45 đánh giá test, phân tích 64 mẫu reasoning; tổng chi phí bảo thủ cả đợt 3,59981980/5 USD. [Bản trình bày](MAIN_BENCHMARK_RESULTS.md), [báo cáo 030](../reports/030-main-benchmark-results.md). TPE chính dùng bản sửa đồng nhất trước test theo [amendment 02](MAIN_BENCHMARK_AMENDMENT_02.md). Các trạng thái có ngày cũ bên dưới được giữ để truy vết.

**Cập nhật 14/11/2026:** benchmark chính hiện hành dùng [main-benchmark-v1](MAIN_BENCHMARK_PROTOCOL.md): KC2/Blood Transfusion/QSAR × ba seed × năm phương pháp, tối đa 24 kết quả/phiên; GPT-5 mini low và trần USD đã khóa. Ma trận Adult/Credit/Spambase và ngưỡng 500.000 token bên dưới là giao thức tuần 6 lưu để truy vết, không được dùng để gọi API cho benchmark mới. Phải đọc bản hiện hành trước khi chạy.

**Bổ sung 03/11/2026 cho benchmark đạt ngưỡng:** trước khi chạy Agent, target phải có cấu hình hợp lệ đã đạt trên đúng dataset, split và macro-F1. Điểm accuracy/F1 của nguồn ngoài không chuyển thẳng thành target. Kết quả đo lại là chứng cứ trên CV cố định, không phải cam kết trên test hay tối ưu toàn cục. [Quy trình và kết quả](ATTAINABLE_TARGETS.md). Quy tắc này chưa được tích hợp vào runner benchmark đóng băng tuần 6; bộ xuất request mới có gate riêng. Các target/cap pilot tổng hợp cũ không được dùng cho benchmark mới.

**Phiên bản:** week6-v1 (16/10/2026). Giữ metric, folds, budget và search space; bổ sung đầy đủ năm phương pháp, khôi phục phiên, giới hạn API và đánh giá test cuối. Bản phát hành chỉ được nghiệm thu sau kiểm thử/pilot phát triển. Chi tiết thực thi: [thiết kế tuần 6](WEEK6_DESIGN.md), [rubric](REASONING_RUBRIC.md). Lịch sử: [rà soát trước tuần 6](../reports/011-pre-week6-review.md).

## 1. Dữ liệu và chia tập

- Phát triển: Breast Cancer. Đánh giá chính: Adult, Credit Default, Spambase.
- Dữ liệu gốc và prepared có SHA-256 trong [manifest kiểm tra](../artifacts/week1/data_audit.json). Dùng toàn bộ mẫu hiện có, chưa lấy mẫu giảm kích thước.
- Loại ID khỏi feature, chuẩn hóa nhãn thành 0/1 và token thiếu theo nguồn; không fit imputation/encoding/scaling trên toàn bộ dữ liệu.
- Adult gộp hai file gốc để tạo split riêng; đây không phải giao thức split gốc để so trực tiếp với số liệu công bố khác.
- Giữ toàn bộ các dòng, kể cả các dòng có feature giống nhau. Chúng có thể là các quan sát khác nhau, nên không tự xóa hoặc đổi nhãn.
- Tạo group bằng toàn bộ feature sau chuẩn hóa cố định, không dùng target. Các dòng có X giống hệt nhau ở chung một group, kể cả khi nhãn khác nhau.
- Với mỗi seed `42`, `137`, `2026`: dùng `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)` và lấy fold đầu làm test xấp xỉ 20%. Không chọn fold dựa trên hiệu năng.
- Phần khoảng 80% còn lại dùng 3-fold `StratifiedGroupKFold` với cùng seed. Mọi phương pháp dùng cùng chỉ số mẫu/fold.
- Group này chỉ xử lý trùng feature; không chứng minh dữ liệu hoàn toàn độc lập theo người/hộ gia đình/nguồn email. Hiện không có khóa nhóm đầy đủ cho các phụ thuộc tiềm ẩn; ghi đây là hạn chế.

Quy tắc group thay thế cách chia phân tầng thông thường trong đề xuất ban đầu vì đã phát hiện X trùng. [StratifiedGroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html) hỗ trợ group không giao nhau nhưng không bảo đảm tỷ lệ lớp/số mẫu chính xác tuyệt đối. Các kiểm tra khả thi đã ghi ở [smoke_results.json](../artifacts/week1/smoke_results.json).

## 2. Model và preprocessing

Danh mục máy đọc được nằm ở [experiment_space.json](../configs/experiment_space.json), diễn giải ở [AGENT_DESIGN.md](AGENT_DESIGN.md).

- Tám model được mở cho mọi bộ đề xuất.
- Numeric imputation mean/median; numeric scaling none/standard/robust.
- Categorical imputation most-frequent; one-hot với unknown category được bỏ qua. Output dense để cùng hỗ trợ HistGradientBoosting và GaussianNB.
- Adult: tám cột phân loại theo manifest. Credit Default: SEX, EDUCATION, MARRIAGE là categorical; trạng thái thanh toán được giữ dạng số có thứ tự trong phiên bản đầu. Giữ các mã 0/5/6 quan sát được, không tự gán lại theo nhãn.
- Model chỉ nhận class weighting nếu registry có hỗ trợ. `random_state` và số luồng thuộc hệ thống: CV/model `n_jobs=1`, BLAS/OpenMP trong runner giới hạn một luồng bằng threadpoolctl.
- Param thiếu được bổ sung theo registry defaults trước khi thực thi và chống trùng. Kiểm tra cả kiểu dữ liệu, không tự ép chuỗi/bool sang số.
- Preprocessing fit bên trong train fold. HistGradientBoosting tắt early stopping trong bản đầu, để không phát sinh một lần chia nội bộ không kiểm soát.
- Numeric imputation/scale không tác động lên các cột one-hot.

## 3. Phương pháp đối chứng và ngân sách

| Phương pháp | Thiết lập ban đầu |
| --- | --- |
| Random Search | Chọn đều model trong 8 model; chọn categorical đều trong choices, số thực lấy theo thang log khi được khai báo |
| Optuna TPE | Cùng không gian điều kiện; `TPESampler(n_startup_trials=5)`, không pruning; phiên bản khóa trong uv.lock |
| Agent theo luật | Luật cố định cho gap > 0,05, lệch recall > 0,15 và đình trệ 3 lượt; thứ tự/chi tiết trong WEEK6_DESIGN, không chỉnh theo benchmark |
| LLM Agent | Nhận thống kê, action space, history, metrics/chẩn đoán, ngân sách; trả một experiment và kế hoạch có điều kiện |
| LLM không feedback | Cùng LLM và action space; nhận thống kê ban đầu, cấu hình đã thử và budget; không nhận điểm/lỗi chẩn đoán của các experiment trước |

- Chốt 20 lượt/mỗi dataset/phương pháp/seed, đọc mốc 5/10/20 từ cùng phiên. Pilot tích hợp dùng 6 lượt trên Breast Cancer.
- Lượt đầu là Logistic Regression C=1, median imputation, standard scaling, class weight none cho mọi phương pháp; tính trong 20 lượt. Với TPE đây là một startup trial; ablation không được xem kết quả lượt đầu.
- Optuna dùng enqueue/ask/tell để trial đầu có đủ params/distributions. Chỉ trial thành công được tell điểm đo; lỗi/timeout/đề xuất bị từ chối đóng ở trạng thái FAIL, không gán điểm 0. Năm startup trials là năm trial hoàn tất thành công; nếu có lỗi, TPE có thể bắt đầu muộn hơn lượt 6.
- Không ép thử hết mọi model trước khi tuning. Tám lựa chọn không có nghĩa 20 lượt đủ tìm được optimum.
- Một experiment gồm một cấu hình và ba fold, không phải một fold riêng.
- Mỗi lượt đề xuất tối đa ba lần (đề xuất đầu và hai lần sửa) nếu sai schema hoặc trùng cấu hình trong cùng phiên. Áp dụng cùng quy tắc chấp nhận cấu hình cho mọi phương pháp.
- Hết số lần sửa vẫn không hợp lệ: lượt đó thất bại, không fit; ghi chi phí và giữ incumbent. Experiment đã chạy nhưng lỗi/timeout cũng tiêu tốn một lượt.
- Trước khi có cấu hình thành công, best-so-far là null và báo cáo run chưa có nghiệm; không dùng lỗi như một điểm macro-F1 đo thực tế.
- Lỗi hạ tầng toàn cục như mất mạng kéo dài: lưu trạng thái, đánh dấu phiên gián đoạn, tiếp tục cùng phiên; không chọn chạy lại riêng những run có điểm thấp.
- Timeout mỗi experiment giữ ở 120 giây theo quyết định pilot tuần 3; áp dụng thống nhất. Worker process dùng spawn, deadline tính từ lúc khởi tạo worker qua fit, scoring và confusion matrix; hết hạn terminate/kill và join. Thời gian trả về có thể vượt hạn một chút do dọn worker. `timeout=0` chỉ để debug, không dùng trong benchmark.
- `elapsed_seconds` gồm overhead worker; `execution_seconds` là thời gian pipeline/CV/metrics bên trong worker khi hoàn tất, không phải riêng fit. `proposal_seconds` và `proposal_attempts` ghi chi phí/lỗi đề xuất; `turn_elapsed_seconds` đo đến khi runner trả về, `session.json.wall_seconds` gồm cả lưu log/feedback.
- Mỗi session có manifest (hash dữ liệu, split, registry, mã nguồn src, phiên bản dependency). Script benchmark dùng thư mục ma trận riêng thay run_id; không nối hai phiên khác hợp đồng. Hai biến thể LLM khôi phục audit/checkpoint; Random Search/Optuna/rule-based trong benchmark dùng journal replay để phục hồi trạng thái, không reset RNG/retry. Các script baseline cũ không tự bật wrapper này.
- Model/API settings và đơn giá ước lượng cố định trong `configs/benchmark.json`. Mỗi phiên LLM có 60 HTTP attempts tối đa và ngưỡng dừng 500.000 token đã quan sát; giới hạn token có thể vượt bởi response cuối. Chạm hạn mức thì kết thúc `budget_exhausted`, giữ incumbent/carry-forward ở mốc còn lại, công khai số lượt đã chạy. Chi phí thiếu usage được đánh dấu, không coi là hóa đơn đầy đủ.
- Quy mô dự kiến: 3 dataset × 3 seed × 5 phương pháp × 20 lượt = 900 lượt; tối đa khoảng 2.700 fit CV nếu mọi lượt đều được chạy, chưa gồm refit cuối.

## 4. Chỉ số và lựa chọn cuối

- Objective: trung bình macro-F1 validation trên ba fold. Balanced accuracy, điểm train, độ dao động fold và confusion matrix là chỉ số phụ/chẩn đoán.
- Incumbent là cấu hình có objective cao nhất; nếu bằng nhau giữ cấu hình được đánh giá trước để không dùng test hoặc thay đổi tiêu chí sau đó.
- Sau khi kết thúc search, `final_evaluation` fit lại cấu hình đã chọn trên phần phát triển, đánh giá test riêng từng run và lưu model. Timeout refit/test 120 giây; nếu lỗi không chọn model khác bằng test. Kết quả đã commit được dùng lại khi tiếp tục ma trận. Đến hết tuần 5 chưa có bước này; triển khai từ tuần 6.
- Báo cáo best-so-far theo lượt và thời gian; phân biệt thời gian fit, ra quyết định, tổng thời gian, token/API cost, lỗi và retry.
- Báo cáo từng dataset và từng seed cùng trung bình/độ lệch chuẩn; ba lần lặp là quy mô project nhỏ, không đủ khẳng định ưu thế phổ quát.
- Phân tích ca theo căn cứ thực tế, giả thuyết trước khi chạy và phản ứng sau kết quả. Chấm theo [rubric week6-v1](REASONING_RUBRIC.md), tách kiểm tra số liệu/schema khỏi chất lượng lập luận.

## 5. Giữ tách biệt phát triển và đánh giá

Tuần 1 chỉ train trên Breast Cancer. Tuần 2–3 đã chạy thử và xem performance CV trên Adult (báo cáo 005–006), có dùng thời gian chạy để chọn timeout. Adult vì thế là benchmark đã được khảo sát; không mô tả như bộ đánh giá hoàn toàn chưa tiếp xúc. Giữ dataset, ghi rõ giới hạn này khi phân tích, không tiếp tục dùng Adult để chỉnh prompt. Credit Default và Spambase chưa được dùng để tuning trong phạm vi review này.

Summary đưa vào Agent tính trên phần development của đúng seed. Loader có thể đọc snapshot để xác minh/chia tập, nhưng test không đi vào runner, thống kê gửi Agent hay lịch sử search. Cache split gắn checksum/protocol/phiên bản sklearn và được kiểm tra lại chỉ số, group isolation, coverage và nhãn trước khi dùng.

Không gửi test cho Agent; không dùng điểm test để chọn model, hyperparameter, prompt hoặc LLM. Không bỏ dataset vì Agent thua. Lưu code/config/seed/phiên bản và log phản hồi LLM; seed không bảo đảm API sinh phản hồi giống hệt.

### Điều kiện cần kiểm chứng trước benchmark tuần 6

- **Ablation không feedback:** cần bộ dựng observation và schema riêng. Không gửi điểm, trạng thái fit/lỗi/timeout, best ID, thứ tự xếp hạng, `latest_review`, outcome của giả thuyết cũ hoặc catalogue metric qua bất kỳ message/schema nào. Chỉ giữ metadata dữ liệu, budget và cấu hình đã thử; phản hồi sai định dạng/trùng cấu hình được phép nếu không chứa kết quả ML. Viết test dùng giá trị đánh dấu để phát hiện feedback lọt qua message, schema và retry. Không thể chỉ xóa điểm trong một đoạn prompt rồi dùng nguyên memory tuần 5.
- **Đánh giá reasoning:** tách độ hợp lệ/schema và độ đúng của claim số liệu khỏi chất lượng lập luận. `reflection.result_vs_incumbent` và ID lượt cuối đã bị schema ràng buộc theo kết quả hệ thống tính; tỷ lệ điền đúng không phải bằng chứng LLM tự suy luận đúng. Rubric phải xét giả thuyết có hợp lý, cấu hình có thực hiện đúng ý định và kế hoạch có thay đổi theo feedback, kể cả khi kết quả trái kỳ vọng. Chốt cách chọn ca và tiêu chí chấm trước khi xem benchmark; ghi hạn chế nếu chỉ một người chấm.
- **Tái lập và chi phí:** lưu phiên bản archive/checksum của mã, scripts, config, dependency lock, giao thức/rubric và model snapshot cụ thể trước khi chạy; ghi model thực tế API trả về. Có thể bổ sung Git commit tham chiếu. Kiểm thử giới hạn gọi API/token, quy trình chọn incumbent/refit/test và phục hồi từng phương pháp trên Breast Cancer trước đợt chính.

Các mục trên là tiêu chí nghiệm thu tuần 6; bằng chứng kiểm thử và pilot được lưu riêng trong báo cáo tuần 6. Không dùng riêng tài liệu này làm bằng chứng triển khai thành công.

## 6. Lịch sử điều chỉnh

29/09/2026: sửa vòng đời Optuna, timeout, quản lý phiên và ranh giới dữ liệu; [báo cáo 007](../reports/007-week2-week3-code-review.md). Pilot cũ của báo cáo 006 giữ làm lịch sử, không dùng thay kết quả baseline đã sửa.

16/10/2026: siết đối chiếu audit/resume và làm rõ tiêu chí ablation/reasoning; không đổi metric, model hoặc chia tập. Giữ nguyên artifact của các pilot trước sửa; [báo cáo 011](../reports/011-pre-week6-review.md).

16/10/2026, tuần 6: cố định luật, ablation, hạn mức API, refit/test, rubric và phiên bản archive SHA-256. Dùng archive để lưu chính xác phiên bản mã khi repo chưa có commit; không bỏ yêu cầu đóng băng/tái lập.
