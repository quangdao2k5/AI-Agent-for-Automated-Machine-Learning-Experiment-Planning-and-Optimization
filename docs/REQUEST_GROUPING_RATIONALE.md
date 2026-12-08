# Vì sao chia sáu nhóm yêu cầu để hiệu chỉnh ngân sách?

**03/11/2026:** tài liệu này giải thích thiết kế sáu nhóm của pilot cũ. Target mới phải được chứng minh khả thi trước; không suy ra tính khả thi từ pressure. Policy cũ đang tạm ngừng áp dụng cho yêu cầu mới, xem [bằng chứng và giao thức mới](ATTAINABLE_TARGETS.md).

**Chốt phạm vi ngày 31/10/2026:** sáu nhóm là thiết kế thực nghiệm của project,
không phải bảng phân loại chuẩn được sao chép từ một bài báo. Không gán thứ tự
“dễ → khó”. Các nguồn dưới đây hỗ trợ hai trục phân loại và phương pháp kiểm
chứng; số tiền lấy từ thực nghiệm của hệ thống.

## 1. Sáu nhóm cụ thể

Gọi B là macro-F1 baseline đo bằng CV tương thích, T là mục tiêu người dùng,
p=(T−B)/(1−B). A gồm dữ liệu toàn số, không thiếu, ≤30 feature và tỷ lệ lớp
thiểu số ≥20%. B gồm dữ liệu có ít nhất một đặc tính: categorical, thiếu,
>30 feature hoặc lớp thiểu số <20%. Cả A và B đều là dữ liệu dạng bảng.

| Nhóm | Mục tiêu | Đặc tính dữ liệu | Mã trong kết quả |
| --- | --- | --- | --- |
| 1 | Đạt ngưỡng, 0 < p ≤ 0,10 | A | `target_modest__numeric` |
| 2 | Đạt ngưỡng, 0 < p ≤ 0,10 | B | `target_modest__structured` |
| 3 | Đạt ngưỡng, 0,10 < p ≤ 0,40 | A | `target_stretch__numeric` |
| 4 | Đạt ngưỡng, 0,10 < p ≤ 0,40 | B | `target_stretch__structured` |
| 5 | Tìm kết quả tốt nhất trong ngân sách | A | `maximize__numeric` |
| 6 | Tìm kết quả tốt nhất trong ngân sách | B | `maximize__structured` |

Ví dụ baseline 0,80: target 0,82 thuộc mục tiêu cải thiện nhỏ, target 0,88
thuộc mục tiêu cải thiện lớn. Công thức đo phần khoảng cách tới 1 mà yêu cầu
muốn thu hẹp; nó **không ước lượng xác suất thành công**. Mốc 1 là cận trên
của metric, không phải điểm tối ưu có thể đạt trên mọi dataset.

Mọi nhóm được dùng đủ tám model, preprocessing và hyperparameter trong
registry; khác nhau ở yêu cầu/metadata đầu vào, không ở các bước được phép làm.

## 2. Đã có nghiên cứu nào làm như vậy chưa?

