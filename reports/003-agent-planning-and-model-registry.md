# 003 — Trọng tâm lập kế hoạch và danh mục 8 model

**Ngày:** 26/09/2026  
**Liên quan roadmap:** tuần 1 — thiết kế Agent và không gian hành động  
**Trạng thái:** hoàn thành điều chỉnh tài liệu thiết kế; chưa triển khai registry, validator hoặc Agent.

## Kết quả chính

Đã điều chỉnh phạm vi từ ba model sang tám model cho bản đánh giá chính, đồng thời mô tả chu trình quan sát → giả thuyết → hành động → kết quả → cập nhật kế hoạch. Bản 2–3 model chỉ là bước tích hợp đầu tiên.

## Công việc và quyết định

- Theo yêu cầu người dùng, xác định reasoning và lựa chọn experiment tiếp theo là trọng tâm; cấu hình máy không quyết định hướng nghiên cứu.
- Chọn Logistic Regression, Decision Tree, Random Forest, Extra Trees, HistGradientBoosting, SVC, KNN và GaussianNB để có các giả định/hành vi học khác nhau.
- Định nghĩa miền tham số dự kiến, các hành động được phép và điều kiện tương thích.
- Tách giới hạn hành động bằng registry/schema/validator khỏi việc diễn giải kết quả. Cấu hình hợp lệ không bảo đảm giả thuyết đúng.
- Yêu cầu căn cứ tham chiếu số liệu đã quan sát, giả thuyết kiểm chứng được và kế hoạch có điều kiện; sau mỗi experiment phải cập nhật theo kết quả thật.
- Giữ ngân sách 20 lượt là dự kiến cho bài toán ngân sách nhỏ; chưa khẳng định đủ để đánh giá toàn diện tám model. Mọi mở rộng mốc ngân sách phải chốt trước benchmark.
- Giữ cùng tập cấu hình hợp lệ cho Random Search, Optuna và Agent.

## Đầu ra

- [Thiết kế Agent và registry](../docs/AGENT_DESIGN.md): tài liệu thiết kế chính.
- [Roadmap cập nhật](../ROADMAP.md): mục tiêu, checklist runner/baseline/Agent và phân tích chuỗi quyết định.
- [Quy ước làm việc](../AGENTS.md): lưu trọng tâm và yêu cầu danh mục đa dạng cho các lần làm việc sau.
- [Dataset](../docs/DATASETS.md): ưu tiên giá trị đánh giá; thời gian chạy phục vụ lịch và chỉ số chi phí.

## Kiểm tra và bằng chứng

- Đối chiếu nhóm mô hình với [tài liệu supervised learning của scikit-learn](https://scikit-learn.org/stable/supervised_learning.html).
- Tham khảo trực tiếp tài liệu [HistGradientBoostingClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html), [SVC](https://scikit-learn.org/stable/modules/generated/sklearn.svm.SVC.html), [GaussianNB](https://scikit-learn.org/stable/modules/generated/sklearn.naive_bayes.GaussianNB.html) để xây phạm vi tham số dự kiến.
- Kiểm tra tài liệu hiện hành đã thay yêu cầu ba model bằng registry tám model; báo cáo 001 giữ nội dung lịch sử và dẫn tới quyết định thay thế.
- Đây là rà soát thiết kế/tài liệu. Chưa có kiểm tra runtime, kết quả train hoặc lời gọi LLM.

## Hạn chế và việc chưa làm

- Tám model là lựa chọn thiết kế ban đầu, không phải con số đủ đã được chứng minh. Random Forest/Extra Trees có quan hệ gần nhau.
- Miền tham số, preprocessing tương thích và cấu hình fit cố định phải được đối chiếu với phiên bản thư viện khi triển khai.
- Chưa viết validator và chưa kiểm tra tình huống model/parameter/metric không tồn tại.
- Chưa chốt rubric chi tiết hoặc chạy ablation; không thể khẳng định hiệu quả reasoning chỉ từ thiết kế.
- Chưa thay đổi trạng thái checklist triển khai thành hoàn thành.

## Bước tiếp theo

1. Chốt schema cấu hình và trạng thái thực nghiệm, cùng các điều kiện tương thích.
2. Chuẩn bị dữ liệu và triển khai runner/registry theo thứ tự roadmap.
3. Thêm baseline dùng cùng không gian tìm kiếm trước khi đánh giá Agent.
