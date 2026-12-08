# 055 — Đo lại witness công khai để chuẩn bị hiệu chỉnh trần

**Ngày:** 2026-11-25  
**Liên quan roadmap:** bổ sung cặp target và khóa giao thức trước hiệu chỉnh ngân sách v3  
**Trạng thái:** hoàn tất sàng lọc và đo CPU; chưa mở ma trận API hoặc phát hành trần mới.

## Kết quả chính

Đã xác minh **54 kết quả 9 fold** trên **6 dataset × 3 seed**, gồm LR và các cấu hình tham chiếu công khai. Có **12 cặp target hợp lệ trên 4 dataset**. Trong số đó chỉ **3 cặp** nằm hai phía ranh giới phân nhóm cũ: MAGIC seed 42/137 và Breast-w seed 42.

**Kết luận cho bước chạy tiền:** chưa nên đưa ma trận này vào hiệu chỉnh sáu trần. Có cặp target để thử tác động của mức yêu cầu, nhưng nhóm B mới có một dataset đủ cặp; cách chia thấp/cao cũ còn khiến nhiều cặp trên cùng dataset nằm chung một nhóm. Chạy thêm LLM trên chính ma trận lệch này chưa xử lý được nguyên nhân sai lệch đã xác định.

Chi phí API LLM **0 USD**. Đã chạy mới **111 khối CV 3 fold**, dùng lại **51 khối khớp hoàn toàn**, kiểm tra đủ **162 khối** để tổng hợp 54 kết quả. Tất cả các kết quả tổng hợp thành công; không truy cập test để đánh giá.

## Công việc và quyết định

### 1. Tìm và kiểm tra cấu hình đã công bố

