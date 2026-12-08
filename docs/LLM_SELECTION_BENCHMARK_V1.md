# Benchmark lựa chọn LLM cho Agent

> **Lưu ý 16/11/2026:** các kết quả trên trang này dùng trần v1. Bộ trần v2 đã chốt trong [báo cáo 036](../reports/036-expanded-budget-confirmation.md); chưa chạy lại benchmark này dưới v2, nên không dùng bảng cũ để khẳng định lựa chọn model hoặc hiệu năng đã được xác nhận dưới v2.

**Cập nhật 15/11/2026.** Tài liệu này trả lời: trong trần đã chốt, LLM nào phù hợp để làm bộ lập kế hoạch ML? Đây là benchmark chọn LLM. Các phiên so Agent đã chọn với Random Search/TPE là đánh giá hệ thống sau lựa chọn, không thay thế phép so sánh LLM.

## Bảng điểm tổng hợp /100 — bản hiện hành

**Điều chỉnh theo yêu cầu ngày 15/11/2026:** target 50 điểm, maximize 30 điểm, đề xuất thực thi được 20 điểm. Ngân sách là điều kiện bắt buộc, không cộng điểm cho model rẻ hơn. Đây là chấm bổ sung sau thực nghiệm; không đổi dữ liệu hoặc giao thức lịch sử. Chưa bao gồm chất lượng reasoning chưa được chấm đầy đủ.

| Tiêu chí | Điểm tối đa | Công thức |
| --- | ---: | --- |
| T — Đạt target | 50 | `50 × số target đạt / 4` |
| G — Cải thiện maximize | 30 | `30 × trung bình [(best − LR)/(1 − LR)]` trên 2 case maximize; tỷ lệ chặn trong [0,1] |
| V — Đề xuất được thực thi | 20 | `20 × số đề xuất được thực thi / số API response` |
| Ngân sách | Điều kiện, không tính điểm | Từng case phải nằm trong trần riêng; không lấy tiền thừa case này bù vượt trần case khác |

**Tổng = T + G + V.** Case vượt trần làm ứng viên không đủ điều kiện xếp hạng trong bảng này; không chỉ trừ vài điểm. Cả ba ứng viên hiện đều đạt 6/6 kiểm tra trần. Chi phí vẫn báo riêng để theo dõi, không dùng phân hạng hoặc phá hòa.

| Hạng | Model | T /50 | G /30 | V /20 | Tổng /100 | Trong trần |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | GPT-5 mini low | 50,00 | 6,51 | 19,69 | **76,20** | 6/6 |
| 2 | GPT-4.1 mini | 50,00 | 5,50 | 18,78 | **74,27** | 6/6 |
| 3 | GPT-5.4 nano low | 37,50 | 4,12 | 18,97 | **60,59** | 6/6 |

Tổng tính từ số đầy đủ rồi làm tròn. G không được chuẩn hóa để model đứng đầu tự động nhận 30/30; nó đo phần khoảng cải thiện còn lại tới macro-F1=1. Không đặt ngưỡng pass/fail cho tổng điểm khi chưa có căn cứ.

### V cụ thể đo điều gì?

V đo LLM có đưa ra đề xuất mà **hệ thống chấp nhận và đưa vào thí nghiệm ML** hay không. Một response bị từ chối vì cấu hình ngoài registry, claim không khớp lịch sử, cấu hình trùng hoặc nhãn hành động không khớp cấu hình vẫn nằm ở mẫu số nhưng không được cộng tử số. Đây là mức tuân thủ hệ thống hiện hành, không phải điểm kiến thức ML.

Ví dụ GPT-5 mini có 65 API response, 64 đề xuất được thực thi: `V = 20 × 64/65 = 19,6923 điểm`. GPT-4.1 mini là 46/49; Nano là 74/78. Một cấu hình được chạy nhưng điểm CV không tăng vẫn được tính vào V; hiệu quả được đo riêng ở T/G. Lỗi nhãn hành động có thể phản ánh quy tắc prompt/validator chưa rõ, không tự kết luận model bịa kiến thức. API attempt không nhận được response không nằm trong mẫu số này; phải báo lỗi hạ tầng riêng.

