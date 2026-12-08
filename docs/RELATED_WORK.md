# Tổng hợp công trình liên quan và khác biệt của đề tài

**Cập nhật:** 24/10/2026. Tổng hợp theo hướng tiếp cận từ các nguồn nghiên cứu ở cuối tài liệu; đối chiếu với hệ thống đã triển khai trong repo.

## 1. Các hướng đã có và điểm khác của ta

| Hướng tiếp cận đã có | Người ta đã làm được | Ta làm khác ở đâu? |
| --- | --- | --- |
| **Tối ưu HPO/AutoML** — Optuna, auto-sklearn, FLAML [1–3] | Tự tìm cấu hình, lựa chọn model/pipeline theo metric và ngân sách. Các hệ thống có thể dùng lịch sử đánh giá, meta-learning, ensemble hoặc chiến lược tìm kiếm xét chi phí, tùy công cụ. | Ta đặt **quyết định từng bước** thành đầu ra cần đánh giá: dùng căn cứ nào, giả thuyết gì, hành động có phù hợp không, kỳ vọng có đạt và kế hoạch có được sửa theo feedback không. Không chỉ báo cấu hình tốt nhất và F1. |
| **LLM hỗ trợ thuật toán tối ưu** — tiêu biểu LLAMBO [4] | Đưa kiến thức LLM, mô tả bài toán và lịch sử đánh giá vào các bước tối ưu như khởi tạo, tạo ứng viên và mô hình thay thế dự đoán chất lượng cấu hình. | LLM của ta **đề xuất trực tiếp một experiment từ chẩn đoán ML và kế hoạch trước**, kèm giả thuyết, kỳ vọng và kế hoạch có điều kiện. Repo không triển khai pipeline surrogate/acquisition của LLAMBO. |
| **Agent có reasoning và phản hồi** — ReAct; agent thực nghiệm trong MLAgentBench [5–6] | Đã có reasoning–action–observation, cập nhật kế hoạch và lưu quá trình. MLAgentBench còn có reflection, kế hoạch nghiên cứu, fact-check và phân tích lỗi lập kế hoạch. | Ta chuyên biệt hóa cho **phân loại dữ liệu bảng trong registry tám model**, với claim số liệu có cấu trúc được **Python kiểm tra bằng kết quả đo**, rồi đánh giá sự nhất quán giữa căn cứ–giả thuyết–cấu hình–feedback. Hành động thực thi là cấu hình được kiểm tra, thay cho quyền sửa/chạy mã tùy ý của agent tham chiếu MLAgentBench. |

Đây là tổng hợp và đối chiếu của project, không phải bảng xếp hạng công cụ. Khác biệt với nhóm AutoML nằm ở **trọng tâm quyết định và đánh giá quá trình**; khác biệt với agent đã có reasoning nằm ở **phạm vi ML được kiểm soát và cơ chế kiểm chứng cụ thể**.

“Black-box optimization” nói về hàm mục tiêu được đánh giá mà không cần biết dạng hàm/gradient [4], không có nghĩa mọi hệ thống trước đều giấu quá trình hoặc không có lịch sử. Vì vậy, **chỉ thêm lời giải thích hoặc hiển thị các bước chưa đủ tạo khác biệt với các agent đã có**.

## 2. Phần ta tập trung xây dựng và bằng chứng hiện có

**Đầu ra trọng tâm là hồ sơ quyết định có thể đối chiếu với thực nghiệm:**

```text
Số đo/chẩn đoán → giả thuyết → hành động + kỳ vọng
    → kiểm tra cấu hình/claim → chạy ML → kết quả thật → cập nhật kế hoạch
```

