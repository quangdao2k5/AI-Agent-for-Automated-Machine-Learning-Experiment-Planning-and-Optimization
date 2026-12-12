# Nghiên cứu liên quan và Định vị đề tài (Literature Review & Positioning)

Tài liệu này tổng hợp tình hình nghiên cứu trong nước và quốc tế liên quan đến Tối ưu hóa siêu tham số (HPO), Học máy tự động (AutoML) và các Tác tử mô hình ngôn ngữ lớn (LLM Agents) cho khoa học dữ liệu; qua đó chỉ rõ các khoảng trống nghiên cứu (research gaps) và xác định tính mới, đóng góp của đề tài.

---

## 1. Bản đồ công nghệ và Các hướng tiếp cận chính

Trong bài toán xây dựng và tối ưu hóa luồng học máy (ML pipeline) cho dữ liệu dạng bảng, các nghiên cứu trên thế giới hiện nay được phân thành **bốn nhóm tiếp cận chính**:

```mermaid
flowchart TD
    subgraph G1["Nhóm 1: Black-box HPO truyền thống"]
        RS["Random Search<br/>(Bergstra & Bengio, 2012)"]
        BO["Bayesian Optimization / TPE<br/>(Optuna - Akiba et al., 2019)"]
    end

    subgraph G2["Nhóm 2: Hệ thống AutoML toàn diện"]
        AS["Auto-sklearn 1.0 & 2.0<br/>(Feurer et al., 2015, 2020)"]
        FL["FLAML<br/>(Wang et al., 2021)"]
    end

    subgraph G3["Nhóm 3: LLM hỗ trợ Bayesian Optimization"]
        LLAMBO["LLAMBO<br/>(Zheng et al., ICML 2024)"]
    end

    subgraph G4["Nhóm 4: Autonomous ML Code Agents"]
        MLB["MLAgentBench<br/>(Huang et al., ICML 2024)"]
        DI["Data Interpreter<br/>(Hong et al., ACL 2025)"]
    end

    subgraph OURS["Đề tài: Evidence-based ML Planning Agent"]
        AGENT["Agent lập kế hoạch dựa trên bằng chứng<br/>(Không gian hành động đóng, Ngân sách nhỏ N ≤ 20)"]
    end

    G1 -.->|"Chỉ nhìn điểm số scalar<br/>Mù chẩn đoán ngữ nghĩa"| AGENT
    G2 -.->|"Tối ưu dựa trên thống kê<br/>Không có lập luận nhân quả"| AGENT
    G3 -.->|"Chỉ chỉnh tham số số liên tục<br/>Không đổi họ mô hình / tiền xử lý"| AGENT
    G4 -.->|"Sinh mã tự do dễ crash, leak dữ liệu<br/>Khó đối chứng khoa học sòng phẳng"| AGENT
```

---

### 1.1. Nhóm 1: Tối ưu hóa siêu tham số hộp đen (Black-box HPO)

* **Các công trình tiêu biểu:**
  * **Random Search** (*Bergstra & Bengio, JMLR 2012*): Chứng minh việc lấy mẫu ngẫu nhiên trên các phân phối tham số hiệu quả hơn Grid Search về cả thời gian lẫn khả năng khám phá không gian nhiều chiều.
  * **Bayesian Optimization & TPE (Optuna)** (*Akiba et al., KDD 2019*; *Bergstra et al., NeurIPS 2011*): Xây dựng mô hình xác suất đại diện (Surrogate Model) như Gaussian Process hoặc Tree-structured Parzen Estimator (TPE) nhằm cân bằng giữa khám phá (exploration) và khai thác (exploitation).
