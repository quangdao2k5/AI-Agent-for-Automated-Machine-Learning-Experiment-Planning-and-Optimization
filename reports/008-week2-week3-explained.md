# 008 — Giải thích kết quả tuần 2–3 và nền tảng cho Agent

**Ngày:** 2026-10-02  
**Liên quan roadmap:** tuần 2–3, chuẩn bị tích hợp Agent tuần 4  
**Trạng thái:** hoàn thành báo cáo tuần và tài liệu giải thích dựa trên mã nguồn, bằng chứng đã lưu

## Kết quả chính

Sau tuần 2–3, hệ thống đã nhận được một cấu hình ML, kiểm tra tính hợp lệ, tự huấn luyện/đánh giá và lưu kết quả. Hai phương pháp Random Search và Optuna TPE đã tự đề xuất cấu hình và chạy hết một phiên 20 lượt qua cùng bộ thực thi.

Bằng chứng sau rà soát ngày 29/09/2026: **108 test đạt**, **40/40 thực nghiệm pilot thành công** trên Breast Cancer, seed 42. Hai phương pháp cùng có best macro-F1 CV **0,973763**. Ngày 02/10/2026 là ngày biên soạn báo cáo này; không có lượt train, test hoặc gọi API mới trong đầu việc viết báo cáo.

Tuần 2 tạo bộ thực thi và kết quả phản hồi. Tuần 3 tạo cơ chế tìm kiếm tự động và các đối chứng. Tuần 4 sẽ đưa LLM vào vai trò chọn bước tiếp theo, sử dụng kết quả mà bộ thực thi đã cung cấp.

## Công việc và quyết định

### 1. Phân biệt model ML, bộ đề xuất và LLM

**Model ML** học từ dữ liệu để dự đoán nhãn: chẳng hạn dự đoán một mẫu Breast Cancer thuộc lớp lành tính hay ác tính. Các thuật toán đã có trong scikit-learn; việc của project là chọn cấu hình, huấn luyện và đo kết quả của chúng.

**Bộ đề xuất** chọn experiment tiếp theo: dùng model nào, tham số gì, xử lý dữ liệu thế nào. Random Search và Optuna đang đảm nhận vai trò này. Sau này LLM cũng đảm nhận vai trò đó, nhưng cần đưa ra quan sát, giả thuyết và kế hoạch dựa trên bằng chứng.

**LLM** gọi qua API để xử lý thông tin và đưa ra đề xuất. Python ánh xạ cấu hình đã được chấp nhận sang model thư viện và thực thi. Các model ML của phạm vi này chạy CPU; không có yêu cầu GPU.

Ví dụ: “thử Random Forest, 200 cây, `min_samples_leaf=5`” là quyết định của bộ đề xuất. Huấn luyện 200 cây và tính macro-F1 là trách nhiệm của bộ chạy thực nghiệm.

### 2. Một experiment và một session là gì?

Một **experiment** là một cấu hình pipeline được đánh giá trên toàn bộ ba CV fold. Cấu hình bao gồm model, hyperparameters, preprocessing, class weight, dataset và seed. Thay model hoặc preprocessing cũng tạo ra một experiment khác.

Một **session** là một chuỗi experiment của một phương pháp, trên một dataset và một seed, với ngân sách cố định. Pilot hiện tại có 20 lượt mỗi session. Mỗi experiment thành công thường gồm ba lần fit tương ứng ba fold; 20 lượt không có nghĩa chỉ huấn luyện model 20 lần.

Hai baseline cùng bắt đầu bằng Logistic Regression `C=1.0`, median imputation, standard scaling, không class weight. Lượt đầu tính trong ngân sách; còn 19 lượt để tìm kiếm tiếp.

### 3. Luồng chạy tổng thể

```mermaid
flowchart TD
    A[Snapshot dữ liệu đã kiểm tra] --> B[Chia development và test theo group]
    B --> C[Development: giữ cố định 3 CV fold]
    B --> T[Test giữ riêng để đánh giá cuối]
    C --> D[Bộ đề xuất chọn cấu hình]
    D --> E[Kiểm tra và bổ sung defaults, chống trùng]
    E -->|Hợp lệ| F[Runner: preprocessing, fit, chấm điểm trên 3 fold]
    E -->|Sai hoặc trùng| R[Ghi lý do, từ chối và retry có giới hạn]
    R --> D
    F --> G[Lưu metrics, trạng thái, lỗi và thời gian]
    G --> H[Phản hồi cho bộ đề xuất, cập nhật incumbent]
    H -->|Còn ngân sách| D
    H -->|Hết ngân sách| I[Kết thúc phiên, tổng hợp và vẽ đồ thị]
```

