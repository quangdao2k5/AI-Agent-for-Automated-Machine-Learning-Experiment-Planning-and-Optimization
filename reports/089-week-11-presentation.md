# Tuần 11 · Hoàn thiện ML Studio và kiểm chứng tác dụng của feedback

**07–13/12/2026 · Báo cáo tiến độ Project 3**

> Tuần trước, em thấy Agent được xem kết quả các lượt trước thắng 8/9 lần. Tuy nhiên, phần lớn lợi thế đến từ cách chọn điểm cắt để gán nhãn. Tuần này, em kiểm tra kỹ hơn xem khi biết kết quả cũ, Agent có chọn được thí nghiệm tiếp theo tốt hơn không. Em cũng hoàn thiện web để người dùng tự kiểm tra được từng quyết định đó.

**Kết quả chính.** Người dùng có thể xem lại từng quyết định trên web và tải mô hình sau khi chạy xong. Bản thử nghiệm kết hợp nhiều mô hình (**085**) đạt điểm cao hơn trung bình **0,00266 macro-F1** khi GPT được xem kết quả các lượt trước. So với bản chọn một mô hình đang dùng trên web (**079**), mức tăng chỉ **0,00057**. Vì vậy, ML Studio vẫn dùng thuật toán **079** với **GPT‑5.4 nano**.

**Nếu trình bày trong 5 phút**, dành 1 phút mở mốc 16 trên web, 1 phút giải thích ca bỏ lỡ Random Forest, 2 phút trình bày hướng kết hợp mô hình và ví dụ Page Blocks, 1 phút kết luận và nêu kế hoạch. Bảng ở mục 1.3 dùng khi cần giải thích các lần thử trung gian.

## 1. Đã làm những gì, kết quả

### 1.1. Người dùng theo dõi và kiểm tra quyết định trên web

[Tuần 10](074-week-10-presentation.md) đã có chức năng tải CSV và chọn mục tiêu. Tuần này tập trung vào ba thao tác người dùng cần khi tự chạy một phiên.

| Thao tác | Thay đổi trên ML Studio |
|---|---|
| Chuẩn bị dữ liệu | Báo dòng CSV sai số cột, yêu cầu chọn cột nhãn khi có nhiều lựa chọn và chỉ rõ cột nào chưa dùng được. |
| Theo dõi Agent | Đặt điểm vừa đo, lý do chọn bước tiếp theo, mức điểm kỳ vọng và kết quả thực tế cạnh nhau trên cùng dòng thời gian. Đồ thị cho thấy lượt nào cải thiện điểm. |
| Sử dụng kết quả | Xem lại phiên đã lưu mà không gọi API. Với phiên mới hoàn tất, tải gói ZIP chứa mô hình và mã dự đoán cho CSV mới. |