* **Đặc điểm:** Tối ưu hóa dựa trên toán học xác suất chặt chẽ; hiệu quả đã được chứng minh khi ngân sách thử nghiệm đủ lớn ($N \ge 100$).
* **Giới hạn kỹ thuật:**
  * **Mù chẩn đoán ngữ nghĩa (Semantic Diagnostic Blindness):** Coi toàn bộ pipeline là hàm số hộp đen $f(\theta) \to y$ (chỉ nhận về duy nhất một con số vô hướng như F1-score hoặc Validation Loss). Thuật toán hoàn toàn không biết mô hình đang bị quá khớp (overfitting — khoảng cách Train/CV F1 lớn), lớp thiểu số bị dự đoán sai hàng loạt (lệch ma trận nhầm lẫn), hay thuật toán tối ưu chưa hội tụ (Convergence Warning).
  * **Hiệu quả thấp khi ngân sách nhỏ (Sample-inefficiency at low budget):** Khi $N \le 20$, TPE mới chỉ vừa hoàn thành các lượt khởi tạo ngẫu nhiên ban đầu ($n_{\text{startup\_trials}} = 5$) và chưa tích lũy đủ mật độ điểm để ước lượng phân phối một cách tin cậy.
  * **Tính giải thích bằng không (Zero Interpretability):** Không thể trả lời câu hỏi *"Tại sao lại chọn cấu hình này?"* hay *"Quyết định này dựa trên hiện tượng gì trong dữ liệu?"*.

---

### 1.2. Nhóm 2: Các hệ thống AutoML toàn diện (Full AutoML Frameworks)

* **Các công trình tiêu biểu:**
  * **Auto-sklearn 1.0 & 2.0** (*Feurer et al., NeurIPS 2015, TPAMI 2020*): Kết hợp Bayesian Optimization với Meta-learning (trích xuất đặc trưng meta-features từ các bộ dữ liệu trong quá khứ để warmstart) và Ensemble Selection.
  * **FLAML** (*Wang et al., MLSys 2021*): Tối ưu hóa hiệu quả về mặt chi phí tính toán (Cost-effective HPO), ưu tiên thử nghiệm các mô hình nhẹ trước khi nâng dần độ phức tạp.
* **Đặc điểm:** Tự động hóa trọn gói từ tiền xử lý, lựa chọn mô hình đến ghép mô hình (ensembling).
* **Giới hạn kỹ thuật:**
  * Hoạt động dựa trên quy luật thống kê tổng hợp và meta-features toán học cố định.
  * Không có khả năng lập luận nguyên nhân - kết quả (causal reasoning) linh hoạt theo từng bước thực nghiệm như một chuyên gia ML (ví dụ: phát hiện dữ liệu có outlier $\to$ thay thế StandardScaler bằng RobustScaler; phát hiện mất cân bằng lớp gây hại $\to$ bật class_weight="balanced").

---

### 1.3. Nhóm 3: LLM hỗ trợ Bayesian Optimization (LLM-assisted HPO)

* **Các công trình tiêu biểu:**
  * **LLAMBO** (*Zheng et al., ICML 2024*): Đưa thông tin bài toán dạng ngôn ngữ tự nhiên vào LLM để thực hiện *Zero-shot Warmstarting* (đề xuất các điểm khởi tạo tốt) và đóng vai trò mô hình đại diện hỗ trợ Bayesian Optimization trong không gian số thực.
  * **Chat-HPO** (*various preprints, 2023–2024*): Dùng giao diện hội thoại để tiếp nhận yêu cầu tinh chỉnh tham số của người dùng.
* **Đặc điểm:** Tận dụng tri thức nền (prior knowledge) của LLM về các khoảng giá trị tham số hợp lý của từng thuật toán ML.
* **Giới hạn kỹ thuật:**
  * Chỉ tập trung vào việc tinh chỉnh các biến số liên tục (continuous hyperparameters) cho một mô hình cố định (chủ yếu là XGBoost hoặc LightGBM).
  * **Chưa giải quyết bài toán lập kế hoạch đa cấp (multi-level hierarchical planning):** Chuyển đổi linh hoạt giữa các họ mô hình khác nhau (Linear, Tree, Ensemble, Kernel, Instance-based) kết hợp với các chiến lược tiền xử lý có điều kiện dựa trên chẩn đoán thực tế.

---

### 1.4. Nhóm 4: Autonomous ML Code Agents (Tác tử sinh mã tự do)

