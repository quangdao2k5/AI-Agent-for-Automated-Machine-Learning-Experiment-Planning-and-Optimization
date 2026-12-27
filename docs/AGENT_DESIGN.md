# Thiết kế Agent và không gian hành động

[Cách dùng Studio](RELEASE.md) · [Agent từng lượt](../reports/094-studio-default.md) · [Chấm quyết định sau lượt 16](REASONING_RUBRIC_079.md) · [Đánh giá và giới hạn](../reports/088-project-handoff.md)

## Agent trong ML Studio hiện nay

**Từ 15/12/2026**, [máy chủ](../scripts/studio_web.py) mặc định dùng [Agent kiểm chứng từng lượt](../scripts/studio_hypothesis.py) với GPT‑5.4 nano low. Cả hai chế độ đều dùng sáu trần v4, tối đa 24 cấu hình và cùng quy tắc lựa chọn bằng CV. Có thể dừng sớm khi đạt mục tiêu hoặc trước yêu cầu có thể vượt trần.

Từ 17/12/2026, [luồng CSV mới](../scripts/studio_training.py) dùng toàn bộ dữ liệu cho ba lần CV, mỗi lần ba phần. Python xếp những dòng trùng đặc trưng vào cùng một phần. Điểm hồi quy logistic tại ngưỡng 0,50 dùng để phân nhóm ngân sách. Ngưỡng để sử dụng được chọn theo CV, kể cả khi đạt mục tiêu ngay ở lượt đầu. Sau khi chốt lựa chọn, [bộ xuất](../scripts/studio_export.py) huấn luyện lại trên mọi dòng và giữ nguyên ngưỡng. [Báo cáo 103](../reports/103-studio-full-data-training.md) phân biệt quy trình này với benchmark giữ riêng tập kiểm tra.

### Kiểm chứng từng lượt

Tám lượt đầu đo tám họ mô hình. Trước mỗi lượt 9–24, Python lấy cấu hình tốt nhất của tối đa bốn họ còn phương án hợp lệ, tạo danh sách thay đổi một tham số và loại cấu hình tương đương. GPT nhận kết quả mới nhất, các lỗi dự đoán, lịch sử gần đây và danh sách này. Agent chọn một thay đổi, nêu giả thuyết và dự báo một chỉ số sẽ tăng. Studio lưu đề xuất trước khi đo.