`incumbent` là cấu hình thành công có điểm CV tốt nhất đã quan sát. Test không có mũi tên quay về bộ đề xuất: kết quả test không được dùng để chọn bước tìm kiếm tiếp theo.

### 4. Tuần 2: xây bộ thực thi đáng tin cậy

#### Chia dữ liệu và giữ test riêng

Dữ liệu được chia thành development khoảng 80% và test khoảng 20%. Phần development được chia tiếp thành ba CV fold. Mỗi lần đánh giá, huấn luyện trên hai fold và đo điểm trên fold còn lại; lặp lại để mỗi mẫu development được đánh giá đúng một lần.

Các dòng có feature giống hệt nhau được đặt cùng group. Khi chia tập, toàn bộ group nằm cùng phía để tránh model gặp một bản sao trong train và một bản sao khác trong validation/test. Group được tạo từ feature, không dùng nhãn để quyết định nhóm.

Các phương pháp dùng chung chỉ số chia tập đã lưu theo seed. Như vậy, khác biệt điểm số ít bị lẫn với việc một phương pháp tình cờ nhận tập validation dễ hơn.

#### Preprocessing phải học trong train fold

Imputation, scaling và encoding cũng học thông tin từ dữ liệu. Ví dụ median imputation cần tính trung vị; standard scaling cần tính trung bình và độ lệch chuẩn. Nếu tính trước trên cả development rồi mới chia fold, thông tin của validation đã tham gia quá trình huấn luyện.

Pipeline hiện tại fit các phép biến đổi trong train fold, sau đó dùng chúng để biến đổi validation. Cột số được impute rồi scale tùy cấu hình; cột phân loại được impute và one-hot encode. Category mới ở validation được xử lý theo cơ chế bỏ qua category không biết.

#### Registry, schema và validator có vai trò khác nhau

| Thành phần | Câu hỏi nó trả lời | Ví dụ |
| --- | --- | --- |
| Schema | Một cấu hình/kết quả phải có những trường gì? | `model_id`, `hyperparameters`, `preprocessing`, `seed` |
| Registry | Hệ thống cho phép chọn thành phần và giá trị nào? | Random Forest có `n_estimators` trong 100/200/400 |
| Validator | Đề xuất cụ thể có tuân thủ các quy tắc đó không? | Từ chối KNN có `class_weight="balanced"` |

Danh mục đã được chốt trước đây; tuần 2 triển khai cách đọc danh mục và kiểm tra cấu hình lúc chạy. Ví dụ LLM đề xuất một model không tồn tại hoặc đưa tham số Random Forest sang Logistic Regression sẽ bị từ chối trước khi fit.

Kiểm tra cả kiểu dữ liệu cũng cần thiết: chuỗi `"1.0"` và số `1.0` khác nhau; `True` không được nhận như tham số số. Với Random Forest, `max_features=1` là một feature, còn `max_features=1.0` là tỷ lệ toàn bộ feature. Hệ thống phải phân biệt đúng.

Tham số bỏ trống được bổ sung theo defaults trong registry. Vì vậy `C` bỏ trống và `C=1.0` là cùng cấu hình hiệu lực, được nhận diện là trùng trong một session.

#### Tám model tạo ra những hướng thử khác nhau

| Model | Đặc điểm giúp hiểu lựa chọn |
| --- | --- |
| Logistic Regression | Ranh giới phân loại tuyến tính; `C` điều chỉnh regularization |
| Decision Tree | Quy tắc phân nhánh; depth và số mẫu lá giúp kiểm soát độ phức tạp |
| Random Forest | Kết hợp nhiều cây; có thể thay số cây, depth, leaf và số feature xét |
| Extra Trees | Kết hợp nhiều cây với cách tạo phân nhánh ngẫu nhiên hơn |
| HistGradientBoosting | Bổ sung cây tuần tự; learning rate, số vòng và leaf ảnh hưởng quá trình học |
| SVC với RBF | Ranh giới phi tuyến; `C` và `gamma` ảnh hưởng mức độ linh hoạt |
| KNN | Dự đoán theo láng giềng; số láng giềng, khoảng cách và scaling có ý nghĩa |
| GaussianNB | Mô hình xác suất với giả định phân phối/quan hệ giữa feature; có `var_smoothing` |

