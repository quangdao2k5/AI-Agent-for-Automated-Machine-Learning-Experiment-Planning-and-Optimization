# 014 — Rà soát cách chuẩn bị request và chi phí LLM

**Ngày:** 23/10/2026  
**Liên quan roadmap:** tuần 7, kiểm tra triển khai trước benchmark chính  
**Trạng thái:** hoàn tất phân tích offline 44 request; chưa thay bản triển khai đóng băng hoặc gọi thêm LLM.

## Kết quả chính

**Có cả chi phí do bài toán nhiều bước và chi phí do cách triển khai chưa tối ưu. Không có cơ sở coi toàn bộ mức chi hiện tại là bắt buộc.** Agent cần nhận kết quả ML rồi quyết định bước tiếp theo, nên một phiên gồm nhiều lần gọi API. Tuy nhiên, request đang lặp nhiều tên metric, cấu hình và nội dung schema; đề xuất trùng cũng phát sinh phí.

Phân tích lại hai phiên trong [báo cáo 013](013-week7-cost-probe.md), không phát sinh phí API mới:

| Chỉ số thực đo từ API usage | Agent có feedback | Agent không feedback |
| --- | ---: | ---: |
| Lượt ML / quyết định LLM được chấp nhận | 20 / 19 | 20 / 19 |
| Response API, gồm đề xuất trùng | 22 | 22 |
| Input trung bình / response | 7.433 token | 3.051 token |
| Output trung bình / response | 530 token | 208 token |
| Input được cache / tổng input | 20,7% | 73,0% |
| Chi phí cả phiên, quy đổi từ usage | 0,0289941 USD | 0,0091341 USD |
| Trong đó: 3 response đề xuất trùng | 0,00383625 USD (13,2%) | 0,00131625 USD (14,4%) |

Với Agent có feedback, **input chiếm 75,9% chi phí**, output chiếm 24,1%. Trung bình một response khoảng **0,001318 USD**. Vì vậy, cần so sánh dự án khác theo cả số lần gọi và lượng thông tin mỗi lần; không thể so chi phí một request với chi phí một phiên 20 thí nghiệm.

## Công việc và quyết định

### 1. Những phần hợp lý của kiến trúc hiện tại

- Không gửi toàn bộ dataset lên LLM: chỉ gửi metadata dữ liệu, cấu hình và kết quả đo. ML được chạy local.
- Không gửi toàn bộ hội thoại tích lũy: memory đã giới hạn chẩn đoán ở cấu hình tốt nhất và ba kết quả gần nhất, cùng ba giả thuyết gần nhất. Đây không phải lỗi lịch sử hội thoại tăng vô hạn.
- 19 quyết định nối tiếp là hệ quả của giao thức hiện tại: lượt Logistic Regression khởi tạo do hệ thống tạo, sau đó LLM quyết định từng lượt dựa trên feedback. Gộp tất cả quyết định vào một lần gọi sẽ thay đổi câu hỏi nghiên cứu.
- Schema và validator có mục đích rõ ràng: ngăn chọn model/siêu tham số ngoài registry, kiểm tra tham chiếu và giá trị metric. Không nên bỏ cơ chế này chỉ để giảm token.

### 2. Những phần đang tốn token có thể cải thiện

**Memory lặp nhiều khóa và giá trị cấu hình.** Mỗi diagnostic có khoảng 30 giá trị metric, bao gồm từng fold và từng ô confusion matrix. Một request muộn có bốn diagnostic, tức 120 giá trị. Cấu hình lại xuất hiện trong cả diagnostic và danh sách đã thử. Trong tổng token memory đo local, diagnostic chiếm phần lớn; danh sách cấu hình đã thử và ba giả thuyết cũ cũng đóng góp đáng kể. Xem [memory.py](../src/llm/memory.py).

Qua 22 request có feedback, có 2.400 lượt cung cấp giá trị metric, tính cả lặp lại giữa request. LLM tạo 50 claim bằng chứng, trong đó 45 claim dùng `mean_cv_macro_f1`; năm claim còn lại dùng balanced accuracy hoặc ô confusion matrix. **Không thể suy ra các metric không được trích dẫn là vô ích**: LLM có thể dùng chúng trong lựa chọn mà không dẫn lại. Số liệu này chỉ chỉ ra cần thử cách trình bày gọn hơn trước khi cân nhắc bớt chi tiết.

