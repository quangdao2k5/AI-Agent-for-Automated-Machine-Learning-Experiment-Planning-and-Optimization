# 051 — Kiểm tra phương án cải thiện thực sự trong tập hành động

**Ngày:** 2026-11-20  
**Liên quan roadmap:** cải thiện cách đề xuất cấu hình sau probe v8  
**Trạng thái:** hoàn tất kiểm tra CPU, xác định cấu hình minh chứng ở 4/6 trạng thái; chưa chạy LLM chọn các thay đổi này.

## Kết quả chính

**Có phương án hợp lệ tốt hơn incumbent ở 4/6 trạng thái mà probe v8 trước đó chưa tìm được cải thiện.** Đã có cấu hình và kết quả chạy cụ thể để kiểm tra việc chọn hành động, không cần tự đặt một mức F1 mong muốn.

Khóa 134 action trước khi đo; tất cả chạy thành công. Sau kiểm chứng, loại một action thực chất trùng lịch sử do khác biểu diễn số nguyên/số thực; còn **133 action hợp lệ**, với **10 action vượt incumbent**. Không gọi API LLM.

| Trạng thái | Incumbent | Tốt nhất trong tập mới hợp lệ | Chênh lệch | Action cải thiện / đã thử hợp lệ |
|---|---:|---:|---:|---:|
| Haberman, sau 9 kết quả | 0,640968 | **0,661602** | **+0,020634** | 6/24 |
| Haberman, sau 19 kết quả | 0,651540 | **0,654381** | +0,002841 | 2/21 |
| PC1, sau 9 kết quả | 0,645231 | 0,643392 | −0,001840 | 0/24 |
| PC1, sau 19 kết quả | 0,649963 | **0,650917** | +0,000954 | 1/23 |
| Climate, sau 9 kết quả | 0,667998 | **0,669421** | +0,001422 | 1/21 |
| Climate, sau 19 kết quả | 0,669421 | 0,652425 | −0,016995 | 0/20 |

Đây là chênh lệch trên **cùng chín fold tìm kiếm**, không phải test mới hoặc khác biệt đã chứng minh có ý nghĩa thống kê. Khi không cải thiện, hệ thống giữ incumbent; các giá trị âm trong bảng không phải điểm cuối bị giảm.

## Công việc và quyết định

### 1. Biến hành động thành thay đổi kiểm tra được

Đã xây bộ tạo action gồm:

- `reference_id`: cấu hình làm mốc.
- `changes`: từng trường thay đổi, giá trị trước/sau.
- `config`: cấu hình đầy đủ sẽ thực thi, qua registry/validator.
- Loại hành động: đổi đúng một trường hoặc đổi họ model theo cấu hình mặc định; không mô tả đổi cả họ là một thử nghiệm đơn tham số.

Tập thử gồm mọi lựa chọn rời rạc thay thế của một trường quanh incumbent; với tham số liên tục thử một nửa/gấp đôi, chặn tại biên registry. Ngoài ra thử các họ khác ở cấu hình mặc định với từng class weight được hỗ trợ. Giữ quy tắc đổi họ của Agent; loại cấu hình đã thử/tương đương.

Quy tắc này là **thiết kế chẩn đoán của dự án**, không phải một thuật toán được bài báo bảo đảm tối ưu. Không phủ hết miền liên tục hay tổ hợp nhiều tham số. Đã giữ checksum nguồn/lịch sử và danh sách action trước khi chạy.

### 2. Những cấu hình minh chứng

**Haberman, prefix 9 — thay đổi đơn giản có hiệu quả rõ nhất trong probe:**

- Mốc: ExtraTrees, 200 cây, `max_depth=10`, `min_samples_leaf=2`, `max_features="sqrt"`, `class_weight="balanced"`.
- Chỉ đổi **`min_samples_leaf: 2 → 20`**, giữ nguyên các thành phần còn lại.
- Macro-F1 CV: **0,640968 → 0,661602**.
- [Kết quả chạy](../artifacts/action_neighborhood_v1/tasks/openml_43_seed_42/prefix_9/action_010/result.json).

Trong probe v8 trước, Agent tăng số cây lên 400 và chỉ đạt 0,632637. Vậy tại trạng thái này có lựa chọn đơn tham số tốt hơn trong cùng họ model; không thể giải thích việc chưa cải thiện chỉ bằng “dataset không còn gì để tối ưu”. Không suy ra tăng leaf size luôn tốt trên các dataset khác.

**Haberman, prefix 19:** chuyển từ incumbent HGB sang Logistic Regression `C=1`, `class_weight="balanced"`, standard scaling, đạt **0,654381**, cao hơn incumbent 0,651540. Cho thấy vẫn cần giữ khả năng đổi họ, không chỉ bám vào model đang tốt nhất.

**PC1, prefix 19:** giữ cấu hình HGB và chỉ đổi `max_leaf_nodes: 31 → 15`, đạt **0,650917** thay vì 0,649963. Mức tăng nhỏ, chưa đủ để gọi là cải thiện ổn định hoặc có ý nghĩa thống kê.

**Climate, prefix 9:** giữ cấu hình SVC và đổi `C: 10 → 20`, đạt **0,669421** thay vì 0,667998. Đây cũng là cấu hình từng xuất hiện về sau trong lịch sử cũ; action được tạo từ quy tắc gấp đôi đã khóa, còn phép đo có sẵn được dùng làm cache, không đưa kết quả tương lai vào đầu vào của Agent.

Các cấu hình đầy đủ, tham số giữ nguyên và đường dẫn số đo nằm trong trường `witnesses` của [kết quả v2](../artifacts/action_neighborhood_v2/results.json).