Bảng này giúp hình dung các hướng quyết định. Model phù hợp với dataset nào phải được kiểm tra bằng kết quả thực nghiệm; không suy ra model nào luôn tốt hơn từ tên thuật toán.

#### Runner và kết quả phản hồi

Runner dựng pipeline, thực hiện CV và trả điểm từng fold, trung bình/độ lệch chuẩn, điểm train, balanced accuracy, confusion matrix, thời gian và trạng thái. Điểm train/CV cùng lỗi theo lớp cung cấp bằng chứng cho bước reasoning sau này.

Ví dụ điểm train cao hơn CV nhiều có thể gợi ý overfit. Đó là một giả thuyết để thử điều chỉnh độ phức tạp và quan sát kết quả tiếp theo; khoảng chênh điểm tự nó không chứng minh nguyên nhân.

### 5. Tuần 3: tự động chọn và chạy nhiều experiment

**Random Search** lấy mẫu model từ tám lựa chọn, rồi lấy tham số trong miền của model đó và chọn preprocessing. Tham số khai báo thang log được lấy mẫu theo thang log. Sau lượt khởi đầu chung, cách chọn không thích nghi theo điểm các lượt trước.

**Optuna TPE** sử dụng các cấu hình và điểm đã quan sát để định hướng đề xuất tiếp theo. Nó được phép chọn model, preprocessing và tham số tương ứng, cùng action space với Random Search. Các tham số của model chưa chọn không được đưa sang model khác.

Optuna hiện dùng năm startup trial thành công trước giai đoạn TPE. Khi không có lỗi, các lượt 1–5 tạo dữ liệu ban đầu; lượt 6 trở đi có thể sử dụng TPE. Nếu có trial lỗi, mốc này có thể đến muộn hơn. Trial LR đầu cũng phải chứa đầy đủ cấu hình để Optuna học đúng từ điểm của nó.

Giao diện chung gồm ba thao tác:

- `propose(history, budget_remaining)`: đề xuất cấu hình tiếp theo.
- `observe(result)`: nhận kết quả của lượt vừa hoàn tất.
- `reject(config, reason)`: biết đề xuất bị từ chối trước khi thực thi.

Session điều phối toàn bộ vòng lặp. Mỗi lượt được đề xuất tối đa ba lần nếu sai/trùng. Hết retry thì ghi lượt lỗi, không fit và không tạo cấu hình LR giả. Experiment đã chạy nhưng lỗi/timeout cũng tốn một lượt; incumbent giữ nguyên nếu không có kết quả tốt hơn.

Với Optuna, kết quả thành công được ghép đúng trial và điểm đo. Trial lỗi hoặc bị từ chối đóng ở trạng thái FAIL; không gán F1=0. Một model được đo điểm 0 và một model không chạy được là hai loại thông tin khác nhau.

### 6. Vì sao cần lưu phiên và timeout?

Mỗi session có `results.jsonl`: mỗi dòng là một kết quả có cấu trúc, dễ đọc lại theo thứ tự. `session.json` ghi dataset, seed, ngân sách, trạng thái, phiên bản dependency và hash dữ liệu/split/registry/mã nguồn.

`run_id` phân biệt những lần chạy cùng dataset/method/seed. Nếu nối 20 kết quả mới vào 20 kết quả cũ, đồ thị có thể trông như một phiên 40 lượt và vi phạm ngân sách so sánh. Hiện tại hệ thống từ chối ghi vào phiên đã tồn tại.

Timeout mặc định 120 giây là quy tắc thực thi chung. Worker chạy riêng; khi quá hạn, hệ thống dừng và thu hồi worker rồi ghi trạng thái timeout. Deadline bao phủ khởi tạo worker, preprocessing, fit và metrics. Thời gian ghi nhận vì vậy không chỉ là thời gian fit model.