* **Các công trình tiêu biểu:**
  * **ReAct** (*Yao et al., ICLR 2023*): Khung kiến trúc kết hợp Suy luận (Reasoning) và Hành động (Acting) theo vòng lặp tương tác với môi trường.
  * **MLAgentBench** (*Huang et al., Stanford, ICML 2024*): Đánh giá các LLM Agent trong môi trường sandbox, cho phép LLM tự do đọc dữ liệu, viết mã Python và chạy thực nghiệm để giải quyết các bài toán Kaggle / nghiên cứu ML.
  * **Data Interpreter** (*Hong et al., ACL 2025*): Tác tử khoa học dữ liệu với khả năng lập kế hoạch theo đồ thị phân cấp và tích hợp công cụ động.
* **Đặc điểm:** Rất linh hoạt, có thể tự do sáng tạo mã nguồn mới và thử nghiệm bất kỳ thư viện nào.
* **Giới hạn kỹ thuật chí mạng:**
  * **Tỷ lệ lỗi (failure rate) và ảo giác (hallucination) cao:** Việc để LLM tự do sinh mã Python dẫn đến các lỗi cú pháp (SyntaxError), lỗi phiên bản gói, hoặc mô hình không thể hội tụ.
  * **Nguy cơ rò rỉ dữ liệu (Data Leakage):** LLM sinh mã tự do rất dễ mắc lỗi tiền xử lý dữ liệu sai quy chuẩn (ví dụ fit scaler trên toàn bộ dữ liệu trước khi chia fold, hoặc rò rỉ nhãn từ tập kiểm tra).
  * **Thiếu khả năng đối chứng khoa học sòng phẳng (Apples-to-apples comparison):** Do không gian tìm kiếm không bị giới hạn (unconstrained code search), rất khó để đánh giá một cách công bằng xem năng lực suy luận của Agent hơn hay kém các giải thuật chuẩn như Optuna hay Random Search.
  * **Chi phí tài nguyên và thời gian khổng lồ:** Mỗi vòng lặp sinh và sửa mã tiêu tốn hàng nghìn tokens và thời gian chạy không thể kiểm soát trước.

---

## 2. Bảng phân loại và So sánh tính năng (Taxonomy Table)

| Tiêu chí so sánh | Black-box HPO (Optuna / Random Search) | Full AutoML (Auto-sklearn / FLAML) | LLM-assisted BO (LLAMBO) | Autonomous Code Agents (MLAgentBench) | **Đề tài của chúng ta (Evidence-based Agent)** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Bản chất tín hiệu phản hồi** | Điểm số scalar duy nhất ($y$) | Điểm số scalar ($y$) + Meta-features | Điểm số scalar ($y$) | Văn bản tự do / Traceback lỗi code | **Chẩn đoán đa chiều** (Train-CV gap, Confusion Matrix, log hội tụ, thời gian) |
| **Không gian hành động** | Miền số học / Danh mục tham số | Pipeline đa tầng (xác định bằng toán học) | Miền số thực (cho 1 model cố định) | Mã nguồn Python không giới hạn | **Không gian đóng có kiểm định** (Registry 8 model + Preprocessing + Schema + Validator) |
| **Độ tin cậy thực thi & An toàn dữ liệu** | Rất cao | Rất cao | Cao | Thấp (thường xuyên crash code, dễ data leakage) | **Tuyệt đối an toàn** (Pipeline Builder tự động ghép, fit nghiêm ngặt trong fold train) |
| **Cơ chế suy luận & Ra quyết định** | Toán học xác suất (Surrogate Model) | Tối ưu hóa thống kê + Meta-learning | LLM đề xuất điểm khởi đầu số học | LLM suy luận tự do (ReAct) | **Quy trình khoa học chuẩn:** Quan sát $\to$ Giả thuyết $\to$ Hành động $\to$ Kỳ vọng $\to$ Dự phòng |
| **Tính giải thích (Interpretability)** | Hộp đen hoàn toàn | Hộp đen | Thấp | Có (nhưng dài dòng, thiếu cấu trúc) | **Minh bạch 100%**: Lưu vết toàn bộ chuỗi lập luận nguyên nhân - kết quả |
| **Khả năng đối chứng sòng phẳng** | Chuẩn mực | Khép kín theo framework | Chuẩn mực | Rất khó so sánh công bằng | **Công bằng tuyệt đối**: Cùng runner, cùng fold, cùng seed, cùng search space |
| **Hiệu quả ở ngân sách nhỏ ($N \le 20$)** | Chậm (mới xong giai đoạn khởi tạo) | Trung bình (phụ thuộc meta-data cũ) | Khá (nhờ warmstart) | Không tối ưu (tốn token/thời gian) | **Trọng tâm đề tài**: Khai thác tri thức chuyên gia của LLM để tìm lời giải hợp lý sớm |