**Schema cũng có phần lặp.** Tám nhánh model lặp cấu trúc preprocessing; các nhánh evidence lặp danh sách tên metric. Agent có feedback tạo 19 schema khác nhau qua 22 request do thay ID/constraint theo memory; bản không feedback chỉ có một schema. Xem [parsing.py](../src/llm/parsing.py).

**Prompt và output có nội dung chồng lặp.** System prompt mô tả registry, mẫu JSON và quy tắc; một phần cấu trúc đã có trong response schema. Output gồm observation, hypothesis, rationale, expected outcome, conditional plan, evidence và reflection; một số giá trị reflection đã do Python tính và ép sẵn trong schema. Có thể giảm phần lặp, nhưng phải giữ giả thuyết, bằng chứng và kế hoạch có điều kiện. Giới hạn miền số thực vẫn cần truyền rõ cho LLM; không được xóa toàn bộ mô tả registry vì cho rằng schema đã chứa hết. Xem [prompts.py](../src/llm/prompts.py).

**Retry chưa chỉ rõ cấu hình nào bị trùng.** Hai phiên đều có ba đề xuất trùng. Thông báo sửa lỗi hiện khá chung chung; memory có danh sách cấu hình nhưng retry không chỉ trực tiếp cấu hình bị từ chối và experiment tương ứng. Có thể cung cấp thông tin đó để model sửa chính xác hơn. Với ablation không feedback, thông báo chỉ được chứa thông tin hợp lệ/trùng cấu hình, không được tiết lộ kết quả ML. Phí của response bị từ chối là phần đã chi thực tế; không đảm bảo có thể tiết kiệm toàn bộ số đó trong lần chạy mới.

**Cache là yếu tố cần xem xét, chưa xác định được quan hệ nhân quả.** Tỷ lệ cache 20,7% và 73,0% rất khác nhau. OpenAI mô tả cache phụ thuộc prefix trùng khớp; schema Structured Outputs tham gia phần hướng dẫn định dạng, nên thay đổi schema có thể ảnh hưởng prefix. Đây là lý do để thử tách phần tĩnh và động rõ hơn, không đủ để kết luận schema động gây toàn bộ chênh lệch. Hai phiên còn khác nội dung và độ dài. [Tài liệu Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching).

### 3. Phép thử offline đã thực hiện

Thử hai thay đổi biểu diễn, **chưa áp dụng vào Agent**:

1. Chuyển danh sách cấu hình thành bảng có tên cột một lần; tên metric khai báo một lần, từng giá trị tham chiếu bằng chỉ số. Không làm tròn, loại bỏ hay thay đổi giá trị.
2. Dùng `$defs`/`$ref` chia sẻ những schema con giống nhau, bao gồm enum tên metric; giữ nguyên các ràng buộc khi mở rộng tham chiếu.

| Tổng token đo local trên 22 request mỗi biến thể | Hiện tại | Biểu diễn thử | Giảm |
| --- | ---: | ---: | ---: |
| Memory có feedback | 67.369 | 53.935 | 19,9% |
| Schema JSON có feedback | 65.585 | 43.528 | 33,6% |
| Context không feedback | 11.010 | 7.096 | 35,5% |
| Schema JSON không feedback | 38.434 | 29.634 | 22,9% |

**Đây không phải phần trăm giảm tiền API.** Các con số dùng `tiktoken/o200k_base` đếm bản JSON local; API có thể chuyển schema sang cách biểu diễn khác. Không cộng chúng rồi coi là prompt token được tính phí. Chưa tính phần hướng dẫn cách đọc bảng mới, thay đổi cache, output hoặc retry. Với context rất ngắn, bảng còn có thể dài hơn: request đầu có feedback tăng từ 719 lên 795 token memory, dù tổng phiên giảm.

Giữ nguyên dữ liệu khi giải mã **không đồng nghĩa** LLM đọc chính xác hoặc suy luận tốt như trước. Cần kiểm tra riêng điều này trước khi chọn biểu diễn mới.

### 4. Quyết định sau rà soát

Ưu tiên tối ưu chuẩn bị request trước khi chấp nhận ngân sách rộng hơn hoặc đổi model. Không cắt tám model xuống hai–ba model, không bỏ feedback, không tự tăng ngân sách. Giữ bản tuần 6 để làm mốc so sánh; khi sửa triển khai phải tạo bản phát hành mới, không sửa âm thầm phiên bản benchmark.