| Phần ta tập trung | Cơ chế cụ thể | Minh chứng để mở khi trình bày |
| --- | --- | --- |
| **Đối chiếu lý do với hành động và kết quả** | Lưu context, giả thuyết, cấu hình, kỳ vọng trước khi chạy và outcome sau khi chạy; đọc cả quyết định tiếp theo. | [Chuỗi lượt 2–4 trong demo](DEMO_WEEKS_04_06.md#minh-chứng-trọng-tâm-agent-lập-kế-hoạch-và-điều-chỉnh-qua-feedback): Agent nghi RF overfit, giảm độ sâu/tăng số mẫu ở lá; gap giảm nhưng CV cũng giảm. [Request/output/outcome thật](../artifacts/demo_week456/week6_turn03_evidence.json). |
| **Kiểm chứng số liệu bằng chương trình** | `validate_evidence()` đối chiếu `{experiment_id, metric, value}` với metric có trong context. Tách phép kiểm tra số liệu khỏi lời tự nhận xét của LLM. | [Audit tuần 6](../artifacts/week6/pilot_v1/sessions/breast_cancer/llm_agent/seed_42/audit.json): 13 claim của quyết định thực thi được kiểm tra. [Mã kiểm tra](../src/llm/memory.py). |
| **Kiểm soát hành động thực thi** | Registry/schema/validator giới hạn model, miền tham số và cấu hình hợp lệ; kiểm tra trùng trước ML. | [Hai đề xuất trùng thực tế bị từ chối](../artifacts/demo_week456/week6_rejected_proposals.json) · [Registry](../configs/experiment_space.json) · [Validator](../src/validator.py). |
| **Đánh giá chất lượng kế hoạch và vai trò feedback** | Rubric xét căn cứ, giả thuyết, sự phù hợp của cấu hình, cập nhật kế hoạch và phân bổ lượt; có biến thể không nhận feedback. | [Rubric](REASONING_RUBRIC.md) · [Pilot năm phương pháp](../artifacts/week6/pilot_v1/summary.csv). Đã chạy pilot, chưa hoàn tất chấm mẫu/benchmark để kết luận lợi ích feedback. |

**Giới hạn cần nói đúng:** claim khớp số liệu không chứng minh toàn bộ lời giải thích đúng. Ca demo có cả đề xuất trùng và đổi hướng chưa giải thích đầy đủ. Cấu hình đóng giúp kiểm tra nhưng ít linh hoạt hơn tự viết mã. Các bằng chứng xác nhận cơ chế đã hoạt động, chưa xác nhận reasoning tốt ổn định hoặc hiệu năng vượt hệ thống khác.

## 3. Kết luận về phạm vi đóng góp

> Đề tài xây dựng và đánh giá Agent lập kế hoạch thí nghiệm ML trong không gian cấu hình được kiểm soát. Từng quyết định được gắn với bằng chứng đo, giả thuyết, kỳ vọng và kết quả thực thi để kiểm tra cách Agent sử dụng feedback và điều chỉnh kế hoạch. Chất lượng mô hình cuối và chi phí vẫn được đo, nhưng không phải tiêu chí thành công duy nhất.

Đóng góp ở đây là **triển khai và đánh giá một hệ thống cụ thể**. Không nhận reasoning, memory, logging hoặc feedback là phát minh mới. Chưa có đối chứng trực tiếp với auto-sklearn/FLAML/LLAMBO/agent MLAgentBench; Optuna TPE đã được tích hợp làm baseline. Tổng quan có chọn lọc này chưa xác lập tính mới so với mọi nghiên cứu đến năm 2026.

## 4. Nguồn nghiên cứu làm căn cứ

Các nguồn hỗ trợ phần tổng hợp ở mục 1; không dùng điểm số giữa các paper để so sánh với pilot của project.

1. Akiba và cộng sự, **Optuna: A Next-generation Hyperparameter Optimization Framework**, KDD 2019. [Bài báo](https://arxiv.org/abs/1907.10902). Đối chiếu abstract; [tài liệu không gian tìm kiếm](https://optuna.readthedocs.io/en/stable/tutorial/10_key_features/002_configurations.html).
2. Feurer và cộng sự, **Efficient and Robust Automated Machine Learning**, NeurIPS 2015. [Bài báo auto-sklearn](https://papers.neurips.cc/paper_files/paper/2015/hash/11d0e6287202fced83f79975ec59a3a6-Abstract.html). Đối chiếu abstract/bản ghi xuất bản.
3. Wang và cộng sự, **FLAML: A Fast and Lightweight AutoML Library**, MLSys 2021. [PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2021/03/MLSys21FLAML.pdf). Đối chiếu abstract và §1.
4. Liu và cộng sự, **Large Language Models to Enhance Bayesian Optimization**, ICLR 2024. [Bài báo LLAMBO](https://arxiv.org/html/2402.03921v2). Đối chiếu phần phương pháp, §2 và các thành phần §4–7; định nghĩa black-box objective ở §2.1.
5. Yao và cộng sự, **ReAct: Synergizing Reasoning and Acting in Language Models**, ICLR 2023. [Bài báo](https://arxiv.org/abs/2210.03629). Đối chiếu abstract về reasoning/action và cập nhật kế hoạch.
6. Huang và cộng sự, **MLAgentBench: Evaluating Language Agents on Machine Learning Experimentation**, bản arXiv v2 (2024). [Bài báo](https://arxiv.org/html/2310.03302v2). Đối chiếu §2.2 về hành động, §3.1 về kế hoạch/fact-check, §4.2 về phân tích quá trình và lỗi.

**Lịch sử điều chỉnh:** [báo cáo 017](../reports/017-literature-review-and-differences.md). Bản cũ có nhận định quá mức được giữ [riêng để truy vết](../artifacts/demo_week456/RELATED_WORK_before_20261024.md), không dùng trình bày. Xem [demo tuần 4–6](DEMO_WEEKS_04_06.md) để mở kết quả thực tế.
