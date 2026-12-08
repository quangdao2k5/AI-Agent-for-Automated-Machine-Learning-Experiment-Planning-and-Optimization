# Đề cương cập nhật — Project 3

**Tên đề tài:** AI Agent for Automated Machine Learning Experiment Planning and Optimization

## Bài toán và mục tiêu

Xây dựng một AI Agent lập kế hoạch thực nghiệm cho phân loại nhị phân trên dữ liệu bảng. Sau mỗi experiment, Agent nhận kết quả và chẩn đoán, đưa ra giả thuyết rồi lựa chọn experiment tiếp theo trong một không gian hành động được giới hạn.

Mục tiêu nghiên cứu: đánh giá mức độ LLM Agent sử dụng feedback và lịch sử thực nghiệm để đưa ra chuỗi quyết định có căn cứ khi ngân sách số lần thử nhỏ; so sánh với Random Search và Optuna TPE để đặt kết quả vào bối cảnh các phương pháp đã có; đồng thời đo chi phí, độ tin cậy và khả năng truy vết quyết định.

## Câu hỏi nghiên cứu

1. Agent đưa ra quyết định có căn cứ (quan sát bằng chứng, lập giả thuyết, cập nhật kế hoạch) ở mức nào, và kết quả thực tế đạt được nằm ở đâu so với Random Search và Optuna?
2. Cung cấp feedback kết quả tạo khác biệt gì so với Agent không nhận feedback và bộ đề xuất theo luật?
3. Agent cập nhật giả thuyết sau khi experiment thất bại hoặc trái kỳ vọng ra sao?

## Phạm vi và đóng góp dự kiến

- Tám model: Logistic Regression, Decision Tree, Random Forest, Extra Trees, HistGradientBoosting, SVC, KNN, GaussianNB.
- Bốn loại hành động chính: đổi model, chỉnh hyperparameter, thay numeric preprocessing, thay class weighting khi được hỗ trợ.
- Một Agent, registry/schema/validator, experiment runner dùng chung và lịch sử có cấu trúc.
- Một bộ phát triển và ba bộ đánh giá, lấy dữ liệu UCI; không yêu cầu GPU. Các model ML chạy CPU, LLM gọi API.
- Giới hạn tên/miền tham số bằng chương trình; kết luận khoa học của LLM vẫn phải kiểm chứng.
- Chưa đưa deep learning, tự sinh mã tùy ý, multi-agent, RAG hay fine-tuning vào phạm vi chính.

Optuna và AutoML đã hỗ trợ tìm kiếm thích nghi, chọn model và ghi kết quả. Project không coi những khả năng này là mới; trọng tâm là kiểm chứng cách dùng chẩn đoán/lịch sử để lập kế hoạch. Xem [tổng quan tài liệu](RELATED_WORK.md).

## Kiến trúc dự kiến

```mermaid
flowchart TD
    A[Dữ liệu phát triển và thống kê] --> B[Trạng thái cùng lịch sử]
    R[Registry model và hành động] --> C[Bộ lập kế hoạch]
    B --> C
    C --> D[Kiểm tra cấu hình và tham chiếu bằng chứng]
    D --> E[Pipeline và experiment runner]
    E --> F[Metrics, chẩn đoán, lỗi và chi phí]
    F --> G[Lưu experiment và đối chiếu giả thuyết]
    G --> B
    G --> H[Chọn cấu hình theo validation khi hết budget]
    H --> I[Đánh giá test cuối cùng]
```

Đầu vào: dataset, metric, action space, budget. Đầu ra mỗi bước: quan sát có căn cứ, giả thuyết, cấu hình, kỳ vọng và kế hoạch có điều kiện. Đầu ra cuối: cấu hình tốt nhất theo validation, lịch sử quyết định, bảng kết quả/chi phí và model được huấn luyện lại.

## Đánh giá và đầu ra

So sánh năm phương pháp trên cùng không gian pipeline, dữ liệu và budget. Chỉ số chính là macro-F1; xem best-so-far tại mốc 5/10/20 lượt, test score cuối, thời gian và chi phí API. Phân tích ba lần lặp và các ca thành công/thất bại. Không đặt điều kiện bắt buộc Agent phải thắng Optuna.

Chi tiết: [giao thức đánh giá](EVALUATION_PROTOCOL.md), [thiết kế Agent](AGENT_DESIGN.md), [dataset](DATASETS.md) và [roadmap](../ROADMAP.md).

Sản phẩm cuối dự kiến gồm mã nguồn, cấu hình tái lập, log/artifact, báo cáo thực nghiệm và demo. Đến hết tuần 6 đã có runner 8 model, đủ năm phương pháp so sánh, memory/feedback/resume, bước refit/test và bản mã/giao thức đóng băng. Pilot tích hợp trên Breast Cancer đã chạy đầy đủ, gồm test cuối; benchmark chính trên Adult, Credit Default và Spambase thuộc tuần 7, chưa thực hiện trong đợt này.