| Thành phần ta sử dụng | Nguồn và điều người ta đã làm | Cách áp dụng vào project |
| --- | --- | --- |
| Tách đạt ngưỡng và tìm best trong budget | Hansen và cộng sự, **COCO: Performance Assessment** (2016), mục “Fixed-Budget versus Fixed-Target Approach”: đo chất lượng tại ngân sách cố định hoặc đo lượng đánh giá để đạt mục tiêu. [Bản của tác giả](https://numbbo.github.io/coco-doc/perf-assessment/) | Phân biệt hai ý nghĩa yêu cầu. Ta đo tiền API thay cho số lần đánh giá hàm; COCO không đưa trần USD cho LLM. |
| Dùng đặc tính dữ liệu có sẵn | Vanschoren, **Meta-Learning: A Survey** (2018), §3.1/Table 1: số feature, tỷ lệ categorical, missing và phân bố lớp là meta-feature dùng mô tả task. [Bài báo](https://arxiv.org/html/1810.03548#S3.SS1) | Chọn các tín hiệu dễ tính trước tối ưu để tạo hai nhóm dữ liệu. Paper không quy định phép OR hoặc ngưỡng 30 feature/20% của ta. |
| Hiệu chỉnh trước, áp chính sách cho task mới | Feurer và cộng sự, **Auto-Sklearn 2.0** (JMLR 2022), §4.1–4.2, trang 17–20: đánh giá chính sách offline, dùng selector với số dòng/số feature cho dữ liệu mới. [Bài báo](https://jmlr.org/papers/v23/21-0992.html), [PDF](https://www.jmlr.org/papers/volume23/21-0992/21-0992.pdf) | Ta xây bảng nhóm → trần từ hiệu chỉnh, rồi kiểm tra trên task khác. Đây là bảng luật nhỏ, không phải tái triển khai selector học máy của Auto-sklearn. |
| Đánh giá đồng thời chất lượng và chi phí | Wang và cộng sự, **FLAML** (MLSys 2021): nghiên cứu ảnh hưởng của learner, hyperparameter, sample size và resampling lên chi phí trial và sai số. [Bài báo](https://www.microsoft.com/en-us/research/wp-content/uploads/2021/03/MLSys21FLAML.pdf) | Chọn mức ít tốn hơn chỉ khi vẫn đạt tiêu chí chất lượng đã định. Chi phí nghiên cứu FLAML là tính toán ML, không được coi là giá API của project. |

**Kết luận đối chiếu:** có tiền lệ cho các nguyên tắc; chưa thấy trong các
nguồn đã đọc một nghiên cứu sử dụng đúng bảng 3×2 này với cùng ngưỡng và cùng
trần USD. Không trình bày sáu nhóm hoặc công thức p là kết luận của các tác giả.

## 3. Vì sao chọn đúng 3×2 trong phạm vi project?

- Mục tiêu là thông tin người dùng cung cấp: phân biệt đạt điểm đích với tối
  ưu mở, và khảo sát hai mức yêu cầu cải thiện. Cùng dataset nhưng mục tiêu
  khác nhau có thể cần mức chi khác nhau.
- Metadata bổ sung thông tin mà mục tiêu không phản ánh: loại biến, thiếu dữ
  liệu, số chiều, phân bố lớp. Không cần chạy một Agent dò trước để phân nhóm.
- Sáu nhóm giữ phép thử đủ nhỏ cho project cá nhân: mỗi nhóm sáu task hiệu
  chỉnh và ba task xác nhận. Tách mỗi đặc tính thành một nhóm riêng sẽ làm
  số mẫu mỗi nhóm quá ít với ngân sách hiện có. Đây là quyết định phạm vi,
  không chứng minh cách chia này tối ưu hơn các cách khác.

Các giá trị 10%/40%/30 feature/20% và phép gom nhóm là giả thuyết thiết kế
đã khóa trước khi chạy. Chúng chọn các tình huống khác nhau để khảo sát, không
phải định luật độ khó. Nhiễu và phi tuyến được thay đổi trong bộ case dù không
là biến định tuyến, nhằm tránh đồng nhất “toàn số” với “dễ”.

## 4. Số tiền cuối cùng phải được chứng minh như thế nào?

1. Giữ cùng model, registry, cách CV và giới hạn kỹ thuật; ghi từng request,
   token, quyết định và kết quả ML. Mọi request sửa lỗi/trùng cũng tính tiền.
2. Trên sáu task hiệu chỉnh/nhóm, so ba trần ứng viên 0,12/0,16/0,24 USD bằng
   replay prefix chính xác của guard. Chọn mức nhỏ nhất đạt ít nhất 5/6 task
   (tiêu chí ≥80%). Không đổi tiêu chí để làm đẹp bảng.
3. Khóa mức được chọn rồi chạy trực tiếp ba task xác nhận/nhóm với seed và
   tham số dữ liệu mới. Chỉ gọi là **trần đạt tiêu chí pilot** nếu đạt 3/3.
4. Công bố số đạt/không đạt ở từng mức, mức thực chi, và đường dẫn log.
   Một mức được thử mà không đạt vẫn là kết quả có ý nghĩa, nhưng không thể
   đổi tên thành “ngân sách bảo đảm đạt mục tiêu”.

Trần gồm phần dự phòng cho call kế tiếp của client hiện hành; thực chi có thể
thấp hơn đáng kể. Không lấy giá trung bình hoặc reservation làm bằng chứng
rằng bài toán cần đúng số tiền đó. Không khẳng định tăng tiền sẽ giải được một
mục tiêu có thể không khả thi trong không gian tám model.

[Giao thức và bảng case](REQUEST_BUDGET_STUDY.md) ·
[Trạng thái thực nghiệm](../reports/020-request-policy-quality-first.md)

## 5. Phân biệt trần vận hành và mức đạt tiêu chí chất lượng

Theo yêu cầu chốt số tiền cho cả sáu nhóm, ngày 31/10 bổ sung quy tắc chọn
trần vận hành trước khi chạy validation: ưu tiên mức nhỏ nhất đạt gate trên
training; nếu không có, chọn mức cho nhiều case thành công nhất, rồi mean
best CV cao nhất, rồi mức thấp nhất khi hòa. Đây là lựa chọn thực dụng của
project, không phải công thức từ paper. Bộ validation chỉ kiểm tra lựa chọn
đã khóa, không dùng để đổi mức.

Giữ riêng kết quả gate gốc: một nhóm không đạt 5/6 training hoặc 3/3 validation
vẫn không được gọi là đạt tiêu chí pilot. Cấp một trần best effort không biến
yêu cầu chưa đạt thành thành công. [Quy tắc bổ sung](REQUEST_BUDGET_STUDY.md#bổ-sung-quyết-định-vận-hành-cho-đủ-sáu-nhóm--31102026).

Trong bộ case hiện tại, số feature là 2/16/80; mốc 30 tách các ca 80 feature
khỏi hai mức còn lại. Tỷ lệ lớp thiểu số chủ yếu quanh 50% hoặc 10–12%; mốc
20% tách hai tình huống đó. Những khoảng giữa các mức chưa được khảo sát đủ,
vì vậy không suy ra 30 hoặc 20% là ranh giới tối ưu. Tương tự, p=0,10 và 0,40
là hai mức mục tiêu thử nghiệm; hiệu lực trên mọi giá trị nằm giữa chúng chưa
được chứng minh. Việc định tuyến không cần biết nhãn “linear/noisy/moons” của
bộ sinh dữ liệu.
