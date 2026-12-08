# Phiên bản request gọn — week7-compact-v1

**13/11/2026 — trần hiện hành đã chốt:** xem [bảng sáu trần](BUDGET_POLICY.md) và [báo cáo 028](../reports/028-grounded-budget-ceilings.md); tổng bảo thủ đợt mới 1.99105275 USD. Các số liệu phía dưới là lịch sử theo phiên bản.

**Cập nhật hiện hành 05/11:** v4 để Python tính diff cấu hình thay vì dùng API cho phép tính đó; typed plan và latest-test binding được kiểm tra trước train. Sáu phiên v4 dùng 0,28429445 USD, đạt 4/4 target và hoàn tất hai maximize. V3 từng từ chối nhầm 16 đề xuất do quy ước diff, phát sinh chi phí được giữ đầy đủ và loại khỏi chọn trần. Xem [báo cáo 027](../reports/027-protocol-repair-and-grounded-trajectories.md). Các phần compact bên dưới là lịch sử, không phải policy mới.

**Kết quả mới 05/11/2026:** runner dừng ngay khi đạt target đã được thử thật trên MAGIC: một API call, một ML experiment mới, macro-F1 0,861304 vượt target khả thi 0,795991; chi phí theo usage 0,00312575 USD. Gần 5 USD trước đây là ngân sách cả chiến dịch 62 phiên, không phải một phiên. Đây chưa phải trần chung: vẫn cần sửa reflection khởi tạo và hiệu chỉnh từng nhóm. Xem [báo cáo 025](../reports/025-grounded-runner-and-cost-control.md). Phần dưới giữ thiết kế compact lịch sử.

Triển khai ngày 23/10/2026, theo [rà soát 014](../reports/014-llm-cost-architecture-review.md). Pilot compact đã có artifact nhưng chưa hoàn tất đánh giá để đưa vào benchmark. Đây là thay đổi có phiên bản, không sửa lại artifact tuần 6.

**Cập nhật 27/10/2026:** đây là triển khai/pilot lịch sử, không phải quyết định chốt LLM. Hướng ngân sách hiện hành: [phân loại yêu cầu tối ưu cho cả phiên, căn cứ từ nghiên cứu bên ngoài](BUDGET_POLICY.md); calibration đa-model và xác nhận 20 lượt đã có số liệu trong [báo cáo 019](../reports/019-diverse-budget-calibration.md), cập nhật 27/10/2026. Pilot compact cũ không được dùng thay kết quả này.

## Thay đổi và phần giữ nguyên

`payload_version=2` bật biểu diễn mới; giá trị 1 giữ cách gửi cũ để đọc/kiểm tra lịch sử. Decision schema logic vẫn là v2 cho Agent có feedback và v3 cho ablation. Giữ tám model, miền tham số, metric, memory selection, parser/validator, các trường giả thuyết/bằng chứng/reflection/kế hoạch, ngân sách 20 ML và GPT-4o-mini snapshot.

- `src/llm/payload.py`: bảng cấu hình dùng chung tên cột; metric dùng danh sách tên và cặp chỉ số–giá trị. Không làm tròn hoặc bỏ giá trị. Memory chuẩn vẫn lưu trong `memory.json`; `decisions.jsonl` lưu đúng request đã gửi.
- Schema chia sẻ các phần giống nhau bằng `$defs`/`$ref`, sau khi áp ràng buộc evidence từng lượt. Không bỏ schema động để đổi lấy cache; ID/metric/reflection vẫn bị ràng buộc như cũ.
- System prompt bỏ mẫu JSON và các chỉ dẫn lặp, giải thích cách đọc bảng; vẫn truyền đủ miền tham số. Giữ nguyên các trường output, yêu cầu mỗi trường diễn giải ngắn gọn.
- Retry trùng chỉ rõ cấu hình bị từ chối và vị trí lịch sử khớp, tính cả registry defaults. Ablation chỉ nhận cấu hình và thông báo hợp lệ/trùng; không nhận score, outcome, lỗi train hoặc ID kết quả qua retry.
- Audit tái tạo request/schema từ lịch sử cho mọi request compact, gồm cả request bị từ chối hoặc bị ngắt. Resume giữ nguyên hợp đồng và phiên bản.

OpenAI xác nhận hỗ trợ definitions/reference trong [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs#definitions-are-supported). Schema nhỏ hơn ở JSON local không bảo đảm giảm tương ứng token được API tính phí; kết luận phải dựa vào usage thật.

## Giới hạn chi phí pilot

[configs/compact_pilot.json](../configs/compact_pilot.json) chỉ định hai phiên Breast Cancer/seed 42, có/không feedback, mỗi phiên 20 ML, không đánh giá holdout. Mỗi phiên tối đa 26 API attempt và **0,05 USD**, tổng hai trần **0,10 USD**. Đây là trần thử nghiệm bảo vệ, không phải dự toán cần tiêu hết hoặc ngân sách benchmark được chốt.

Client chỉ hỗ trợ USD guard cho `gpt-4o-mini-2024-07-18`, text, Standard tier, bắt buộc model trả về khớp. Đơn giá input 0,15/output 0,60 USD/triệu token, kiểm tra 23/10/2026; không trừ cache khi xét còn ngân sách. [Giá OpenAI](https://developers.openai.com/api/docs/pricing).

Trước mỗi attempt, hệ thống yêu cầu đủ phần còn lại cho **128.000 input token + trần output của request**. Context 128.000 đã kiểm tra tại [trang GPT-4o-mini](https://developers.openai.com/api/docs/models/gpt-4o-mini). Với output cap 2.000, khoản dự phòng mỗi lần là 0,0204 USD, thường cao hơn nhiều phí thực của request. Việc này bảo thủ và có thể dừng sớm; không dùng ước lượng tokenizer local làm bảo đảm chi phí.

Reservation được ghi trước khi dispatch. Khi nhận response có usage, ledger thay reservation bằng usage thực; nếu lỗi/mất usage/ngắt mạng không xác định được chi phí thì dừng, kể cả sau resume. Không tự retry trả phí khi usage cũ chưa rõ. Chốt này chỉ bảo vệ từng phiên của chương trình theo model/giá đã khai báo, không phải hạn mức toàn tài khoản, thuế hoặc các chương trình chạy đồng thời. Benchmark chính vẫn cần quyết định ngân sách tổng riêng.

## Chạy và tái lập

```bash
.venv/bin/python scripts/freeze_benchmark.py \
  --output-dir artifacts/week7/freeze_compact_v1 --version week7-compact-v1
.venv/bin/python scripts/run_cost_pilot.py \
  --release artifacts/week7/freeze_compact_v1/manifest.json \
  --output-dir artifacts/week7/compact_pilot_20261023
```

Nếu phiên chỉ tạm dừng theo `--pause-after`, dùng lại đúng lệnh kèm `--resume`. Phiên `budget_exhausted` là kết thúc; không tự tăng trần để chạy tiếp. Với usage không rõ, cần đối soát trước khi cân nhắc phiên mới; không xóa ledger để vượt giới hạn.

Không chạy benchmark chính bằng kết quả pilot. Không trộn phiên bản cũ/mới trong cùng ma trận. Các phép so sánh chất lượng dùng rubric tuần 6; độ dài diễn giải, số claim hoặc số model thử không tự chứng minh reasoning tốt hơn.