### 3. Lỗi nhận diện cấu hình được phát hiện

Chữ ký cũ dùng JSON sau chuẩn hóa nhưng chưa thống nhất kiểu số của miền liên tục. Vì vậy `C=10` và `C=10.0` có thể khác chữ ký dù cùng ý nghĩa thực thi. Action Climate prefix 19 đổi về `C=10.0` thực chất trùng `turn_09` có `C=10`.

Đã thêm bộ nhận diện v2: chuyển các tham số thuộc miền liên tục sang float, không làm tròn giá trị và không đồng nhất tùy tiện các kiểu số của miền rời rạc. Ví dụ `max_features=1` không được coi là `max_features=1.0`; cấu hình sai kiểu bị chặn.

Lọc lại từ số đo có sẵn, không train lại và không sửa contract gốc. Số action hợp lệ giảm 134 → 133; kết luận 4/6 trạng thái cải thiện giữ nguyên. Bản v2 dùng trong bộ tạo action mới; các runner/validator của nghiên cứu cũ vẫn được giữ nguyên để tái lập, chưa thay Agent chính.

Kiểm tra riêng 63 phiên nghiên cứu trước: **0 phiên có kết quả trùng bổ sung** theo phép chuẩn hóa số này. Chưa thấy cần sửa điểm benchmark cũ vì lỗi vừa phát hiện.

## Kiểm tra và bằng chứng

- **6 kiểm thử đạt:** tập action xác định, không làm thay đổi lịch sử, config hợp lệ/không trùng, diff khớp cấu hình thực thi, đổi họ không mang nhầm tham số, nhận diện đúng số nguyên/số thực ở miền liên tục và giữ khác biệt nhỏ thực sự.
- **134/134 action ban đầu chạy thành công.** Có 107 cấu hình hiệu dụng khác nhau theo dataset trong tập gốc; cùng cấu hình có thể được dùng đối chiếu với hai prefix.
- Tổng 321 khối đo ba fold: **114 khối dùng lại**, **207 khối đo mới**. Chỉ dùng lại khi cùng cấu hình, dataset/seed và folds; có provenance và checksum. Đây không phải 134 quan sát độc lập.
- Replay dựng lại danh sách action, metric từ từng fold, kiểm tra nguồn cache và checksum **70 file nguồn**; **134/134 kết quả gốc được xác nhận**. Sau đó lọc riêng một numeric alias, giữ toàn bộ lịch sử gốc.
- Chi phí API mới: **0 USD**, số lời gọi LLM: **0**. Không tính quy đổi tiền CPU.

## Đầu ra

- [Kết quả hiện hành đã lọc và bốn cấu hình minh chứng](../artifacts/action_neighborhood_v2/results.json).
- [Kết quả gốc](../artifacts/action_neighborhood_v1/results.json), [contract gốc](../artifacts/action_neighborhood_v1/contract.json), [replay](../artifacts/action_neighborhood_v1/verification.json).
- [Kiểm tra ảnh hưởng lên 63 phiên cũ](../artifacts/action_neighborhood_v2/historical_identity_audit.json).
- [Protocol](../docs/ACTION_NEIGHBORHOOD_DIAGNOSTIC.md), [tạo action v1](../scripts/action_changes_v1.py), [nhận diện và lọc v2](../scripts/action_changes_v2.py), [bộ chạy](../scripts/run_action_neighborhood_probe.py), [kiểm chứng](../scripts/verify_action_neighborhood_probe.py), [xuất kết quả đã lọc](../scripts/correct_action_identity.py).

## Hạn chế và việc chưa làm

Đây là chẩn đoán thử nhiều action bằng CPU rồi xem kết quả; **không phải kết quả Agent tự chọn**, không đưa vào bảng năm phương pháp như một chiến thắng của LLM. Bộ action hữu hạn chưa tìm được cải thiện ở hai trạng thái không có nghĩa incumbent là tối ưu toàn cục.

Pool được dựng quanh incumbent, tức đã dùng feedback để chọn mốc. Nếu cho một nhánh không feedback nhận pool này thì nó đã nhận gián tiếp thông tin từ kết quả. Không được dùng thiết kế đó để tuyên bố ablation hoàn toàn có/không feedback.

Chưa tích hợp bộ action mới vào vòng LLM hoặc chạy thử chọn action. Chưa xác nhận bốn cấu hình trên test độc lập. Bộ witness này chỉ dùng chẩn đoán và xây kiểm tra trên development; không đưa điểm số mới vào context của lượt cần đánh giá.

## Bước tiếp theo

1. Đổi đầu ra hành động của LLM thành lựa chọn tham chiếu và thay đổi cụ thể, để chương trình dựng config và kiểm tra chính xác thay đổi trước khi chạy. Dùng nhận diện số v2 để loại action trùng.
2. Khi kiểm tra tác dụng feedback, tạo pool dùng chung từ lịch sử **cấu hình**, không chọn mốc chỉ từ incumbent cho nhánh mù; kiểm thử việc thay metric không làm đổi pool của nhánh đó. Vẫn cho phép đổi họ model.
3. Khóa bộ so sánh rồi đo LLM chọn action tốt đến đâu trên các trạng thái có cơ hội cải thiện đã biết; không cung cấp điểm witness cho model. Sau đó mới kiểm tra cả quỹ đạo và dữ liệu chưa dùng phát triển.

Điểm mới có thể kết luận chắc chắn lúc này: **đã có minh chứng cấu hình hợp lệ giúp cải thiện tại bốn trạng thái; bước cần cải thiện là lựa chọn hành động, chưa phải tăng ngân sách hoặc đổi model LLM.**