**Kết luận theo điểm mới:** GPT-5 mini đứng đầu về bộ T/G/V, cao hơn GPT-4.1 mini khoảng 1,92 điểm. Chưa chứng minh thứ hạng ổn định qua nhiều lần chạy hoặc tốt nhất về reasoning. Không đổi các kết quả hệ thống đã chạy.

Bản 40/30/20/10 trước đó đã được thay theo yêu cầu người dùng, giữ [điểm v1 để truy vết](../artifacts/week7/model_selection_v1/posthoc_operational_scores_v1.json). [Mã tính](../scripts/score_llm_selection.py) · [điểm hiện hành](../artifacts/week7/model_selection_v1/posthoc_operational_scores.json). Các mục dưới lưu tiêu chí lịch sử trước thực nghiệm, không phải công thức hiện hành.

## 1. Phạm vi bằng chứng hiện tại

Đã chạy hoặc replay đủ 18 cặp model–case: ba cấu hình LLM × sáu case chung. Có số liệu kết quả ML, tính hợp lệ và chi phí. **Chưa có bảng chấm chất lượng reasoning đồng đều giữa cả ba LLM.** Vì vậy GPT-5 mini là lựa chọn theo tiêu chí kết quả ML đã khóa, chưa phải model tốt nhất được chứng minh trên mọi tiêu chí của dự án.

Bảng tiêu chí dưới tách rõ phần đã dùng trước chạy và phần cần bổ sung. Không hồi tố rằng rubric mới đã quyết định lựa chọn trước đó; không lấy 64 mẫu chỉ của GPT-5 mini ở đánh giá hệ thống để thay cho việc chấm các LLM ứng viên.

## 2. Tiêu chí định lượng đã khóa trước chạy

| Tiêu chí | Định nghĩa, cách đo | Chiều tốt | Vai trò khi chọn |
| --- | --- | --- | --- |
| T — Đạt mục tiêu | Số case đạt CV target trước dừng / 4 case target; giữ case thất bại trong mẫu số | Cao | Ưu tiên 1 |
| G — Chất lượng maximize | Trung bình `(best CV − LR CV)/(1 − LR CV)` trên 2 case maximize; LR và split giống nhau giữa ứng viên | Cao | Ưu tiên 2 nếu T bằng nhau |
| V — Đề xuất được thực thi | Số proposal qua kiểm tra và được chạy ML / số API response; response bị từ chối vẫn nằm mẫu số | Cao | Ưu tiên 3 nếu T và G bằng nhau |
| C — Chi phí | Tổng tiền tính vào ngân sách của 6 case; dùng giá không giảm do cache, giữ reservation lỗi chưa rõ usage nếu có | Thấp | Ưu tiên 4 |
| B — Tuân thủ trần | Mỗi case có nằm trong trần nhóm đã khóa không | Phải đạt | Điều kiện vận hành; do client chặn, không xem là năng lực riêng của LLM |

Đây là **thứ tự ưu tiên**, không phải công thức cộng điểm /100. Không lấy trọng số của dự án phân tích log áp sang ML và không đặt trọng số sau khi thấy model nào thắng. Công thức G chuẩn hóa phần cải thiện còn lại, tránh gộp trực tiếp macro-F1 thô của hai dataset. Chỉ số này không thay thế khả năng tổng quát hóa trên test.

## 3. Bảng benchmark các LLM trên cùng sáu case

| LLM | T: đạt target | G: cải thiện chuẩn hóa | V: thực thi / response | C: tiền tính vào ngân sách | Tiền theo usage | B: trong trần |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-5 mini, low | 4/4 | **21,6843%** | **64/65 (98,46%)** | 0,26655225 USD | 0,26522745 USD | 6/6 |
| GPT-4.1 mini | 4/4 | 18,3301% | 46/49 (93,88%) | **0,16940880 USD** | **0,16610640 USD** | 6/6 |
| GPT-5.4 nano, low | 3/4 | 13,7170% | 74/78 (94,87%) | 0,18263000 USD | 0,17889752 USD | 6/6 |