Ngưỡng `max_tokens=2000` là trần output, không phải 2.000 token bị tính phí mỗi lần; thực tế Agent dùng trung bình 530 token output. Chỉ hạ trần không tự giảm lượng input lớn hiện nay, còn có thể làm output bị cắt. Tương tự, 500.000 token/phiên không phải lượng tiêu thụ mặc định hoặc trần USD cứng.

## Đầu ra

- [Script phân tích offline](../artifacts/week7/cost_review_20261023/analyze_requests.py).
- [Số liệu tổng hợp và kiểm tra](../artifacts/week7/cost_review_20261023/analysis.json).
- [Chi tiết từng request](../artifacts/week7/cost_review_20261023/request_breakdown.json).
- [Ví dụ memory/schema sau đóng gói](../artifacts/week7/cost_review_20261023/candidate_examples.json): bản minh họa, chưa phải request sẵn sàng gửi API.
- [Log phân tích](../artifacts/week7/cost_review_20261023/analysis.log).

## Kiểm tra và bằng chứng

- Audit lại cả hai session thành công; kiểm tra checksum bản đóng băng tuần 6 đạt. Source, config, prompt đang chạy và môi trường dependency của project không thay đổi.
- 44/44 phép đóng gói context khôi phục đúng dữ liệu gốc; 44/44 schema sau mở rộng `$ref` bằng schema ban đầu. Các kiểm tra thất bại sẽ dừng script bằng lỗi.
- Dùng `tiktoken 0.12.0` cài riêng dưới `/tmp`, không thêm dependency vào môi trường đóng băng. Chỉ tải thư viện/bảng mã tokenizer công khai; không gọi API LLM.
- Phí được tính lại từ `api_calls.jsonl`, đã trừ token cache khỏi phần input thường. Đơn giá dùng cùng báo cáo 013: input 0,15; cached input 0,075; output 0,60 USD/triệu token. Đây là quy đổi usage, không phải đối soát hóa đơn. [Bảng giá OpenAI](https://developers.openai.com/api/docs/pricing).

Lệnh tái lập sau khi cài tokenizer ở target riêng:

```bash
PYTHONPATH=/tmp/project3-cost-audit-deps TIKTOKEN_CACHE_DIR=/tmp/project3-token-cache \
  .venv/bin/python artifacts/week7/cost_review_20261023/analyze_requests.py
```

## Hạn chế và việc chưa làm

Hai phiên chỉ thuộc Breast Cancer/seed 42. Chưa xác định mức chi tối thiểu để giữ chất lượng reasoning; chưa có phép thử API của schema/memory mới, chưa chứng minh giảm chi phí thực hoặc tỷ lệ đề xuất trùng. Không dùng phiên không feedback làm phương án thay Agent chính chỉ vì rẻ hơn: nó là ablation trả lời câu hỏi khác.

Chưa thay giao thức, chạy thêm phiên trả phí, chốt trần USD hoặc chạy benchmark chính. Tuần 7 vẫn chưa hoàn thành. Những đề xuất giảm metric/đổi output cần kiểm tra chất lượng và cập nhật rubric nếu làm thay đổi dữ liệu được đánh giá.

## Bước tiếp theo

1. Tạo phiên bản tối ưu riêng: chia sẻ schema con, đóng gói cấu hình gọn, loại chỉ dẫn trùng và bổ sung retry chỉ rõ cấu hình bị từ chối. Giữ tám model, validator và đủ dữ liệu chẩn đoán.
2. Kiểm tra offline và unit test về schema, giải mã, metric claims, duplicate, resume và ablation không rò rỉ feedback. Ưu tiên giảm lặp trước khi cắt thông tin.
3. Sau khi thống nhất phạm vi phép đo trả phí tiếp theo, chạy pilot đối chiếu trên dữ liệu phát triển, cùng model/seed/ngân sách ML. So sánh **phí thực từ usage, lỗi/duplicate, claim hợp lệ và chất lượng giả thuyết–kế hoạch**, không chỉ số token hoặc F1.
4. Chọn phiên bản dựa trên kết quả, đóng băng lại và thực thi trần USD theo ngân sách được chốt; sau đó mới tiếp tục benchmark chính.