Tra cứu OpenML theo task/flow, lưu JSON công khai và giữ URL từng run. OpenML tách thông tin run, flow và evaluation, cho phép đối chiếu cấu hình với kết quả công bố; đây là thực nghiệm do cộng đồng công bố, không tự động là bài báo phản biện. [Tài liệu OpenML](https://docs.openml.org/reference/evaluations/).

Sàng lọc 22 ứng viên trên sáu dataset, giữ **12 cấu hình khác nhau**, loại **10**:

- 6 run chỉ khác seed/phiên bản flow nhưng quy về cùng cấu hình thực thi của dự án. Không train lại chúng như những lời giải mới.
- 4 pipeline dùng cách biểu diễn/implementation cũ chưa được compiler xác minh. Trong đó các RF được kiểm tra còn có nhiều tham số ngoài registry; ví dụ run 2088499 dùng 512 cây, depth 12, criterion entropy và min_samples_split 20. Không sửa các tham số đó về cấu hình được phép rồi nói là đã tái lập nguồn.

Hai run RF kiểu cũ của Madelon không được parser hiện tại tiếp nhận; một RF khác của Madelon và một RF Breast-w không có implementation được compiler hỗ trợ. Xem từng mục trong contract. Không coi số run tải về là số cấu hình mới.

Nguồn mới có cấu hình Extra Trees trên Phoneme [run 10593664](https://www.openml.org/search?type=run&id=10593664). RF [run 10592311](https://www.openml.org/search?type=run&id=10592311) khớp cấu hình RF đã có từ run 10593676 nên chỉ giữ một đại diện. Nguồn và điểm công bố đã được người phát triển xem khi tìm kiếm; bộ này không phải mẫu dataset ngẫu nhiên.

### 2. Khóa trước khi đo

Lưu contract gồm toàn bộ ứng viên, các trường hợp loại, ba seed 42/137/2026, dữ liệu, các fold, registry, mã nguồn và phiên bản thư viện **trước khi chạy phép đo mới**.

Mỗi cấu hình được đo trên **9 fold development**: ba fold chính và hai lần chia nhóm với seed 731/991. Các hàng trùng đặc trưng được giữ cùng nhóm; tiền xử lý fit bên trong fold. Đây là giao thức tìm kiếm của nghiên cứu chất lượng v7, không trộn điểm 3 fold cũ thành một metric mới. Kết quả 3 fold cũ chỉ được tái sử dụng như một phần của cùng phép đo khi cấu hình, dataset, seed và fold khớp.

Target mới lấy **đúng macro-F1 đo lại của cấu hình tham chiếu**, không dùng accuracy OpenML thay macro-F1, không tự chọn phần trăm khoảng cách tới 1. Cặp thấp/cao là hai mức cải thiện khác nhau so với LR trên cùng bài toán; việc chúng thuộc nhóm thấp/cao của partition cũ là kiểm tra riêng.

### 3. Kết quả ghép cặp

| Dataset | Seed có cặp cải thiện | Cặp qua ranh giới cũ | Diễn giải |
| --- | ---: | ---: | --- |
| MAGIC | 3/3 | 2/3 | Seed 2026 có cả hai target phía thấp của ngưỡng cũ |
| Phoneme | 3/3 | 0/3 | Cả hai target đều phía cao của ngưỡng cũ |
| Blood Transfusion | 3/3 | 0/3 | Cả hai target đều phía thấp của ngưỡng cũ |
| Breast-w | 3/3 | 1/3 | Chỉ seed 42 qua ngưỡng cũ |
| Madelon | 0/3 | 0/3 | Mỗi seed mới có một cấu hình tham chiếu cải thiện LR |
| QSAR | 0/3 | 0/3 | Cấu hình tham chiếu đang có thấp hơn LR ở cả ba seed |

Ví dụ Breast-w seed 42: **LR 0,961447 → KNN 0,966878 → Extra Trees 0,973107**. Đây là cặp B đầu tiên trong bộ đo này đi qua ranh giới cũ. Ở seed 137 và 2026, vẫn có hai mức cải thiện nhưng cùng nằm phía thấp.

QSAR thiếu target cải thiện có witness trong tập cấu hình tham chiếu đã sàng lọc; **không có nghĩa mọi cấu hình trong registry đều thua LR**, cũng không phải lỗi agent. Madelon có một witness thì chưa đủ phép so hai mức target. Giữ cả hai dataset trong bảng, không loại khỏi báo cáo để tăng tỷ lệ thành công.

## Đầu ra

- [Bảng 18 trường hợp và target cụ thể](../artifacts/budget_witness_v3/RESULTS.md).
- [Contract khóa trước khi đo: cấu hình, nguồn, loại trừ, fold/hash](../artifacts/budget_witness_v3/contract.json).
- [54 kết quả và nguồn từng witness](../artifacts/budget_witness_v3/evidence.json), [kiểm chứng toàn bộ fold/coverage](../artifacts/budget_witness_v3/verification.json).
- [Bộ sàng lọc/đo CPU đã khóa](../scripts/prepare_budget_witness_v3.py), [bộ kiểm chứng](../scripts/verify_budget_witness_v3.py), [kiểm thử](../tests/test_budget_witness_v3.py).

## Kiểm tra và bằng chứng

- Kiểm tra hash dữ liệu và nguồn, cấu hình registry, checksum từng kết quả, cấu hình/seed và fold khi dùng lại. Tính lại macro-F1 từ confusion matrix của từng fold, rồi tái tổng hợp cả chín fold: **162/162 khối, 54/54 kết quả đạt kiểm tra**.
- Sáu unit test kiểm tra cấu hình trùng sau chuẩn hóa seed, điểm nguồn không cải thiện, điểm trùng, nguồn lỗi, hai target cùng nhóm và khôi phục đường dẫn nguồn cũ sau khi compiler từ chối.
- Đã sửa bộ kiểm chứng để không so thời điểm tạo bản tổng hợp lại với timestamp lịch sử. Không thay điểm hay timestamp của kết quả ML. Dùng `verify_budget_witness_v3.py` để kiểm tra lại ma trận đã hoàn tất; không chạy lại CPU để thay một kết quả xấu bằng kết quả đẹp hơn.
- Kiểm tra bổ sung 26/11: replay 12 kết quả Breast-w với hàm train bị chặn; không phát sinh fit và toàn bộ JSON khoa học giữ nguyên byte. [Mã nguồn lúc đo](../artifacts/budget_witness_v3/source_archive/scripts/prepare_budget_witness_v3.py) và [khai báo sửa riêng phần kiểm tra](../artifacts/budget_witness_v3/verification_only_repair.json) giữ dấu vết thay đổi; contract gốc không sửa.
- Không thay policy v2, registry, kết quả benchmark, rubric v1/v2 hoặc bản trình bày 053.

## Hạn chế và việc chưa làm

Chưa có đủ cặp trên ba dataset/profile, chưa có tập xác nhận mới chưa dùng phát triển. Ranh giới cũ được fit bằng metric 3 fold, nên ở đợt 9 fold chỉ dùng làm chẩn đoán; không tự tuyên bố nó là partition v3. Bộ tìm nguồn chưa bao quát mọi run công khai: từ chối các ứng viên vừa xem không có nghĩa không còn nguồn phù hợp khác.

Chưa khóa **ma trận API**; contract lần này khóa phép đo witness CPU. Chưa có số tiền trần mới. Không đổi phạm vi hành động để nhận những cấu hình ngoài registry chỉ nhằm lấp ô thiếu.

## Bước tiếp theo

1. Bổ sung dataset/cấu hình công khai tương thích ở profile B và nguồn có nhiều mức cải thiện trên cùng dữ liệu; giữ nguồn và kết quả không phù hợp để truy vết.
2. Trên tập development đã đủ cặp, kiểm tra lại cách phân tầng và ngưỡng theo giao thức 9 fold; tách riêng dataset xác nhận trước khi chạy agent. Không đơn thuần giữ điểm chia cũ hoặc gọi mọi cặp “thấp/cao” là hai nhóm chi phí khác nhau.
3. Khi đạt điều kiện trên mới khóa agent có nhận mục tiêu target, ma trận live và hạn mức từng giai đoạn; thu quỹ đạo để tính/xác nhận trần. Phiên Maximize v7 hiện có không được đổi nhãn thành phiên nhận target từ đầu.