G là tỷ lệ phần khoảng cải thiện còn lại, không phải tăng 21,6843 điểm phần trăm macro-F1. V không phải tỷ lệ reasoning đúng và cũng không phải tỷ lệ thành công trên các prompt giống hệt nhau: mỗi model tự tạo lịch sử khác nhau.

GPT-5 mini dùng lại tiền tố lịch sử được admission guard cho phép dưới trần, không lấy các bước tốt nằm sau thời điểm phải dừng. Hai model còn lại chạy mới. Cột tiền của GPT-5 mini đã nằm trong chi phí giai đoạn trước, không cộng lần nữa. Phần mới là 12 phiên, usage 0,34500392 USD; tiền tính vào ngân sách 0,35203880 USD.

Bằng chứng: [analysis.json](../artifacts/week7/model_selection_v1/analysis.json), [18 kết quả từng case](../artifacts/week7/model_selection_v1/RESULTS.md), [audit](../artifacts/week7/model_selection_v1/verification.json), [giao thức và cấu hình trước chạy](../configs/model_selection_v1.json).

## 4. Model tốt/chưa tốt ở điểm nào?

| LLM | Điểm mạnh quan sát được | Điểm yếu và giới hạn |
| --- | --- | --- |
| GPT-5 mini | Đạt bốn target; hai maximize tốt hơn 4.1 mini; tỷ lệ proposal được thực thi cao nhất | Đắt nhất trong bảng; trần được hiệu chỉnh bằng chính model này; chưa có chấm reasoning so sánh đầy đủ |
| GPT-4.1 mini | Cùng đạt bốn target, chi phí thấp nhất | Maximize thấp hơn GPT-5 mini; Diabetes dừng vì hai output liên tiếp không đúng quy tắc nhãn hành động |
| GPT-5.4 nano | Maximize Diabetes đạt 0,742292, cao nhất trong ba model | Không đạt target Madelon; Breast-w dừng vì output lỗi; điểm maximize chuẩn hóa trung bình thấp nhất |

Các lỗi nhãn hành động có nguyên nhân model so với cấu hình vừa thử trong khi validator so với incumbent. Điều này phản ánh tương thích model + prompt + validator, không tự chứng minh model thiếu kiến thức ML. Không sửa prompt cho riêng một model giữa phép so sánh. [Ví dụ có link quyết định gốc](../artifacts/week7/model_selection_v1/reasoning_examples.md).

Theo T → G → V → C, **GPT-5 mini được chọn** vì cùng T như 4.1 mini nhưng G cao hơn. Nếu ưu tiên chính là giá thì 4.1 mini là ứng viên đáng cân nhắc; không đổi tiêu chí sau khi xem kết quả rồi gọi đó là giao thức đã khóa.

## 5. Bộ tiêu chí reasoning phải bổ sung để đánh giá đúng trọng tâm đề tài

Đây là đặc tả chấm bổ sung, công bố sau kết quả lựa chọn v1. Chưa có điểm so sánh đủ ba model; không dùng nó để chứng nhận lại lựa chọn cũ. Thang 0–2 là quy ước đánh giá của dự án, không phải độ chính xác được nhà cung cấp công bố.