---

## 3. Các khoảng trống nghiên cứu (Research Gaps)

Từ việc khảo sát các công trình trên, đề tài xác định **ba khoảng trống nghiên cứu trọng tâm**:

1. **Khoảng trống về phản hồi chẩn đoán ngữ nghĩa trong tối ưu hóa:** HPO truyền thống bị giới hạn bởi mục tiêu vô hướng ($y$), bỏ qua toàn bộ thông tin phong phú của quá trình huấn luyện (chênh lệch train-validation, độ nhạy của từng lớp, cảnh báo thuật toán). Chưa có nhiều nghiên cứu đánh giá xem việc cung cấp các phản hồi chẩn đoán này cho LLM Agent có giúp cải thiện chất lượng chuỗi thử nghiệm hay không.
2. **Khoảng trống về tính kỷ luật và độ an toàn của LLM Agent trong ML:** Các nghiên cứu Agent hiện đại thiên về cho Agent tự do viết mã (code generation), dẫn đến tỉ lệ lỗi cao, rò rỉ dữ liệu và không thể đối chứng khoa học. Thiếu các thiết kế dung hòa: **Agent có quyền tự do lập luận và chọn chiến lược, nhưng hành động bị ràng buộc bởi một không gian kiểm định nghiêm ngặt (Constrained & Validated Action Space).**
3. **Khoảng trống về phương pháp luận bóc tách khoa học (Ablation Rigor):** Nhiều bài báo tuyên bố LLM Agent "thông minh" nhưng không chứng minh được sự thông minh đó đến từ đâu: đến từ tri thức tĩnh học trước của LLM, đến từ việc thử mò ngẫu nhiên bằng ngôn ngữ, hay thực sự đến từ năng lực suy luận thích nghi theo phản hồi (closed-loop reasoning).

---

## 4. Định vị và Đóng góp của đề tài (Novelty & Positioning)

Trước câu hỏi *"Đề tài làm có gì khác, cải tiến hay chỉ đi làm lại?"*, nghiên cứu này được định vị rõ ràng thông qua **bốn đóng góp then chốt**:

### 1. Không làm lại giải thuật tối ưu toán học — Tập trung vào Lập kế hoạch thực nghiệm dựa trên bằng chứng (Evidence-based Experiment Planning)
* Đề tài **không** cố gắng phát minh một thuật toán tối ưu số học để cạnh tranh với Bayesian Optimization khi chạy hàng trăm lượt.
* Đề tài **cải tiến** cách tiếp cận bài toán bằng việc đưa **tư duy chẩn đoán của chuyên gia khoa học dữ liệu** vào Agent:
  * Không chỉ nhìn $F_1 = 0.78$, Agent phân tích: *Train $F_1 = 1.0$, CV $F_1 = 0.74 \implies$ Mô hình Decision Tree đang bị overfitting nghiêm ngặt.*
  * Từ đó Agent đưa ra giả thuyết và hành động có căn cứ: *Cần giới hạn độ sâu hoặc chuyển sang mô hình ngẫu nhiên hóa (Random Forest) kèm tinh chỉnh tham số điều chuẩn.*