**Minh họa trực tiếp** · [Mở phiên Breast Cancer khi web đang chạy](http://127.0.0.1:8765/#demo) · [Video dự phòng](../docs/defense/ML-Studio-demo.mp4) · [Số liệu gốc](../artifacts/studio_release/live.json)

Phiên này có **24 cấu hình ML, gồm cả Logistic Regression khởi tạo, và 3 lần gọi GPT**. Hai lần đầu chọn hướng thử sau lượt 8 và 16. Lần cuối xử lý ngưỡng phân loại. Điểm kiểm tra chéo (CV) trên 455 dòng phát triển dùng để ra quyết định. Hệ thống giữ riêng 114 dòng để đánh giá sau khi chốt mô hình. Macro-F1 là trung bình điểm F1 của hai lớp, càng cao càng tốt.

| Mốc nên mở trên web | Agent dự kiến làm gì? | Kết quả đo được |
|---|---|---|
| Sau lượt 8 | Thử thêm Logistic Regression, kỳ vọng biến thể mới đạt ít nhất 0,970. | Biến thể mới tốt nhất đạt 0,972370. Đạt kỳ vọng. |
| Sau lượt 16 | Chuyển sang SVC, kỳ vọng biến thể mới đạt ít nhất 0,972. | Biến thể mới tốt nhất chỉ đạt 0,970988. Hụt kỳ vọng. |
| Kết thúc | Chọn cấu hình tốt nhất đã thử. | Giữ SVC ở lượt 10 với CV 0,973305. Trên tập kiểm tra, dự đoán đúng **110/114 dòng**, macro-F1 **0,961911**. |

**Điểm đáng chỉ trên màn hình.** SVC cũ vẫn dẫn đầu, nhưng dự báo về các SVC mới đã hụt. Python đối chiếu đúng các biến thể mới để người xem nhận ra khi lời giải thích của GPT nhầm hai kết quả này.

Phiên thật tốn **0,002218 USD** trong trần **0,036 USD**. Gói mô hình tải về tái tạo đúng cả bốn chỉ số và ma trận nhầm lẫn khi dự đoán lại trên CSV đã bỏ nhãn và đảo cột. [Kiểm tra mô hình tải về](087-studio-release.md)

Ngoài phiên mẫu, [kiểm thử trên trình duyệt](084-studio-product-review.md) đã đi qua luồng tải CSV với GPT mô phỏng và huấn luyện ML thật. Khi [mô phỏng lỗi API sau lượt 8](076-studio-reliability-and-recovery.md), web ghi phiên bị gián đoạn và vẫn mở được tám kết quả đã đo.

### 1.2. Khi áp cùng cách chọn ngưỡng, feedback còn giúp tìm mô hình tốt hơn không?

Khi [tính lại kết quả tuần 10](075-repository-and-evidence-review.md) với cùng quy tắc chọn ngưỡng phân loại, lợi thế của nhánh có feedback giảm từ **0,07837 xuống 0,00259**. Vì vậy, ở [lần đối chứng đầu tuần](079-five-methods-studio-holdout.md), cả năm phương pháp dùng chung quy tắc này, tám cấu hình mở đầu, danh sách 40 ứng viên, cách chia dữ liệu và giới hạn 24 lượt. Ba bộ dữ liệu mới × ba cách chia × năm phương pháp cho **45 phiên**.

Hai nhánh GPT‑5 mini đều biết các cấu hình đã thử. Nhánh có feedback thấy thêm điểm CV và kết quả dự báo trước. Python cũng dùng thứ hạng CV để xếp các lượt còn lại ở nhánh này. Vì vậy, phép so đo tác dụng của cả cách lập kế hoạch và phân bổ lượt.

| Macro-F1 trên tập kiểm tra | Mammographic Mass | Indian Liver Patient | Chess | Trung bình |
|---|---:|---:|---:|---:|
| Random Search | 0,7964 | 0,5725 | **0,9922** | 0,7870 |
| Optuna TPE | 0,7983 | 0,5869 | 0,9916 | 0,7923 |
| Theo luật | 0,7893 | 0,5926 | 0,9916 | 0,7912 |
| GPT ẩn feedback | **0,8053** | 0,5926 | 0,9916 | **0,7965** |
| GPT có feedback (079) | 0,7893 | 0,5926 | 0,9916 | **0,7912** |

**Vì sao có feedback lại thua?** GPT ưu tiên cấu hình đang dẫn đầu ở cả 18/18 lần quyết định, giống cách chọn theo luật. Hai nhánh GPT hòa sáu ca và chênh lệch tập trung ở cả ba ca Mammographic Mass. Ví dụ, ở lần chia 137, [nhánh có feedback](../artifacts/studio_five_methods/cases/mammographic_137/feedback/selection.json) ưu tiên Logistic Regression cả hai lần, đạt 0,7862. [Nhánh ẩn](../artifacts/studio_five_methods/cases/mammographic_137/blind/selection.json) thử được biến thể Random Forest thứ tư và đạt 0,8021. Bám sát mô hình đang dẫn đầu đã khiến Agent bỏ lỡ phương án tốt hơn trong ca này.

### 1.3. Đã thử cải thiện theo những hướng nào?

| Vấn đề cần xử lý | Thay đổi đã thử | Kết quả và điều rút ra |
|---|---|---|
| Cách xếp lịch dễ khiến Agent lặp lại lựa chọn đang dẫn đầu. | [Cho GPT tự chọn từng cấu hình](080-direct-feedback-development.md) trong hai nhóm tám lượt tiếp theo. | Trên 9 ca phát triển, có feedback tăng trung bình 0,00043, thắng 2, hòa 5, thua 2. Tăng quyền lựa chọn chưa đủ. |
| Khó biết việc sửa kế hoạch có ích ở đâu khi hai nhánh đã chạy khác nhau từ đầu. | [Giữ nguyên 16 lượt đầu](081-matched-feedback-plan-revision.md), cho sửa tối đa hai vị trí trong cùng kế hoạch tám lượt cuối. | Có feedback thay được ứng viên tốt hơn ở 10/15 lần đổi, so với 5/15 khi ẩn. Nhưng mô hình cuối hòa 8 ca, thua 1 ca. Ứng viên tốt hơn có thể vẫn bị loại ở bước chọn cuối. |
| Một ứng viên có triển vọng có thể bị loại chỉ vì thứ hạng CV. | [Cho Agent đề cử trước một ứng viên](082-feedback-nominated-finalist.md) để so trực tiếp với mô hình dẫn đầu trên phần dữ liệu riêng. | Bản 082 có feedback đạt 0,79565, hơn nhánh ẩn 0,79043. Tuy nhiên, [079 trên cùng chín ca](083-studio-079-vs-082.md) đạt **0,81854**. Vì vậy giữ 079. |
| Chỉ trả về một mô hình sẽ bỏ qua khả năng các mô hình sửa lỗi cho nhau. | [Thử kết hợp dự đoán](085-feedback-and-stacking.md). Sau khi thử ghép cố định và gán trọng số, dùng một mô hình học cách kết hợp, gọi là stacking. | Đây là bản 085. Kết quả xác nhận trên dữ liệu mới ở mục dưới. |

Hai thử nghiệm đầu dùng dữ liệu phát triển để tìm cách sửa. Các đợt sau dùng bộ dữ liệu khác nhau, vì vậy chỉ so điểm giữa các phương pháp chạy trên cùng bộ và cùng cách chia.

### 1.4. Kết quả mới nhất và quyết định giữ bản 079

Ở bản 085, GPT chọn bốn họ mô hình sau lượt 8 và được đổi lựa chọn sau lượt 16. Sau lượt 24, Logistic Regression học cách phối hợp dự đoán của các mô hình thuộc bốn họ cuối. Mỗi dự đoán dùng để học cách phối hợp được tạo trên dòng mà mô hình thành viên chưa dùng để huấn luyện.

Sau khi [so 54 phương án trên 78 ca phát triển](../artifacts/feedback_stack_development/screen.json), em chốt cách kết hợp rồi mới đánh giá trên **12 bài toán khác** gồm 8 bộ từ PMLB và 4 bộ tạo bằng scikit-learn. Mỗi bài có ba cách chia, mỗi cách chạy sáu phương pháp, tổng cộng **216 phiên**.

Do [GPT‑5 mini trả lỗi 404 khi bắt đầu đợt này](085-feedback-and-stacking.md), cả ba nhánh GPT đều chạy bằng GPT‑5.4 nano. Trong hai nhánh 085, chỉ thông tin GPT được xem khi lập kế hoạch thay đổi. Python vẫn huấn luyện và kết hợp mô hình ở cả hai nhánh.

| Phương pháp | Macro-F1 trung bình trên 36 ca kiểm tra |
|---|---:|
| **085 kết hợp mô hình, có feedback** | **0,950736** |
| 079 đang dùng trên web, có feedback | 0,950163 |
| Theo luật | 0,950163 |
| Optuna TPE | 0,949844 |
| 085 kết hợp mô hình, ẩn feedback | 0,948076 |
| Random Search | 0,947700 |

- **Feedback giúp bản 085 đến đâu?** Trung bình tăng **0,00266**, thắng 15, hòa 9, thua 12 ca. Riêng bài Radial đóng góp khoảng 77% mức tăng. Kết quả chưa ổn định giữa các bài toán.
- **Có nên thay 079 trên web?** Bản 085 chỉ tăng **0,00057** và tốt hơn trên **7/12 bộ**. Mức này chưa đạt hai yêu cầu đặt trước là tăng ít nhất 0,002 và tốt hơn trên ít nhất 8/12 bộ. Đợt này chỉ có đối chứng ẩn feedback cho 085.

[Điểm từng bài toán](../artifacts/feedback_stack_validation/study_summary.json) · [Tiêu chí và kiểm tra độ ổn định](085-feedback-and-stacking.md)

**Ví dụ khi thầy hỏi feedback đã thay đổi quyết định nào.** Trên Page Blocks, sau 16 lượt, hai biến thể KNN chỉ đạt CV 0,84154 và 0,83333. [Agent giữ ba họ cây và thay KNN bằng SVC](../artifacts/feedback_stack_validation/page_blocks_42/feedback/search_after_16.json). Khi giữ nguyên 16 lượt đầu và [chạy lại tám lượt cuối theo kế hoạch cũ](../artifacts/feedback_stack_validation/revision_replay/page_blocks_42.json), số dự đoán sai trên 500 dòng là 17. Đổi kế hoạch giảm còn **13 lỗi**, macro-F1 tăng từ **0,90955 lên 0,92965**. Đây là kiểm tra bổ sung sau thí nghiệm. Trong [10 ca Agent đổi hướng](../artifacts/feedback_stack_validation/revision_replay/summary.json), 6 ca tốt hơn, 1 hòa và 3 kém hơn.

## 2. Những vấn đề

- **Giải thích được quyết định và cải thiện điểm là hai kết quả cần đo riêng.** Khi [đối chiếu 108 quyết định của 079](086-review-studio-079.md), có 25/36 lời giải thích sau lượt 16 nêu rõ vì sao giữ hoặc đổi hướng, 8 còn yếu và 3 sai hoặc bỏ sót. Dù vậy, cả 36 phiên đều chạy cùng thứ tự cấu hình, chọn cùng mô hình và ngưỡng như phương pháp theo luật. Phần chấm lời giải thích có AI hỗ trợ và được thực hiện sau khi đã biết kết quả.
- **GPT từng nhầm mô hình tốt nhất toàn phiên với mô hình tốt nhất vừa thử.** Python đã tách hai kết quả và kiểm tra trạng thái dự báo trước khi chạy tiếp. Khi [thử lại hai ca từng sai](078-studio-verified-feedback.md), GPT xác định đúng cả hai. Phần diễn giải bằng lời vẫn cần đối chiếu với số đo.

## 3. Kế hoạch tuần sau

- Thử trọn quy trình bằng một CSV mới, từ chọn nhãn đến dùng mô hình tải về. Kiểm tra người dùng lần đầu có đọc được lý do và kết quả ở mốc 16 hay không.
- Rà lại slide và demo theo phản hồi dùng thử. Diễn tập bằng phiên đã lưu và chuẩn bị video dự phòng cho buổi báo cáo cuối dự kiến tuần sau.

**Câu kết khi trình bày** · Em đã chỉ ra được một số trường hợp feedback làm Agent đổi kế hoạch và giảm lỗi. Trên toàn bộ phép thử, mức tăng còn phụ thuộc vào dữ liệu. Vì vậy em giữ bản hiện tại trên web và trình bày kết quả thử nghiệm kết hợp mô hình riêng.