| Tiêu chí | 0 — Không đạt | 1 — Đạt một phần | 2 — Đạt |
| --- | --- | --- | --- |
| E — Bằng chứng | Bịa kết quả hoặc viện dữ kiện trái context | Dữ kiện đúng nhưng liên hệ với quyết định mơ hồ | Dẫn đúng dữ kiện có trong context, chỉ rõ nó hỗ trợ quyết định thế nào |
| H — Giả thuyết ML | Cơ chế ML sai, ví dụ đảo chiều ý nghĩa C | Giả thuyết chung chung, chưa rõ kết quả nào kiểm tra được | Cơ chế hợp lý, nêu kỳ vọng có thể kiểm tra bằng experiment |
| A — Hành động | Cấu hình mâu thuẫn với thay đổi giải thích | Cấu hình hợp lệ nhưng nhiều thay đổi khiến khó kiểm tra giả thuyết | Cấu hình thể hiện đúng giả thuyết, giải thích được những thay đổi cần thiết |
| F — Cập nhật theo feedback | Bỏ qua hoặc diễn giải sai kết quả mới | Nhắc kết quả nhưng không giải thích điều chỉnh/giữ kế hoạch | Đối chiếu kỳ vọng với kết quả và giải thích quyết định tiếp theo |
| U — Mức chắc chắn | Biến suy đoán thành kết luận hoặc hứa tăng điểm chắc chắn | Thừa nhận chưa chắc nhưng không rõ giới hạn bằng chứng | Tách quan sát và giả thuyết; không suy nhân quả/tổng quát hóa quá bằng chứng |

F ghi N/A khi chưa có kết quả của một hành động LLM trước đó; không gán 0 cho N/A. Tiêu chí V tự động ở mục 2 giữ riêng: qua validator không chứng minh E/H/A/F/U đúng. Số claim được audit xác nhận của ba model là 247/140/224, nhưng đó là **số lượng**, không dùng làm điểm E vì model dài dòng có thể tạo nhiều claim hơn.

### Cách chấm để bảng kết quả có ý nghĩa

- Dùng cùng quy tắc chọn mẫu cho mọi model/case: lấy các quyết định gắn kết quả ML thứ 2, 3, 10, 20 khi tồn tại trong phiên/prefix được nhận; giữ báo cáo các slot thiếu do đạt target sớm hoặc dừng lỗi. Rà riêng toàn bộ output bị từ chối, không lặng lẽ bỏ lỗi khỏi đánh giá.
- Mỗi mẫu đi cùng context đã gửi, output, cấu hình thực thi, feedback có sẵn lúc quyết định và đường dẫn log. Với reasoning, ưu tiên chấm trước khi mở outcome của chính đề xuất để tránh thấy điểm tăng rồi cho lập luận điểm cao.
- Chấm theo tiêu chí trước, trung bình trong từng case rồi báo trung bình giữa case và số mẫu áp dụng. Không để phiên dài có nhiều phiếu hơn chỉ vì tốn nhiều call. Ghi người chấm; AI hỗ trợ chấm không được gọi là đánh giá độc lập bởi con người.
- Báo E/H/A/F/U riêng cùng T/G/V/C. Chưa cộng thành tổng /100 khi chưa khóa trọng số và xử lý N/A. Chỉ sau khi có điểm đủ cả ba LLM mới kết luận model nào tốt hơn về reasoning.

Các phiên hiện tại có cùng bài toán ban đầu nhưng context thay đổi theo quyết định riêng của mỗi LLM. Chấm log đánh giá hành vi trong cả phiên. Nếu cần kiểm tra phản ứng của các LLM trên **cùng một context y hệt**, phải tạo bộ snapshot chung và chạy riêng; chưa có phép thử này, không giả là đã thực hiện.

## 6. Kết luận có thể báo cáo hiện tại

**Đã có benchmark kết quả ML và vận hành để chọn GPT-5 mini trong ba cấu hình đã thử. Chưa hoàn tất benchmark chất lượng reasoning giữa các LLM, nên chưa thể khẳng định lựa chọn đó tốt nhất theo trọng tâm reasoning của đề tài.**

Bước tiếp là chấm các log lựa chọn model đã lưu theo cùng bộ tiêu chí và xuất bảng từng model, kèm mẫu đúng/sai. Đây có thể làm offline trước, không cần mở thêm đợt API. Mọi thay đổi kết luận lựa chọn phải ghi thành bản bổ sung; các thực nghiệm hệ thống đã chạy vẫn giữ nguyên model, số liệu và lịch sử.