Các lỗi summary chứa thống kê test, kiểu tham số, trial Optuna, nối log và timeout đã được phát hiện/sửa trong đợt review. [Báo cáo 007](007-week2-week3-code-review.md) lưu đầy đủ từng lỗi và bằng chứng kiểm tra.

### 7. Đọc kết quả pilot như thế nào?

Điểm của Logistic Regression lượt đầu, lấy từ log pilot thực tế:

| Chỉ số | Giá trị |
| --- | ---: |
| Macro-F1 validation fold 1 | 0,971509 |
| Macro-F1 validation fold 2 | 0,985965 |
| Macro-F1 validation fold 3 | 0,963815 |
| Trung bình macro-F1 CV | 0,973763 |
| Độ lệch chuẩn giữa ba fold | 0,009182 |
| Trung bình macro-F1 train | 0,987012 |

Macro-F1 tính F1 của từng lớp rồi lấy trung bình, để cả hai lớp có trọng số ngang nhau. **0,9738 không phải accuracy 97,38%**. Độ lệch chuẩn ở bảng là độ dao động giữa ba fold của một experiment, không phải độ lệch chuẩn giữa ba lần chạy seed hay khoảng tin cậy.

`best-so-far` là điểm CV tốt nhất tính tới mỗi lượt. Ví dụ minh họa: nếu ba lượt có điểm 0,80 → 0,75 → 0,84, đường best-so-far là 0,80 → 0,80 → 0,84. Nó cho thấy phương pháp cải thiện nghiệm tốt nhất nhanh tới đâu trong cùng ngân sách.

Pilot thực tế sau sửa:

| Phương pháp | Lượt thành công | Model thực sự được chọn | Best@5/10/20 |
| --- | ---: | ---: | ---: |
| Random Search | 20/20 | 7 trong 8 | 0,973763 ở cả ba mốc |
| Optuna TPE | 20/20 | 8 trong 8 | 0,973763 ở cả ba mốc |

Danh mục mở tám model không bắt buộc mỗi phiên chọn hết tám model. Cả hai phương pháp giữ nghiệm LR đầu, nên đồ thị best-so-far phẳng. Kết quả xác nhận các phiên hoạt động và ghi log đúng; chưa đủ để kết luận hai phương pháp ngang nhau trên dataset khác hoặc Agent có lợi thế.

### 8. Liên hệ với trọng tâm reasoning và planning

Giả sử một experiment Random Forest có điểm train cao và CV thấp hơn nhiều. **Ví dụ kế hoạch chưa thực thi:** LLM tham chiếu đúng experiment đó, nêu giả thuyết overfit, giữ preprocessing và tăng `min_samples_leaf` từ 1 lên 5, rồi kiểm tra CV có cải thiện không. Nếu không cải thiện, nó cần cập nhật giả thuyết hoặc chọn hướng khác.

Tuần 2–3 đã cung cấp nơi thực thi hành động và nguồn bằng chứng. Khi tích hợp tuần 4, LLM cần nhận summary development, action space, lịch sử và ngân sách; trả quan sát có tham chiếu, giả thuyết, hành động và kế hoạch có điều kiện. Kiểm tra tham chiếu bằng chứng/memory sẽ được hoàn thiện theo tuần 4–5.

Registry/validator kiểm soát cấu hình có thể chạy. Chất lượng lập luận còn cần đánh giá riêng: số liệu trích dẫn có đúng không, hành động có liên quan đến giả thuyết không, kết quả mới có khiến kế hoạch thay đổi không. Project không đặt điều kiện phải thắng Optuna để được xem là thành công.

## Đầu ra

- Bản ngắn để gửi thầy: [tuần 2](weekly/WEEK_02.md), [tuần 3](weekly/WEEK_03.md).
- Mã nguồn: [data manager](../src/data_manager.py), [registry](../src/registry.py), [schemas](../src/schemas.py), [validator](../src/validator.py), [pipeline](../src/pipeline_builder.py), [runner](../src/runner.py).
- Tìm kiếm: [proposer interface](../src/proposer.py), [Random Search](../src/proposers/random_search.py), [Optuna](../src/proposers/optuna_search.py), [session](../src/session.py), [storage](../src/storage.py).
- Hướng dẫn chạy và cấu trúc repo: [README](../README.md). Quy tắc đánh giá: [giao thức hiện hành](../docs/EVALUATION_PROTOCOL.md).