Mỗi phép thử có hai kết quả. Để kiểm tra dự báo, Studio so cấu hình mới với cấu hình gốc tại cùng ngưỡng và cùng các phần chia CV. Để chọn mô hình, Studio tìm ngưỡng của từng cấu hình theo mục tiêu và điều kiện phụ. Kết quả đo quay lại lần chọn tiếp theo. GPT có thể chọn một mốc cũ hơn lượt vừa chạy. Văn bản về nguyên nhân vẫn là giả thuyết. [Phiên mẫu ở lượt 18](http://127.0.0.1:8765/#demo-steps/18) · [Thực nghiệm ba bộ](../reports/093-studio-three-datasets.md)

[Thử nghiệm v2](../reports/095-studio-adaptive-feedback.md) tạm chuyển họ mô hình sau ba lần không đổi ngôi và yêu cầu dự báo một loại lỗi. Điểm test trung bình giảm nên Studio tiếp tục dùng v1. [Giao diện cập nhật](../reports/096-studio-cutoff-and-error-checks.md) ghép các thay đổi cùng cấu hình gốc và tham số, hiển thị số báo nhầm và bỏ sót tại cùng ngưỡng. Phần so sánh này được tính khi đọc phiên, tách khỏi lời GPT đã ghi trước phép đo.

Phiên mới trên web kiểm tra ngân sách với mức tối đa 1.200 token đầu ra, xét mức 600 nếu cần và gửi tối đa một yêu cầu mỗi lượt. Các lần chạy nghiên cứu đã lưu vẫn dùng giới hạn ghi tại thời điểm đo.

### Theo nhóm · 079

Python đo các cấu hình ML bằng CV. Trong một phiên đủ 24 cấu hình, GPT chọn cấu hình làm mốc sau lượt 8 và 16 dựa trên các số đo đã có. Python phân bổ lượt thử biến thể. Cuối phiên mới, GPT chỉ có thể chọn trong các ngưỡng đồng hạng tốt nhất theo tiêu chí CV. Trong benchmark 079 đã lưu, GPT được chọn trong dải điểm cách mức cao nhất tối đa 0,002 khi đạt điều kiện phụ. Bộ chạy nghiên cứu dùng tập kiểm tra sau khi khóa cấu hình và ngưỡng. Phiên đạt mục tiêu sớm có thể kết thúc ngay sau Logistic Regression. [Bộ chạy nghiên cứu 079](../scripts/studio_engine.py) · [Kết quả kiểm tra web](../reports/073-interactive-ml-studio.md)

Sau mỗi nhóm cấu hình, Python xác định cấu hình dẫn đầu toàn phiên, cấu hình tốt nhất vừa đo và kết quả của kỳ vọng trước. Ví dụ, nếu GPT dự báo một biến thể Decision Tree đạt macro-F1 ≥ 0,725 thì chỉ các biến thể Decision Tree mới thử trong nhóm kế tiếp được dùng để kiểm tra dự báo. Điểm Random Forest vẫn được dùng để chọn hướng tiếp theo. Trước khi chạy tiếp, Studio kiểm tra xem GPT có nhận định đúng thứ hạng của phương án đã chọn và kết quả của kỳ vọng trước hay không. Người dùng có thể mở lại quyết định cùng số đo trong lịch sử phiên. [Mã đối chiếu](../scripts/studio_feedback.py) · [Hai quyết định đã kiểm tra](../reports/078-studio-verified-feedback.md)

Thiết kế dưới đây mô tả phiên bản tuần 2–5 dùng để xây registry và vòng lặp ban đầu. Đối chứng hai nhánh ở tuần 10 có giao thức chấm điểm riêng. [Giao thức và kết quả đối chứng](../reports/070-feedback-full-session-validation.md)

## Thiết kế ban đầu

**Ngày cập nhật:** 16/10/2026  
**Trạng thái:** tuần 2–3 đã triển khai registry/schema/validator, pipeline và runner cho 8 model, Random Search và Optuna TPE. Đã rà soát lỗi ở [báo cáo 007](../reports/007-week2-week3-code-review.md). Tuần 4 đã triển khai API client, schema quyết định, kiểm tra ID bằng chứng và vòng lặp Agent. Tuần 5 đã có memory, kiểm chứng claim số liệu và resume; xem [báo cáo 010](../reports/010-week5-memory-feedback-resume.md).

## 1. Trọng tâm của đề tài

Agent phải dùng bằng chứng từ dữ liệu và lịch sử thực nghiệm để đưa ra giả thuyết, chọn experiment tiếp theo, quan sát kết quả và cập nhật kế hoạch. Chất lượng cần đánh giá là hiệu quả của chuỗi quyết định dưới ngân sách giới hạn.

Giới hạn hành động giúp chương trình kiểm soát những gì được thực thi. Agent vẫn cần quyền lựa chọn đủ rộng giữa các họ model và các hướng can thiệp. Bản thử nghiệm tích hợp có thể dùng 2–3 model; bản đánh giá chính dự kiến có **8 model**.

Số lượng 8 là quyết định thiết kế ban đầu, không phải ngưỡng đủ đã được chứng minh. Ưu tiên khác biệt về giả định và hành vi học; không tăng danh sách bằng nhiều biến thể gần giống nhau chỉ để có số lượng lớn.

Mô hình ML chạy CPU, LLM gọi API. Không yêu cầu GPU. Đo thời gian là một chỉ số chi phí và hỗ trợ bố trí lịch thực nghiệm; cấu hình máy không phải trọng tâm nghiên cứu hay lý do mặc định để thu hẹp lựa chọn của Agent.

**Định vị theo literature review (24/10/2026):** reasoning và kế hoạch đã có ở ReAct/MLAgentBench. Đóng góp triển khai của repo tập trung vào quyết định ML trong registry đóng, kiểm chứng claim metric bằng Python và đánh giá cập nhật kế hoạch qua feedback. Không xem việc có văn bản giải thích là tính mới hoặc bằng chứng reasoning đúng. Xem [đối chiếu bài báo và minh chứng](RELATED_WORK.md).

## 2. Danh mục model cho bản đánh giá chính

| ID trong registry | Lớp triển khai | Vai trò trong không gian lựa chọn | Tham số Agent được chỉnh ban đầu |
| --- | --- | --- | --- |
| `logistic_regression` | `LogisticRegression` | Mô hình tuyến tính, đối chiếu nhu cầu tăng độ phức tạp | `C` |
| `decision_tree` | `DecisionTreeClassifier` | Một cây với độ phức tạp trực tiếp điều khiển được | `max_depth`, `min_samples_leaf` |
| `random_forest` | `RandomForestClassifier` | Tổ hợp cây dùng bagging | `n_estimators`, `max_depth`, `min_samples_leaf`, `max_features` |
| `extra_trees` | `ExtraTreesClassifier` | Tổ hợp cây với cơ chế chọn ngưỡng ngẫu nhiên hơn | `n_estimators`, `max_depth`, `min_samples_leaf`, `max_features` |
| `hist_gradient_boosting` | `HistGradientBoostingClassifier` | Boosting cây, bổ sung hướng học phi tuyến | `learning_rate`, `max_iter`, `max_leaf_nodes`, `l2_regularization` |
| `svc` | `SVC` với kernel RBF cố định | Biên phân loại phi tuyến dựa trên kernel | `C`, `gamma` |
| `knn` | `KNeighborsClassifier` | Dự đoán theo láng giềng và khoảng cách | `n_neighbors`, `weights`, `p` |
| `gaussian_nb` | `GaussianNB` | Mô hình xác suất với giả định phân phối/độc lập khác các nhóm trên | `var_smoothing` |

Các họ mô hình có trong [tài liệu supervised learning của scikit-learn](https://scikit-learn.org/stable/supervised_learning.html). Chi tiết tham số tham khảo tài liệu chính thức của [HistGradientBoostingClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html), [SVC](https://scikit-learn.org/stable/modules/generated/sklearn.svm.SVC.html) và [GaussianNB](https://scikit-learn.org/stable/modules/generated/sklearn.naive_bayes.GaussianNB.html). Khi triển khai phải đối chiếu toàn bộ registry với phiên bản thư viện được khóa trong repo.

Random Forest và Extra Trees thuộc nhóm gần nhau, không tính là hai họ hoàn toàn độc lập. GaussianNB có thể không phù hợp với một số biểu diễn dữ liệu; đó là lựa chọn cần kiểm chứng, không phải model được kỳ vọng luôn tốt. Không mặc định một model luôn thắng trên một dataset.

### Miền tham số dự kiến

| Model | Miền cho phép dự kiến |
| --- | --- |
| Logistic Regression | `C`: 0.001–100, thang log; solver cố định bởi hệ thống |
| Decision Tree | `max_depth`: 3, 5, 10, 20 hoặc null; `min_samples_leaf`: 1, 2, 5, 10, 20 |
| Random Forest / Extra Trees | `n_estimators`: 100, 200, 400; `max_depth` và `min_samples_leaf` như trên; `max_features`: `sqrt`, `log2`, 1.0 |
| HistGradientBoosting | `learning_rate`: 0.01–0.3, thang log; `max_iter`: 100, 200, 400; `max_leaf_nodes`: 7, 15, 31, 63; `l2_regularization`: 0, 0.1, 1, 10 |
| SVC | `C`: 0.01–100, thang log; `gamma`: `scale`, `auto`, 0.001, 0.01, 0.1, 1; không ước lượng probability (mặc định thư viện trong phiên bản khóa) |
| KNN | `n_neighbors`: 3, 5, 11, 21, 31; `weights`: `uniform` hoặc `distance`; `p`: 1 hoặc 2 |
| GaussianNB | `var_smoothing`: 1e-12–1e-6, thang log |

Các miền này đã được ghi trong [experiment_space.json](../configs/experiment_space.json); [catalog_check.json](../artifacts/week1/catalog_check.json) xác nhận tên tham số và defaults với scikit-learn 1.9.1. Đây chưa phải kiểm tra fit mọi cấu hình. Với KNN, số láng giềng phải không vượt số mẫu train nhỏ nhất trong các fold. Validator và pipeline builder đã được triển khai, có test hồi quy về kiểu tham số và defaults.

Các thiết lập như seed, số luồng, giới hạn thời gian, metric và folds thuộc hệ thống, Agent không được tự sửa. Cấu hình tuần 1 cố định solver lbfgs/max_iter=2000 cho Logistic Regression, tắt early stopping của HistGradientBoosting và probability estimation của SVC; các giá trị nằm trong đặc tả, riêng SVC dùng mặc định không ước lượng probability của phiên bản thư viện khóa. Seed benchmark dự kiến 42/137/2026. Xem [giao thức đánh giá](EVALUATION_PROTOCOL.md).

## 3. Các loại quyết định được phép

| Hành động | Phạm vi | Mục đích cần thể hiện trong đề xuất |
| --- | --- | --- |
| `switch_model` | Chuyển sang một model trong registry | Kiểm tra một giả thuyết về họ model/độ phức tạp |
| `tune_hyperparameters` | Chỉnh tham số thuộc schema của model hiện tại | Kiểm tra ảnh hưởng của regularization, độ phức tạp hoặc cách fit |
| `change_preprocessing` | Numeric imputation: mean/median; numeric scaling: none/standard/robust | Kiểm tra giả thuyết về biểu diễn dữ liệu |
| `change_class_weight` | none/balanced ở model có hỗ trợ đã đăng ký | Kiểm tra trade-off giữa các lớp khi metrics cho thấy vấn đề |

Categorical imputation và one-hot encoding được chuẩn hóa trong phiên bản đầu; không để Agent sáng tạo bộ mã hóa mới. Không scale các cột one-hot theo lựa chọn numeric scaling. Feature selection là mở rộng có kiểm soát trước tuần 6, không phải điều kiện để hoàn thành phiên bản đầu.

Với class weighting, cấu hình nghiệp vụ được ánh xạ sang tham số thư viện qua registry. KNN và GaussianNB không được nhận `class_weight` tùy ý. Hỗ trợ `sample_weight` là một khả năng khác, chưa được đưa vào action space này.

Mỗi bước ưu tiên một thay đổi chính để dễ đối chiếu giả thuyết. Khi đổi model, các tham số riêng của model cũ phải được thay bằng cấu hình hợp lệ của model mới. Có thể thay thêm preprocessing nếu cần, nhưng phải khai báo mọi thay đổi và không quy kết kết quả cho một thành phần duy nhất.

Đây là hướng dẫn cho Agent, không tạo hạn chế bất cân xứng cho baseline: mọi phương pháp vẫn được tiếp cận cùng tập cấu hình pipeline hợp lệ.

## 4. Thông tin Agent nhận và kế hoạch Agent tạo

### Trạng thái đầu vào

- Thông tin tổng hợp của dữ liệu phát triển: loại cột, phân bố nhãn, giá trị thiếu và scale của feature; không dùng test.
- Model/action registry, các tham số cho phép, điều kiện tương thích và ngân sách còn lại.
- Cấu hình đã thử, metrics train/CV, độ dao động giữa fold, confusion matrix, thời gian và lỗi.
- Cấu hình tốt nhất, giả thuyết đã kiểm tra và những hướng chưa thử.

### Đề xuất cho một bước

1. **Quan sát:** nêu số liệu cụ thể, tham chiếu experiment hoặc trường thống kê có thật.
2. **Giả thuyết:** diễn giải điều có thể gây kết quả, thể hiện mức độ chưa chắc chắn.
3. **Lựa chọn:** hành động và cấu hình tiếp theo; lý do ưu tiên so với một lựa chọn khác đáng cân nhắc.
4. **Kỳ vọng:** metric hoặc chẩn đoán cần đối chiếu sau khi chạy.
5. **Kế hoạch có điều kiện:** dự kiến hướng tiếp theo nếu kết quả ủng hộ hoặc không ủng hộ giả thuyết.

Chỉ thực thi một experiment rồi cập nhật kế hoạch từ kết quả thật. Kế hoạch nhiều bước là dự kiến, không chạy mù toàn bộ chuỗi đã viết. Ghi căn cứ và giả thuyết ngắn gọn có thể kiểm tra, không coi văn bản giải thích là bằng chứng truy cập quá trình suy nghĩ nội bộ của LLM.

### Ví dụ minh họa, không phải số liệu đã chạy

> Experiment E07 dùng Random Forest: macro-F1 train 0.98, CV 0.76. Chênh lệch gợi ý khả năng overfit, chưa đủ kết luận nguyên nhân. Đề xuất giữ preprocessing và model, tăng `min_samples_leaf` từ 1 lên 5. Kiểm tra CV macro-F1 và độ dao động giữa fold; không coi việc giảm gap đơn thuần là thành công nếu CV cũng giảm. Nếu kết quả ủng hộ, khảo sát tiếp độ phức tạp; nếu không, xem lại giả thuyết và cân nhắc họ model khác.

## 5. Kiểm soát hallucination bằng thực thi

Một whitelist trong prompt chưa đủ. Cần validator ở phía chương trình:

1. Model ID phải thuộc registry; không import lớp theo tên tùy ý từ phản hồi LLM.
2. Tên, kiểu và miền tham số phải khớp schema của đúng model; từ chối field không biết.
3. Kiểm tra điều kiện giữa các thành phần: kiểu đầu vào, dense/sparse, scaling và khả năng hỗ trợ class weighting.
4. Xác nhận experiment được tham chiếu tồn tại; các metric được viện dẫn khớp log trong giới hạn làm tròn.
5. Dựng đầy đủ cấu hình sau thay đổi, kiểm tra trùng và ngân sách trước khi thực thi.
6. Khi không hợp lệ, trả lỗi có cấu trúc cho Agent sửa trong số lần hữu hạn; ghi nhận cả lần sửa và chi phí. Không âm thầm đổi sang model khác.

Validator hiện ngăn model/param không hợp lệ; parser kiểm tra cấu trúc quyết định và ID experiment được tham chiếu phải có trong lịch sử. Tuần 5 đối chiếu claim số liệu có cấu trúc với metrics gốc, yêu cầu văn bản quan sát dùng căn cứ đó; chưa xác minh mọi phát biểu tự do. Nó không bảo đảm giả thuyết khoa học đúng. Chẩn đoán như overfit, thiếu feature hoặc model chưa đủ phù hợp vẫn cần được kiểm chứng qua experiment.

Trước benchmark cần thử trường hợp model ID lạ, tham số model khác, giá trị ngoài miền, cấu hình không tương thích và tham chiếu experiment không có thật. Validator cấu hình đã hoạt động; ID experiment được kiểm tra ở tuần 4; claim số liệu và reflection đã có kiểm tra tuần 5, còn tính đúng của diễn giải khoa học cần phân tích riêng.

## 6. Đánh giá khả năng lập kế hoạch

- Giữ kết quả khách quan: best-so-far, test score cuối, số lượt, thời gian và chi phí.
- So sánh với Random Search và Optuna trên cùng registry và tập cấu hình hợp lệ.
- So sánh Agent đầy đủ với phiên bản không feedback và baseline theo luật để kiểm tra giá trị của việc dùng lịch sử.
- Bổ sung phân tích chuỗi: có dùng đúng bằng chứng không, có cập nhật giả thuyết sau kết quả không, có lặp lại hướng đã thất bại mà không có lý do không?
- Xem mức độ khám phá các họ model và mức độ khai thác cấu hình tốt; số model được thử nhiều hơn tự nó không chứng minh kế hoạch tốt hơn.
- Không chấm chất lượng reasoning bằng độ dài hoặc độ thuyết phục của lời giải thích. Rubric phân tích ca cụ thể phải được chốt trước khi đọc kết quả benchmark chính.

Giữ ngân sách dự kiến 20 experiment trong roadmap như điều kiện tìm kiếm hạn chế; không yêu cầu thử đủ cả 8 model trước rồi mới cho phép tuning. Chưa khẳng định 20 lượt là đủ để so sánh toàn diện. Nếu bổ sung mốc 30/40 lượt để khảo sát độ nhạy theo ngân sách, quyết định trước benchmark, áp dụng cho mọi phương pháp và ghi thay đổi giao thức.

## 7. Triển khai theo giai đoạn

- Tuần 1: chốt registry, schema, thông tin chẩn đoán và cấu trúc quyết định.
- Tuần 2: làm runner với 2–3 model để kiểm tra tích hợp, sau đó mở đủ 8 model trước khi nghiệm thu runner.
- Tuần 3: baseline dùng toàn bộ registry, kiểm tra độ bao phủ và tính công bằng của search space.
- Tuần 4–5: Agent lập giả thuyết, chạy một bước, nhận feedback và cập nhật kế hoạch.
- Tuần 6: đóng băng schema, phạm vi hành động và rubric phân tích.
- Tuần 7–8: benchmark và phân tích giá trị của chuỗi quyết định.

Quyết định này thay thế phạm vi ba model của kế hoạch ban đầu. Lịch sử thay đổi: [báo cáo 003](../reports/003-agent-planning-and-model-registry.md).

## 8. Triển khai tuần 4

Pilot API thật đã hoàn tất 10/10 lượt; xem [báo cáo 009](../reports/009-week4-llm-agent.md). Best CV vẫn thuộc LR khởi tạo, chưa có bằng chứng Agent cải thiện baseline.

`LLMAgentProposer` sử dụng cùng `run_session` và runner của baseline. Lượt đầu LR cố định; từ lượt sau, LLM nhận thống kê development-only, lịch sử cấu hình/metrics, chi tiết các lượt gần nhất và ba quyết định đã thực thi gần nhất kèm outcome. Trường `evidence_ids` chỉ được tham chiếu ID có trong lịch sử.

Structured Outputs được sinh từ registry, gồm 8 nhánh cấu hình theo model; mọi trường quyết định đều bắt buộc. Hệ thống gắn dataset/seed/experiment ID, không để LLM thay đổi. Registry/validator tiếp tục kiểm tra miền giá trị và tổ hợp, kể cả khi phản hồi đúng JSON schema. Cấu hình trùng bị từ chối trước khi chạy.

Log quyết định và API được lưu sau mỗi bước, gồm cả đầu vào, phản hồi bị từ chối và lỗi. Ở mốc tuần 4, đây là nhật ký cho phiên đang chạy. Memory có giới hạn và resume được bổ sung ở tuần 5, mô tả bên dưới. Prompt yêu cầu cập nhật kế hoạch sau outcome; mức độ cập nhật hợp lý cần phân tích thực nghiệm, không được suy ra chỉ từ việc có trường kế hoạch.

## 9. Memory và kiểm chứng tuần 5

Thiết kế hiện hành dùng prompt `week5-v2`, bổ sung `evidence` có experiment/metric/value và `reflection` về lượt cuối. Schema từng request giới hạn ID/metric theo catalogue memory và số claim 1–6. Python đối chiếu từng claim với số liệu thực, kiểm tra so sánh với best trước đó, rồi mới cho phép chạy. Không coi văn bản giải thích hoặc một score tăng là bằng chứng giả thuyết nguyên nhân đúng.

Memory tổng hợp best, ba lượt gần nhất, giả thuyết/kế hoạch kèm outcome, lỗi, các cấu hình đã thử và ngân sách. Đây là bản tổng hợp xác định từ log, có giới hạn đầu vào; log đầy đủ vẫn được giữ. Resume nạp lại kết quả, quyết định và token, kiểm tra hợp đồng phiên; không trộn code/prompt khác phiên bản. Chi tiết và lệnh sử dụng: [MEMORY_AND_RESUME.md](MEMORY_AND_RESUME.md).

Giới hạn hiện hành: claim có cấu trúc được kiểm chứng; diễn giải tự do và độ hợp lý của giả thuyết vẫn cần phân tích. Một API request chưa nhận response trước khi process bị kill có usage không biết; một ML run chưa commit có thể phải chạy lại. Không cam kết chỉ gọi hoặc chỉ fit đúng một lần trong trường hợp này.

Nghiệm thu ở mốc tuần 5: [báo cáo 010](../reports/010-week5-memory-feedback-resume.md), 20/20 lượt thành công, 164 test đạt. Pilot cũng cho thấy lời giải thích sai về regularization dù claim số liệu đúng; đây là ca phân tích reasoning, không được che bằng validation cấu hình.


## 10. Bản đóng băng tuần 6

Đã bổ sung baseline theo luật và LLM không feedback, dùng cùng registry/runner/budget; journal replay cho baseline và bước refit/test độc lập với proposer. Thiết kế hiện hành: [WEEK6_DESIGN](WEEK6_DESIGN.md), [rubric lập luận](REASONING_RUBRIC.md), [báo cáo nghiệm thu 012](../reports/012-week6-benchmark-freeze.md). Pilot 5 phương pháp × 6 lượt xác nhận tích hợp, không thay thế benchmark chính.

## 11. Nhánh kiểm chứng feedback ở bước chọn ngưỡng

Sau khi fit cùng cấu hình HistGradientBoosting, lấy dự đoán ngoài fold trên development và tính macro-F1 cùng ma trận nhầm lẫn cho 18 ngưỡng. Python dùng hai lần CV để giới hạn các ngưỡng theo kết quả. GPT‑5 mini chọn ngưỡng và nêu lý do. Validator kiểm tra ngưỡng cùng trường so sánh với ngưỡng mặc định 0,50. Hai nhánh khóa quyết định rồi mới dùng chung dự đoán trên tập test.

Đối chứng trên Taiwanese Bankruptcy, Student Dropout và Online News Popularity tăng trung bình 0,009795 macro-F1. Có 5/6 cặp thắng và 1/6 hòa. Đây là bằng chứng cho bước quyết định ngưỡng trong nhánh thực nghiệm. Tích hợp vào runner và đánh giá lại năm phương pháp là bước riêng. [Bộ chạy thử nghiệm](../scripts/feedback_threshold.py) · [Báo cáo và ví dụ truy vết](../reports/069-feedback-threshold-confirmation.md)

Runner thực nghiệm ngày 04/12 kết hợp tìm kiếm 24 cấu hình với quyết định ngưỡng sau khi khóa cấu hình ML. Trên Polish Companies Bankruptcy, AI4I và Maternal Health Risk, nhánh có feedback thắng 8/9 cặp và tăng 0,078373 macro-F1 test. Khi áp cùng quy tắc ngưỡng CV cho hai nhánh, chênh lệch là 0,002588. [Bộ chạy đầu cuối](../scripts/feedback_full_session.py) · [Bảng đối chứng và trường hợp truy vết](../reports/070-feedback-full-session-validation.md)

Thử yêu cầu bằng chứng mạnh hơn trước khi đổi ngưỡng đem lại mức tăng 0,000810 trên ba bộ mới, thấp hơn mức 0,002 đã chốt. Agent tiếp tục dùng cách chọn ngưỡng của thí nghiệm 070. Bản thử lưu riêng đề xuất của GPT, ngưỡng áp dụng và phần giải thích tính từ ma trận nhầm lẫn. [Quyết định và kiểm chứng 071](../reports/071-threshold-guard-confirmation.md)
