# 039 — Chẩn đoán điểm yếu của Agent sau benchmark v2

**Ngày:** 2026-11-16  
**Phạm vi:** phân tích log/code offline; chưa sửa policy Agent hoặc chạy thử phiên bản mới.

## Kết quả chính

Có điểm yếu cụ thể cần sửa; không thể chỉ giải thích rằng dataset khó. Tuy nhiên chưa xác nhận nguyên nhân nhân quả bằng thực nghiệm đối chứng và chưa chứng minh bản sửa cải thiện test.

## Công việc và quyết định

1. **Tập trung tìm kiếm quá sớm.** Blood seed 42 dùng 13/21 lượt cho Random Forest, 6 cho LR, 1 HGB, 1 Extra Trees: chỉ 4/8 model. KC2 seed 137 dùng 13/20 lượt cho LR. Feedback có thể khiến Agent tiếp tục khai thác một hướng quá lâu; đây là giả thuyết từ quỹ đạo, không phải kết luận mọi tập trung đều sai.
2. **Không kiểm tra lại giả định class weight.** Blood seed 42: sau LR ban đầu, toàn bộ 20 cấu hình đều balanced. Seed 137: 19/21 balanced, hai cấu hình còn lại là baseline và GaussianNB (không hỗ trợ class weight). Chưa đủ bằng chứng để mang lựa chọn tốt của LR sang mọi model. Không suy ra balanced luôn kém.
3. **Lãng phí vào cấu hình khác tên nhưng cùng ý nghĩa.** Blood có 4 feature, không missing. Seed 42 lượt 8 và 11 đổi RF max_features sqrt → log2; cả hai tương ứng 2 feature, cùng CV 0,68735. Duplicate checker cấu hình danh nghĩa không ngăn được trường hợp này. Mean/median imputation khi không missing cũng không tạo phép thử dữ liệu khác. Cần đối chiếu pipeline trước khi gộp, không gộp mọi trường hợp chỉ vì cùng score.
4. **CV tốt chưa chuyển thành test tốt.** Blood seed 42 Agent CV 0,69268/test 0,57380, bản không feedback CV 0,68573/test 0,66996. Seed 137 Agent CV 0,67774/test 0,52246. Đây là dấu hiệu cần kiểm tra độ ổn định của chọn cấu hình. Chưa đủ để kết luận riêng overfitting, distribution shift hay lỗi split. `get_best_so_far` hiện chọn mean CV cao nhất; chưa có bước xác nhận ứng viên trên folds mới trong development. Prompt v4 còn cấm repeat CV/change folds, nên thêm xác nhận cần protocol mới.
5. **Bảng ablation có ảnh hưởng hạ tầng.** Blood seed 2026 bản không feedback chỉ có LR ban đầu (API gián đoạn) nhưng test 0,60593, cao hơn Agent 0,57654. Không được diễn giải hàng trung bình thành “không feedback tối ưu tốt hơn ở mọi seed”. Giữ ca lỗi trong thống kê, đồng thời trình bày độ hoàn tất và paired analysis.

## Hướng cải thiện đề xuất — chưa kiểm chứng

- Đầu tiên bổ sung memory về độ phủ model, số lượt không cải thiện, những giả định chưa kiểm tra; yêu cầu Agent giải thích khi tiếp tục một nhóm đã thử nhiều. Thử policy khám phá trước rồi tinh chỉnh, vẫn để LLM chọn và lập kế hoạch; so với bản hiện hành trên development.
- Chuẩn hóa cấu hình tương đương theo metadata và registry, xử lý chung cho các phương pháp, có kiểm thử tính tương đương. Không dùng test score để xác định equivalence.
- Kiểm tra paired balanced/null trên cùng một cấu hình phù hợp khi giả định đó chưa được kiểm chứng; không mặc định bỏ balanced vì nhìn thấy bảng test này.
- Thử xác nhận vài ứng viên đầu trên additional development folds trước chọn cuối. Áp cùng quy tắc cho các phương pháp khi so sánh; hạch toán thêm ML/CPU. Không chỉ trừ std tùy ý rồi tuyên bố đã xử lý overfitting.
- Khóa bản sửa trên dữ liệu phát triển rồi đánh giá trên dữ liệu/outer splits tách riêng. Test cũ đã xem nên chỉ làm chẩn đoán, không dùng để chọn quy tắc giúp bảng cũ đẹp hơn. Chưa chọn tăng giá LLM hoặc tăng cap làm giải pháp đầu tiên.

## Đầu ra, kiểm tra và bằng chứng

[Thống kê 9 quỹ đạo Agent](../artifacts/main_benchmark_v2/planning_diagnostic.json), [bảng 45 kết quả và log](../artifacts/main_benchmark_v2/RESULTS.md), [memory/protocol hiện hành](../scripts/grounded_runtime_v4/runtime.py), [quy tắc chọn incumbent](../src/storage.py).

Kiểm tra bằng cách lấy đúng retained prefix v2, đếm model/class_weight và đối chiếu selected CV/test. Blood có 599 mẫu development, 4 feature numeric, phân bố lớp 456/143, không missing theo dataset_summary lưu trong phiên seed 42. Không gọi thêm API, không sửa kết quả benchmark.

Căn cứ nghiên cứu cho rủi ro tối ưu quá mức tiêu chí chọn model: [Cawley & Talbot, JMLR 2010](https://www.jmlr.org/beta/papers/v11/cawley10a.html). Nguồn giải thích khả năng overfit tiêu chí model selection, không chứng minh nguyên nhân của riêng Blood trong dự án. Các phương án policy ở trên là thiết kế đề xuất của dự án, chưa phải kết quả đã xác nhận.

## Hạn chế và bước tiếp theo

Chưa kiểm tra lại dự đoán từng mẫu hoặc chẩn đoán split sâu, nên chưa khẳng định toàn bộ pipeline không có lỗi. Ưu tiên thí nghiệm nhỏ kiểm tra khám phá và cấu hình tương đương, sau đó mới xét xác nhận CV và benchmark phiên bản mới. Chất lượng bản sửa phải được đo, không cam kết sẽ thắng TPE.