## Kiểm tra và bằng chứng

**Bổ sung ngày 04/10/2026:** đối chiếu hai log Adult local, mỗi log có 10 kết quả thành công. Đã bổ sung hoạt động pilot Adult vào báo cáo tuần 3 và bản gộp tuần 2–3. Đây là log trước sửa lỗi, không có session manifest của phiên bản mới; review chỉ chạy lại pilot trên Breast Cancer. Không dùng điểm pilot Adult cũ để kết luận chất lượng baseline sau sửa.

| Mốc | Bằng chứng | Cách sử dụng trong báo cáo |
| --- | --- | --- |
| Nghiệm thu tuần 2 | [Báo cáo 005](005-experiment-runner.md): 65 test, 8 model chạy trên Breast Cancer | Số liệu tại mốc tuần 2; đọc ghi chú đính chính đầu báo cáo |
| Rà soát tuần 2–3 | [Báo cáo 007](007-week2-week3-code-review.md), [verification.json](../artifacts/review_week2_3/verification.json), [log test](../artifacts/review_week2_3/tests.log): 108 test | Bằng chứng cập nhật sau sửa lỗi |
| Pilot mới | [Tổng hợp](../artifacts/review_week2_3/pilot/pilot_results.json), [trial Optuna](../artifacts/review_week2_3/pilot/optuna_trials.json) | Hai phiên 20 lượt; trial/params/score đã được đối chiếu |
| Điểm LR minh họa ở trên | [Log Random Search](../artifacts/review_week2_3/pilot/sessions/breast_cancer/random_search/seed_42/review_20260929/results.jsonl), experiment `09b25b40c2ed` | Điểm đo thực tế, làm tròn khi trình bày |
| Đường cong best-so-far | [Đồ thị pilot](../artifacts/review_week2_3/pilot/pilot_best_so_far.png) | Quan sát nghiệm tốt nhất theo số lượt |

Đợt biên soạn này đối chiếu báo cáo cũ với mã nguồn và artifact; kiểm tra mẫu ba mục, số ý và liên kết file. Không chạy lại benchmark để tạo thêm số liệu cho báo cáo.

## Hạn chế và việc chưa làm

Pilot mới chỉ có Breast Cancer và seed 42; chưa tính test score. Các điểm trên là validation dùng tìm kiếm. Đánh giá tổng quát hóa của cấu hình cuối và benchmark nhiều dataset/seed thuộc tuần 7–8.

Adult đã được chạy pilot và xem điểm CV ở tuần 2–3, nên là benchmark đã khảo sát. Giao thức hiện hành ghi rõ giới hạn này; không dùng kết quả Adult tiếp tục chỉnh prompt. Pilot Optuna cũ trước sửa giữ làm lịch sử, không thay bằng chứng baseline hiện hành.

Có chạy test đồng thời trong một phần pilot mới, nên thời gian pilot chỉ phục vụ chẩn đoán vận hành. Timeout đã kiểm tra bằng worker chặn có kiểm soát; review chưa chạy lại SVC dài trên Adult. Chưa đo peak memory.

Tích hợp API LLM, schema reasoning, chi phí token, kiểm tra tham chiếu bằng chứng và resume có khôi phục trạng thái còn nằm ở các bước tiếp theo. Log phiên hiện tại đã có metrics/trạng thái, nhưng chưa có quyết định reasoning từ LLM để phân tích.

## Bước tiếp theo

1. **Tuần 4:** tích hợp LLM vào giao diện proposer; đưa summary development, lịch sử và action space vào đầu vào, nhận cấu hình cùng giả thuyết/kế hoạch.
2. **Nghiệm thu tuần 4:** chạy hết phiên Agent 10 experiment trên Breast Cancer, có quyết định và kết quả lưu lại, không cần sửa tay giữa các lượt.
3. **Tuần 5:** hoàn thiện feedback/memory, kiểm tra căn cứ theo log và tiếp tục phiên gián đoạn có khôi phục trạng thái.
