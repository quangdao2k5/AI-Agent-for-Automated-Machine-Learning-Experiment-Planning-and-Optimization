# Giao thức bổ sung benchmark chọn LLM — v4

Khóa ngày 28/11/2026, trước API đối chứng. Đây là chọn model trên development, không phải kiểm chứng độc lập cuối cùng.

## Ma trận chung

- Dùng toàn bộ 24 dataset–seed của tập hiệu chỉnh: 8 dataset × 3 seed (42, 137, 2026). Không chọn case theo thắng/thua đã quan sát của GPT-5 mini.
- GPT-5 mini low: dùng lại các chuỗi v7 đã hoàn tất; GPT-4.1 mini và GPT-5.4 nano low: thu thập 24 chuỗi mỗi model. Ba snapshot giữ nguyên theo contract.
- Cùng Agent v7/nhánh repair, registry, baseline, 9-fold, tối đa 24 lượt ML gồm LR; tối đa 46 request. Output 4.000 token, nhánh repair 2.000; không đổi prompt riêng theo model.
- 39 target có witness và 24 yêu cầu Maximize; nhiều mục tiêu dùng chung quỹ đạo nên không được coi là 63 phiên độc lập.

## Dừng và ngân sách

- Sáu trần USD/phiên: Target thấp/cao A 0,011/0,051; thấp/cao B 0,012/0,027; Maximize A/B 0,036/0,066.
- Mỗi mục tiêu đóng vĩnh viễn tại lần đầu đạt target hoặc lần đầu không đủ tiền cho request tiếp theo. Không lấy kết quả sau điểm đó; request lỗi vẫn tính tiền.
- Một lời gọi có thể phục vụ các mục tiêu còn mở. Chỉ gọi nếu ít nhất một mục tiêu còn tiền; không cộng các trần để mở rộng một chuỗi. Khi tất cả mục tiêu đóng thì dừng.
- Maximize được chấm bằng phần cải thiện trong trần, không cần chạy vượt trần để biết best của 24 lượt. Quy tắc giữ 95% cải thiện thuộc hiệu chỉnh trần trước đó, không dùng làm target chấm G của benchmark này.
- Tổng giới hạn mới 2,778 USD = tổng mức thu thập lớn nhất trong các mục tiêu của từng dataset–seed × hai model đối chứng. Không cộng khoản cố định, không dùng lại hạn mức cũ; ngân sách được duyệt theo trần từng case trong yêu cầu bổ sung.
- Thu thập theo ba giai đoạn: 4 phiên Breast-w/MAGIC seed 42 → audit kỹ thuật → 12 phiên seed 42 còn lại → 32 phiên seed 137/2026. Không dừng vì điểm thấp; chỉ dừng mở rộng khi có lỗi hạ tầng/toàn vẹn hoặc không còn ngân sách.

## Điểm lựa chọn

| Tiêu chí | Điểm | Cách tính khóa trước API |
| --- | ---: | --- |
| T — Đạt target | 50 | Trong mỗi nhóm target, lấy trung bình target trong seed, seed trong dataset, dataset trong nhóm; lấy trung bình đều bốn nhóm × 50 |
| G — Cải thiện Maximize | 30 | `(best_trong_trần−LR)/(1−LR)`, chặn [0,1]; trung bình seed → dataset → hai profile A/B × 30 |
| V — Proposal thực thi | 20 | Tổng proposal thực thi / tổng API attempt thuộc các tiền tố được chấm × 20; request dùng chung chỉ đếm một lần, request không rõ usage tính không thành công |
| Ngân sách | Điều kiện | Không cho điểm vì rẻ và không dùng tiền để phá hòa |

Chọn tổng điểm chưa làm tròn cao nhất; nếu bằng tuyệt đối thì giữ đồng hạng. V không phải chất lượng reasoning. Bảng ghi cả tỷ lệ từng nhóm, số target thực đạt và chi phí; không chỉ đưa một điểm tổng.

## Tận dụng và kiểm chứng

- Nguồn dữ liệu, witness 9-fold và baseline giữ nguyên; cấu hình witness chỉ ở evaluator, target/cap không vào prompt.
- Cache ML chỉ tái dùng khi khớp cấu hình, dataset, seed, fold, phiên bản thư viện và receipt. Nếu có kết quả lỗi cũ thì giữ nguyên, không đo lại để loại lỗi.
- Đối soát context/schema/decision, cấu hình thực thi, từng khối 3-fold và tổng hợp 9-fold; hash cho nguồn/log và ledger. Audit không gọi API hay fit mới.
- Nguồn giá đã kiểm tra: [GPT-5 mini](https://developers.openai.com/api/docs/models/gpt-5-mini), [GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini), [GPT-5.4 nano](https://developers.openai.com/api/docs/models/gpt-5.4-nano). Dùng giá chuẩn/token và usage trả về để ước tính USD, không coi là hóa đơn của endpoint; tiền ngân sách không trừ cache.
- Tài liệu hiện đánh dấu một số snapshot là deprecated; giữ snapshot lịch sử cho phép so sánh này nếu endpoint còn phục vụ đúng model, không đổi model âm thầm.

## Giới hạn

Trần được hiệu chỉnh bằng GPT-5 mini trên tập đang dùng chọn model. Đây là bằng chứng screening development, có khả năng thuận lợi cho model hiệu chỉnh; chưa khẳng định thắng trên dữ liệu mới. Sau khi khóa hệ thống phải đánh giá trên dataset chưa dùng phát triển. Cách cân bằng T/G đã được nêu rõ vì số mục tiêu không đều, không so điểm tuyệt đối với bảng v2 có sáu case.

[Contract trước API](../artifacts/model_selection_v4/contract.json) · [Phân tích khả năng dùng lại 059](../reports/059-model-selection-reuse-under-v4.md)