### 2. Thiết kế Không gian hành động có kiểm định (Constrained & Validated Action Space)
* Khắc phục hoàn toàn nhược điểm chết người của các Agent sinh mã tự do (MLAgentBench): loại bỏ hoàn toàn lỗi cú pháp, lỗi crash mã và triệt tiêu nguy cơ rò rỉ dữ liệu.
* Kiến trúc gồm 3 lớp độc lập: **Registry** (định nghĩa 8 họ mô hình, tham số, tiền xử lý) $\to$ **Validator** (kiểm định tính tương thích, miền giá trị, giới hạn bộ dữ liệu) $\to$ **Pipeline Builder** (tự động ghép thành scikit-learn Pipeline chuẩn).
* Nhờ thiết kế này, lần đầu tiên một LLM Agent có thể thi đấu **hoàn toàn sòng phẳng và công bằng (strictly apples-to-apples)** với Optuna và Random Search trên cùng một vạch xuất phát.

### 3. Tối ưu hóa trong chế độ Ngân sách nhỏ ($N \le 20$)
* Trong các ứng dụng thực tế (dữ liệu lớn, chi phí huấn luyện cao), việc chạy hàng trăm thử nghiệm như Optuna đòi hỏi là điều bất khả thi.
* Đề tài tập trung kiểm chứng giả thuyết: *Trong ngân sách cực nhỏ ($N \le 20$), liệu tri thức chuyên gia của LLM kết hợp với phản hồi chẩn đoán có giúp hội tụ về các cấu hình mô hình hợp lý nhanh hơn các phương pháp thống kê hộp đen hay không?*

### 4. Phương pháp luận bóc tách khoa học nghiêm ngặt (Scientific Ablation Framework)
* Để trả lời minh bạch câu hỏi *"Liệu Agent có thực sự suy luận hay chỉ tung xúc xắc qua văn bản?"*, đề tài xây dựng ma trận đánh giá đối chứng gồm **5 phương pháp trên cùng 1 hệ thống**:
  1. **Random Search**: Đối chứng ngẫu nhiên (không có trí tuệ).
  2. **Optuna TPE**: Đối chứng trí tuệ hộp đen thống kê.
  3. **Rule-based Agent**: Đối chứng bằng các luật heuristic cố định của chuyên gia.
  4. **LLM Agent không feedback (Open-loop)**: Đo lường đóng góp của tri thức tĩnh sẵn có trong LLM.
  5. **LLM Agent có đầy đủ feedback (Closed-loop)**: Đo lường giá trị thực sự của vòng lặp suy luận thích nghi.

---

## 5. Tài liệu tham khảo chính (Key References)

1. **Bergstra, J., & Bengio, Y. (2012).** Random search for hyper-parameter optimization. *Journal of Machine Learning Research (JMLR)*, 13(2).
2. **Akiba, T., Sano, S., Yanase, T., Ohta, T., & Koyama, M. (2019).** Optuna: A next-generation hyperparameter optimization framework. *Proceedings of the 25th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining (KDD 2019)*.
3. **Feurer, M., Klein, A., Eggensperger, K., Springenberg, J., Blum, M., & Hutter, F. (2015).** Efficient and robust automated machine learning. *Advances in Neural Information Processing Systems (NeurIPS 2015)*.
4. **Feurer, M., et al. (2020).** Auto-sklearn 2.0: Hands-free AutoML via meta-learning. *Journal of Machine Learning Research (JMLR)*.
5. **Wang, C., et al. (2021).** FLAML: A fast and lightweight AutoML library. *Proceedings of Machine Learning and Systems (MLSys 2021)*.
6. **Zheng, H., et al. (2024).** Large Language Models to Enhance Bayesian Optimization (LLAMBO). *International Conference on Machine Learning (ICML 2024)*. arXiv:2302.03119.
7. **Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023).** ReAct: Synergizing reasoning and acting in language models. *International Conference on Learning Representations (ICLR 2023)*.
8. **Huang, Q., Vora, J., Liang, P., & Leskovec, J. (2024).** MLAgentBench: Evaluating Language Agents on Machine Learning Experimentation. *International Conference on Machine Learning (ICML 2024)*.
9. **Hong, S., et al. (2025).** Data Interpreter: An LLM Agent For Data Science. *Findings of the Association for Computational Linguistics: ACL 2025*. arXiv:2402.18679.
10. **Zhou, Y., et al. (2024).** Large Language Models for Automated Machine Learning: A Survey. *IEEE Transactions on Artificial Intelligence*.
