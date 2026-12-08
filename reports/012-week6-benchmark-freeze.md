# 012 — Hoàn thiện và đóng băng hệ thống tuần 6

**Ngày:** 16/10/2026  
**Liên quan roadmap:** tuần 6  
**Trạng thái:** hoàn thành phạm vi tuần 6; chưa chạy benchmark chính tuần 7.

## Kết quả chính

Hệ thống có đủ **năm phương pháp**, chạy qua cùng runner và có thể tiếp tục phiên: Random Search, Optuna TPE, baseline theo luật, LLM có feedback và LLM không feedback. Đã bổ sung bước chọn cấu hình bằng CV → refit development → đánh giá test → lưu model; đóng băng bản mã và giao thức để dùng cho benchmark.

**196 test đạt. Pilot thật trên Breast Cancer: 30/30 experiment ML và 5/5 lần refit/test thành công.** Năm phiên dừng ở lượt 3 rồi tiếp tục đến lượt 6, các kết quả trước khi dừng giữ nguyên từng byte.

## Công việc và quyết định

### Hai phương pháp mới

- **Baseline theo luật:** dựa vào gap train/CV, chênh lệch recall hai lớp, lỗi và đình trệ để điều chỉnh regularization, class weight hoặc khám phá family mới. Có fallback lấy mẫu với seed cố định; mọi cấu hình vẫn qua registry/validator. [Mã nguồn](../src/proposers/rule_based.py), [các luật đã chốt](../docs/WEEK6_DESIGN.md).
- **LLM không feedback:** giữ cùng model/API settings, action space và budget; chỉ đưa thống kê development, cấu hình đã thử và số lượt vào request. Tách prompt/schema và làm sạch retry; không gửi điểm, trạng thái ML, incumbent hoặc outcome. Đây là ablation quyền truy cập kết quả, không phải chỉ bỏ một trường điểm khỏi prompt cũ. [Mã nguồn](../src/proposers/no_feedback.py).

### Vận hành và đóng băng

- Ba baseline cục bộ dùng journal JSON và replay propose/reject/observe để khôi phục RNG/Optuna, bao gồm lượt hết retry. Hai biến thể LLM dùng checkpoint/audit. Có khóa thư mục, chống chạy trùng và không reset số lượt khi resume.
- Final evaluator chỉ chọn theo CV, hòa điểm lấy lượt sớm. Refit trên development, test riêng, lưu `model.joblib` và checksum. Lỗi refit không được xử lý bằng cách chọn model khác theo test; kết quả final đã lưu được dùng lại.
- Chốt 8 model và preprocessing hiện có, không thêm feature selection. Ma trận chính là 3 dataset × 3 seed × 5 phương pháp × 20 lượt; timeout ML/refit đều 120 giây.
- Chốt `gpt-4o-mini-2024-07-18`, temperature 0,3, output tối đa 2.000 token; kiểm tra model API trả về. Giới hạn 60 HTTP attempts/phiên và ngưỡng dừng 500.000 token đã quan sát; ngưỡng token có thể vượt bởi response cuối. Khi chạm hạn mức, kết thúc phiên và giữ incumbent thay vì xóa phiên khỏi thống kê.
- [Rubric](../docs/REASONING_RUBRIC.md) tách tính hợp lệ/độ đúng số liệu khỏi chất lượng giả thuyết, hành động và cập nhật kế hoạch. Trường reflection được schema cung cấp sẵn không được tính là bằng chứng LLM tự suy luận đúng.
- Repo chưa có commit nên lưu phiên bản bằng archive và manifest SHA-256, bao gồm source, scripts, tests, config, dependency lock và giao thức. Script benchmark từ chối chạy nếu nội dung/runtime khác bản đóng băng; không bỏ yêu cầu quản lý phiên bản.

## Đầu ra

- [Báo cáo tuần 6 để gửi giảng viên](weekly/WEEK_06.md).
- [Thiết kế và lệnh chạy](../docs/WEEK6_DESIGN.md), [giao thức](../docs/EVALUATION_PROTOCOL.md), [cấu hình benchmark](../configs/benchmark.json).
- [Bộ chạy ma trận](../scripts/run_benchmark.py), [journal replay](../src/proposers/replay.py), [refit/test](../src/final_evaluation.py), [đóng băng](../scripts/freeze_benchmark.py).
- [Manifest bản đóng băng](../artifacts/week6/freeze_v1/manifest.json), [archive mã nguồn](../artifacts/week6/freeze_v1/source.tar.gz).
- [Kết quả tổng hợp JSON](../artifacts/week6/pilot_v1/summary.json), [CSV](../artifacts/week6/pilot_v1/summary.csv), [kiểm chứng pilot](../artifacts/week6/verification.json).

## Kiểm tra và bằng chứng

Lệnh `.venv/bin/python -m unittest discover -s tests -v`: **196 test đạt**, gồm 19 test tuần 6; [log đầy đủ](../artifacts/week6/tests.log), [test mới](../tests/test_week6.py). Có kiểm tra phản thực chống lộ feedback, replay với rejection/lượt hết retry, chuỗi TPE sau startup, giới hạn API, chọn incumbent khi hòa điểm, ranh giới dev/test, timeout refit, idempotence và checksum bản phát hành.

Pilot sử dụng API thật cho hai biến thể LLM và fit ML thật cho cả năm phương pháp. [Snapshot lúc dừng](../artifacts/week6/paused_snapshot.json) đối chiếu với prefix sau resume xác nhận 15 kết quả đầu không bị sửa. Hash dữ liệu, folds, registry, source, budget và timeout khớp giữa cả năm phiên. Chạy lại lệnh resume sau khi hoàn tất giữ nguyên log kết quả/API, final metrics và model, không chạy lại các bước đã commit.

| Phương pháp | ML thành công | Best CV macro-F1 | Test macro-F1 | Token API đã ghi |
| --- | ---: | ---: | ---: | ---: |
| Random Search | 6/6 | 0,973763 | 1,000000 | 0 |
| Optuna TPE | 6/6 | 0,973763 | 1,000000 | 0 |
| Theo luật | 6/6 | 0,973763 | 1,000000 | 0 |
| LLM có feedback | 6/6 | 0,973763 | 1,000000 | 46.479 |
| LLM không feedback | 6/6 | 0,973763 | 1,000000 | 14.445 |

LLM có feedback nhận 7 response cho 5 quyết định được thực thi: hai đề xuất trùng bị từ chối trước khi fit; 13 claim số liệu của quyết định được chấp nhận qua audit. Ablation nhận 5 response; audit kiểm tra đầu vào/schema của mọi request không chứa feedback ngoài allowlist.

Cả năm cùng chọn **LR khởi tạo**, nên cùng test score; không coi đây là bằng chứng các phương pháp có chất lượng tìm kiếm ngang nhau. Tổng **60.924 token**, chi phí ước lượng phần response biết usage **0,0094617 USD** theo đơn giá Standard đã chốt trong config. Đây không phải hóa đơn đầy đủ: lần đầu có lỗi kết nối sandbox, log vẫn giữ các attempts không có usage. Nguồn snapshot/giá được dẫn trong [thiết kế tuần 6](../docs/WEEK6_DESIGN.md).

## Hạn chế và việc chưa làm

- Pilot chỉ có một dataset/seed và sáu lượt, nhằm kiểm tra tích hợp; chưa thể kết luận hiệu quả reasoning hoặc ưu thế trước baseline. Tuần này chưa đánh giá test của Adult, Credit Default hoặc Spambase.
- Bản không feedback cần schema khác để không ép viện dẫn kết quả không được cung cấp; khi phân tích phải nêu rõ khác biệt này. Rubric chấm thủ công có chủ quan và chưa có đo độ đồng thuận nhiều người chấm.
- Hard kill có thể làm chạy lại một fit chưa commit; request chưa lưu response có usage không biết. Giới hạn token là ngưỡng dừng trên số liệu đã nhận, không phải trần hóa đơn cứng.
- Model/số token cố định giúp kiểm soát thực nghiệm nhưng không bảo đảm API sinh văn bản giống hệt. Thay code/prompt/settings sau feedback cần bản phát hành và phiên kết quả mới.

## Bước tiếp theo

Tuần 7 dùng bản đóng băng để chạy ma trận chính; lưu cả run lỗi/gián đoạn và tiếp tục đúng phiên. Tuần 8 phân tích best-so-far tại mốc 5/10/20, test score, chi phí và chuỗi quyết định theo rubric đã chốt. Không chỉnh luật/prompt vì thấy kết quả benchmark thấp.
