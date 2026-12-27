# Lựa chọn dataset

**Cập nhật ngày 26/12/2026**

<a id="demo-2412"></a>
## Hai tệp cho buổi demo Project III

Hai CSV UTF-8, phân tách bằng dấu phẩy, có hàng tiêu đề và cột nhãn ở cuối. Giữ tất cả mẫu, thứ tự và nhãn gốc. Các tệp dùng để trình diễn quy trình chọn mô hình trên web. [Báo cáo 104](../reports/104-live-demo-datasets.md) ghi kết quả sàng lọc tám bộ và hai lần chạy trực tiếp. [Báo cáo 105](../reports/105-live-demo-check.md) đối chiếu 48 lượt chạy lại ngày 26/12. [Kịch bản](defense/bao-ve/DEMO.md) có thao tác và lời trình bày.

| Tệp | Nguồn và cách chuẩn bị | Mục tiêu trên web |
| --- | --- | --- |
| [01-Sonar.csv](defense/bao-ve/du-lieu-demo/01-Sonar.csv) | T. Sejnowski và R. Gorman (1988), [UCI Sonar](https://doi.org/10.24432/C5T01Q). Chuyển ARFF từ [OpenML 40](https://www.openml.org/d/40) sang CSV. Giữ đủ 60 đặc trưng và 208 mẫu. | Class, lớp Mine (111 mẫu), tối đa Macro-F1. |
| [02-Churn.csv](defense/bao-ve/du-lieu-demo/02-Churn.csv) | [UCI Iranian Churn (2020)](https://doi.org/10.24432/C5JW3Z). Trong Customer Churn.csv, bỏ Status và Customer Value theo [quyết định 068](../reports/068-feedback-customer-data-confirmation.md) để tránh phụ thuộc vào trạng thái tài khoản và giá trị tổng hợp. Đổi khoảng trắng trong tên cột thành dấu gạch dưới. Giữ 11 đặc trưng và 3.150 mẫu. | Churn, lớp 1 (495 mẫu), tối đa Recall với Precision tối thiểu 0,85. |

Cả hai nguồn UCI áp dụng [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Bằng chứng](../reports/evidence/104-live-demo.json) lưu đường dẫn nguồn, mã SHA-256 trước và sau chuyển đổi. Churn ở đây là dữ liệu viễn thông Iran, tách biệt với bộ PMLB cùng tên trong các nghiên cứu trước.

## Kế hoạch dữ liệu ngày 05/11/2026

**Trạng thái:** đã tải đủ bốn dataset, kiểm tra file và chia tập. Breast Cancer dùng phát triển; Adult đã được chạy pilot tuần 2–3 và xem performance CV. Adult là benchmark đã khảo sát, cần ghi rõ khi phân tích; không dùng tiếp để chỉnh prompt. Chi tiết [giao thức hiện hành](EVALUATION_PROTOCOL.md) và [review 007](../reports/007-week2-week3-code-review.md).

## Quyết định

Sử dụng một dataset phát triển và ba dataset đánh giá, ưu tiên nguồn UCI. Người dùng không yêu cầu dữ liệu phải có trên Kaggle. Việc lựa chọn dựa trên binary tabular classification, đa dạng kiểu feature và nhãn được công bố, nhằm tạo các tình huống khác nhau cho Agent lập kế hoạch. Thiết kế hành động và danh mục 8 model nằm trong [AGENT_DESIGN.md](AGENT_DESIGN.md).

| Vai trò | Dataset và nguồn chính thức | UCI ID | Quy mô theo nguồn | Target |
| --- | --- | --- | --- | --- |
| Phát triển/debug | [Breast Cancer Wisconsin Diagnostic](https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic) | 17 | 569 mẫu, 30 feature | Chẩn đoán M/B |
| Benchmark 1 | [Adult](https://archive.ics.uci.edu/dataset/2/adult) | 2 | 48.842 mẫu, 14 feature | Thu nhập >50K hoặc <=50K |
| Benchmark 2 | [Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) | 350 | 30.000 mẫu, 23 feature | Default payment: 1/0 |
| Benchmark 3 | [Spambase](https://archive.ics.uci.edu/dataset/94/spambase) | 94 | 4.601 mẫu, 57 feature | Spam: 1/0 |

Số feature không tính target hoặc cột định danh. Các kích thước trên đã được xác nhận từ file thực tế bằng [prepare_data.py](../scripts/prepare_data.py). Hiện giữ nguyên toàn bộ mẫu; chưa downsample hoặc loại dòng theo nhãn.

## Cập nhật vai trò dữ liệu 03/11/2026

Đã xem kết quả CV tham chiếu trên ba split Spambase để chứng minh target khả thi; không chấm test trong đầu việc này. Spambase từ đây là dữ liệu đã quan sát ở bước thiết kế task, không được mô tả là dataset hoàn toàn chưa nhìn thấy. Không điều chỉnh prompt từ các điểm tham chiếu; bộ xác nhận ngân sách cần task/dataset tách riêng. [Cấu hình và kết quả đo](ATTAINABLE_TARGETS.md).

## Bộ bổ sung xây dựng task — 04/11/2026

**Cập nhật 05/11 — bộ hiện hành:** thêm 12 lượt trên Diabetes/Breast-w, tổng 90/90 ML thành công, 31 target trên 8 dataset + 33 maximize; [case và sáu nhóm đã khóa mức pilot](GROUNDED_CASE_GROUPS.md). Không thêm dataset vào danh sách 11 dưới đây hoặc thay vai trò đã phân.

Đã tải và đo 11 dataset OpenML bằng adapter offline riêng: diabetes, breast-w, phoneme, madelon, MagicTelescope, mozilla4, kc2, qsar-biodeg, banknote-authentication, blood-transfusion-service-center và APSFailure. Có 78/78 ML thành công, 28 target có witness trên 7 dataset và 33 maximize. [Quy mô, nguồn, kết quả, vai trò dự kiến và giới hạn](GROUNDED_TASK_SUITE.md).

Đây là bộ bổ sung cho thiết kế task/hiệu chỉnh ngân sách, chưa thay bốn dataset của benchmark đã đóng băng. Manifest phân 5 dataset hiệu chỉnh / 6 xác nhận trước đo local; chưa xác nhận Agent. Giữ `data/prepared` và pipeline cũ; tất cả dữ liệu mới có feature numeric, không đại diện cho categorical. Madelon và MAGIC có nguồn tổng hợp/mô phỏng; APS chia lại bản OpenML gộp train/test gốc. Không so trực tiếp điểm CV mới với kết quả test của nguồn.

## Kết quả khảo sát thực tế tuần 1

| Dataset | Nhãn 0 / 1 | % lớp 1 | Ô thiếu | Dòng X trùng vượt lần đầu | Nhóm X có nhãn khác nhau |
| --- | --- | ---: | ---: | ---: | ---: |
| Breast Cancer | 357 / 212 | 37,2583 | 0 | 0 | 0 |
| Adult | 37.155 / 11.687 | 23,9282 | 6.465 | 57 | 5 |
| Credit Default | 23.364 / 6.636 | 22,1200 | 0 | 56 | 21 |
| Spambase | 2.788 / 1.813 | 39,4045 | 0 | 394 | 3 |

Nguồn bằng chứng: [data_audit.json](../artifacts/week1/data_audit.json), bao gồm URL, thời điểm tải, SHA-256 archive/file, mapping nhãn, cột số/phân loại và thống kê. Dữ liệu raw/prepared nằm local, được bỏ qua trong Git.

Giữ các dòng có X giống hệt nhau trong cùng group khi chia tập, kể cả khi nhãn khác nhau; không tự coi đó là bản ghi lỗi và xóa bỏ. Đã kiểm tra không giao group và đủ hai lớp ở các fold cho 4 dataset × 3 seed. Xem [giao thức](EVALUATION_PROTOCOL.md) và [bằng chứng split](../artifacts/week1/smoke_results.json). Đây là chia theo nhóm feature trùng, không xác nhận được mọi quan hệ thực thể tiềm ẩn.

## Lý do lựa chọn và điểm cần kiểm tra

### Breast Cancer — phát triển

Dữ liệu nhỏ, feature dạng số, phù hợp kiểm tra nhanh data loader, runner và vòng lặp Agent. Không dùng kết quả trên bộ này làm bằng chứng chính cho ưu thế của phương pháp.

- Nếu đọc bản UCI, loại ID khỏi feature và lưu mapping nhãn rõ ràng.
- Nếu dùng bản trong scikit-learn, kiểm tra mapping nhãn của loader; không mặc định giống mã hóa tự đặt từ M/B.
- Bộ này không đủ để kiểm tra pipeline với biến phân loại/giá trị thiếu; bổ sung dữ liệu kiểm tra nhỏ có kiểm soát cho các nhánh đó, không điều chỉnh prompt trên benchmark chính.

### Adult — dữ liệu hỗn hợp

Nguồn mô tả cả feature dạng số, phân loại và giá trị thiếu. Chọn bộ này để đánh giá pipeline phải xử lý nhiều kiểu feature.

- Đã chuẩn hóa `?`, khoảng trắng và dấu chấm cuối nhãn giữa hai file. Adult có 3.620 dòng thiếu ít nhất một ô; chưa fit imputation trên toàn bộ dữ liệu.
- Kiểm tra trùng lặp và các feature có thông tin tương đương.
- Nguồn cung cấp `adult.data` và `adult.test`. Để thống nhất roadmap, dự kiến gộp thành tập đầu vào rồi tạo split 80/20 riêng sau kiểm tra chất lượng. Đây là benchmark với split của project, không phải tái lập điểm số trên split gốc của Adult.
- Lưu chỉ số mẫu và seed, áp dụng cùng split cho mọi phương pháp; không so trực tiếp với điểm công bố dùng giao thức khác.

### Credit Default — biến số và mã phân loại

Nguồn mô tả các nhóm thông tin nhân khẩu, hạn mức, lịch sử thanh toán và hóa đơn. Chọn bộ này để kiểm tra cách biểu diễn feature và lựa chọn model; khảo sát class weighting sau khi xác nhận phân bố nhãn thực tế.

- Loại ID; xác định các biến phân loại theo ý nghĩa thay vì chỉ dựa vào kiểu số trong file.
- Đã quan sát EDUCATION 0/5/6 và MARRIAGE 0 ngoài mô tả rút gọn; giữ như category, không tự gán lại hoặc coi là missing.
- Một dòng thể hiện một khách hàng với các tháng lịch sử được trải thành cột. Kiểm tra tính duy nhất và mốc feature/target khi chuẩn bị dữ liệu; không chuyển các cột tháng thành các mẫu độc lập.
- Đã đếm 6.636 mẫu lớp default (22,12%); đánh giá lợi ích của class weighting vẫn cần thực nghiệm sau này.

### Spambase — feature số đã trích xuất

Nguồn cung cấp thống kê từ email ở dạng bảng. Không cần xây pipeline xử lý văn bản thô. Chọn bộ này để khảo sát scaling, model và feature selection nếu phạm vi được mở rộng.

- File thực tế không có missing values; có 394 dòng X trùng vượt lần đầu, trong đó 3 nhóm có nhãn khác nhau. Thống kê này lấy từ file, không suy ra chỉ từ metadata website.
- Kiểm tra scale của các nhóm feature và giữ target ngoài preprocessing.
- Nguồn lưu ý một số feature phản ánh đặc điểm email cá nhân của tập thu thập. Kết quả chỉ dùng để đánh giá cơ chế tìm kiếm trên benchmark này, không đại diện cho bộ lọc spam triển khai thực tế.

## Quy trình chuẩn bị và tái lập

1. Tải từ nguồn chính thức; lưu URL, ngày tải, tên file và SHA-256.
2. Đọc dữ liệu, đối chiếu số dòng/cột, target, kiểu feature, missing values, mã bất thường và nhãn.
3. Kiểm tra trùng lặp/nhóm liên quan; chốt cách xử lý trước khi chia dữ liệu để tránh rò rỉ giữa train, validation và test.
4. Lưu mapping nhãn và các phép chuẩn hóa cố định. Các phép học từ dữ liệu như imputation/scaling phải fit bên trong fold.
5. Tạo split/fold, lưu chỉ số mẫu và seed. Giữ test khỏi vòng lặp tìm kiếm và khỏi thông tin gửi cho Agent.
6. Ưu tiên giữ toàn bộ dữ liệu sau kiểm tra chất lượng. Đo các cấu hình đại diện để lập lịch và báo cáo chi phí; chỉ cân nhắc lấy mẫu nếu có vấn đề thực tế, phải ghi lý do, chốt mẫu phân tầng trước benchmark và dùng giống nhau cho mọi phương pháp.
7. Báo cáo chuẩn bị dữ liệu và kiểm tra tuần 1 đã lưu tại [báo cáo 004](../reports/004-week1-foundation-and-data.md). Tuần 2 sẽ chuyển các thao tác này thành module dữ liệu và lưu split cho runner tổng quát.

Chạy `.venv/bin/python scripts/prepare_data.py` để tải/kiểm tra lại dữ liệu và `.venv/bin/python scripts/week1_smoke.py` để kiểm tra khả thi chia tập cùng một experiment phát triển. Hướng dẫn dựng môi trường ở [README](../README.md).

Không chọn bỏ dataset hoặc thay mẫu dựa trên việc Agent thắng/thua. Nếu dữ liệu không đạt tiêu chí chất lượng hoặc tài nguyên, ghi lý do thay thế trước khi chạy đánh giá chính thức.

## Những gì chưa được kiểm chứng

- Chưa benchmark nhiều model hoặc các chiến lược tìm kiếm trên ba dataset đánh giá chính.
- Chưa đo chi phí toàn bộ benchmark hoặc chốt timeout; dữ liệu hiện được giữ đầy đủ.
- Chỉ xử lý trùng feature đã quan sát được; không có khóa nhóm đầy đủ cho mọi quan hệ người/hộ gia đình/nguồn email tiềm ẩn.
- Các dataset phổ biến có thể đã xuất hiện trong dữ liệu huấn luyện LLM; ablation giúp đánh giá đóng góp của feedback nhưng không loại bỏ hoàn toàn ảnh hưởng của kiến thức có sẵn.

Báo cáo lịch sử lựa chọn: [002](../reports/002-dataset-selection.md). Kết quả kiểm tra thực tế: [004](../reports/004-week1-foundation-and-data.md).

## Dữ liệu kiểm chứng đầu cuối 04/12/2026

Đối chứng hai nhánh qua 24 lượt dùng Polish Companies Bankruptcy (phân tập 1year), AI4I Predictive Maintenance và Maternal Health Risk. Mẫu cố định gồm 3.000, 3.000 và 1.013 hàng tương ứng. Nguồn UCI, cách gộp nhãn, xử lý các cột tiết lộ nhãn và cách chia theo nhóm được ghi cùng kết quả. [Báo cáo 070](../reports/070-feedback-full-session-validation.md) · [Tệp khóa nguồn và phép chia](../artifacts/feedback_full_session/contract.json)

## Dữ liệu kiểm chứng quy tắc đổi ngưỡng

Ba bài toán nhị phân mới dùng riêng để kiểm tra quyết định cuối của Agent. Steel Plates Faults nhận diện lỗi Pastry, dùng 27 đặc trưng và tách cả bảy cột nhãn khỏi đầu vào. Seeds nhận diện giống lúa mì mang mã 1 từ bảy số đo hạt. Digits nhận diện chữ số 9 từ 64 giá trị điểm ảnh của bản phân phối scikit-learn. Mỗi bộ dùng toàn bộ hàng và giữ các hàng trùng đặc trưng trong cùng phần chia. [Steel Plates Faults](https://archive.ics.uci.edu/dataset/198/steel+plates+faults) · [Seeds](https://archive.ics.uci.edu/dataset/236/seeds) · [Digits](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html) · [Giao thức](../artifacts/feedback_threshold_guard/contract.json)

## Bộ đối chứng năm phương pháp tháng 12

Chọn ba bài toán phân loại nhị phân chưa dùng để phát triển Agent. Mammographic Mass dùng tuổi và mô tả hình ảnh để dự đoán nhãn khối u. Indian Liver Patient dùng chín thuộc tính số để phân biệt hai nhóm theo nhãn gốc. Chess dùng trạng thái bàn cờ để dự đoán bên trắng có thể thắng hay không. Mỗi bộ được giữ nguyên số hàng và dùng ba seed. Các hàng trùng toàn bộ đầu vào được xếp cùng nhóm trong cả lần chia ngoài lẫn CV bên trong. Các nguồn y tế thiếu mã người để kiểm tra một bệnh nhân có nhiều hàng với đặc trưng khác nhau hay không. [Nguồn UCI, cách mã hóa và giao thức](STUDIO_FIVE_METHODS.md)

## Ba nguồn cho phép thử đề cử cấu hình cuối, ngày 10/12

| Nguồn | Đầu vào và nhãn dương | Phạm vi test |
|---|---|---|
| [Statlog German Credit](https://archive.ics.uci.edu/dataset/144/statloggermancreditdata) | Bản `german.data-numeric`, 1.000 hàng, 24 cột số. Nhãn 2 là rủi ro tín dụng xấu. Dùng macro-F1 cho phép so hai Agent. | Ba fold rời nhau, giữ các hàng trùng đặc trưng trong cùng fold. |
| [Climate Model Simulation Crashes](https://archive.ics.uci.edu/dataset/252/climate+model+simulation+crashes) | 540 lần mô phỏng, 18 tham số, nhãn dương là mô phỏng bị lỗi. Bỏ hai cột định danh Study và Run khỏi đầu vào. | Mỗi fold test là một nhóm 180 lần mô phỏng thuộc cùng một nghiên cứu. |
| [MiniBooNE Particle Identification](https://archive.ics.uci.edu/dataset/199/miniboone+particle+identification) | 50 đặc trưng mỗi sự kiện. Đọc số sự kiện tín hiệu và nền từ dòng đầu của tệp gốc, tín hiệu là lớp dương. Lấy 2.500 sự kiện theo seed 741 trước khi huấn luyện. | Ba fold rời nhau trên mẫu cố định, giữ các hàng trùng đặc trưng trong cùng fold. |

Trong mỗi fold, tách riêng dữ liệu dùng để chọn giữa các ứng viên cuối khỏi dữ liệu dùng để tìm kiếm. Hai nhánh dùng cùng hàng và cùng fold. Đã lưu mẫu dữ liệu, chỉ số hàng nguồn, mã băm của ZIP và bộ nạp để tái lập. [Mẫu và thông tin nguồn](../artifacts/feedback_nominated_finalist/sources/) · [Bộ nạp](../scripts/nominated_finalist_data.py) · [Giao thức đã khóa](../artifacts/feedback_nominated_finalist/protocol.json)

## Đối chứng về cách dùng feedback ngày 12/12/2026

Mỗi bài toán có ba phần test rời nhau. Cùng một hàng chỉ được chấm test một lần cho mỗi phương pháp. Các hàng trùng đặc trưng luôn vào chung nhóm khi chia ngoài và khi chia CV bên trong. Sáu tập cũ của 079 và 083 chỉ dùng phát triển. Khi một đợt đã có điểm và được dùng để sửa thuật toán, kết quả đó trở thành dữ liệu phát triển cho bước tiếp theo.

| Đợt | Dữ liệu và nhãn | Cách xử lý đáng chú ý |
|---|---|---|
| [Ghép năm họ](../artifacts/feedback_portfolio_confirmation/protocol.json) | Sáu nguồn UCI. Votes lấy Democrat, Glass lấy loại 5–7, SPECTF lấy 1, Vehicle lấy Saab, Yeast lấy CYT và Tic-Tac-Toe lấy positive. | Loại ID, gộp hai tệp SPECTF trước khi chia lại. Các bàn cờ tương đương qua quay hoặc lật cùng nhóm. [Bộ nạp](../scripts/portfolio_data.py) |
| [Chọn một hoặc hai họ](../artifacts/feedback_pair_selection/protocol.json) | Tám nguồn UCI. Balance lấy R, Car lấy unacc, Vertebral lấy AB, CMC lấy 2, Dermatology lấy 1, Coimbra lấy 2, Seismic lấy 1, Waveform lấy 0. | Giữ đủ số hàng. Dùng Waveform 21 thuộc tính, giải nén waveform.data.Z từ ZIP. Vertebral từng dùng cho ngân sách ở [057](../reports/057-six-group-budget-repair.md). [Bộ nạp](../scripts/paired_choice_data.py) |
| [Trọng số](../artifacts/feedback_weighted/protocol.json) | 12 tập hai lớp của [PMLB](https://github.com/EpistasisLab/pmlb). Nhãn 1 là lớp dương, bao gồm Hepatitis có hai nhãn 1 và 2. | Bỏ id ở Backache, index ở PRNN Crabs, số quan sát, mã bệnh viện và ngày lấy mẫu ở Biomed. Gom theo mã mẫu Biomed và theo hàng trùng. Giữ mã số sẵn có của PMLB. [Bộ nạp](../scripts/weighted_data.py) |
| [Xác nhận stacking](../artifacts/feedback_stack_validation/protocol.json) | Tám bài toán khác từ PMLB và bốn bài toán do [scikit-learn](https://scikit-learn.org/stable/datasets/sample_generators.html) sinh. | Nguồn PMLB có cả dữ liệu mô phỏng. Đọc Git LFS và so SHA-256 của từng tệp. [Mã tải dữ liệu đã lưu, tạo dữ liệu và chia fold](../scripts/stack_confirmation_data.py) |

Đợt cuối dùng đủ 841 hàng của Authorship và chọn ngẫu nhiên 1.500 hàng mỗi bộ PMLB lớn hơn với seed 29172. Churn bỏ số điện thoại, bang và mã vùng. Nhãn dương là 1 trên Churn và Twonorm. Với bộ nhiều lớp, lấy lớp mang mã nhỏ nhất so với phần còn lại, gồm Authorship, Mfeat Fourier, Segmentation (0), Page Blocks, Satimage (1) và Texture (2). Bốn bộ sinh riêng gồm phân loại có nhiễu, Hastie 10-2, hai cung trăng và hai vòng tròn. Mỗi bộ có 1.500 hàng, seed 29172. Kết quả chỉ xét phân loại nhị phân. Không có đủ ID tác giả con, người viết, trang, ảnh gốc hoặc nhóm không gian để tuyên bố khả năng khái quát sang nguồn thu thập mới.

## Kiểm chứng từng lượt trên ba bộ bổ sung · 15/12/2026

Ba bài toán phân loại nhị phân dùng toàn bộ hàng và đặc trưng gốc, giữ nhãn riêng, không lấy mẫu. Mục tiêu là tối đa Macro-F1. Cả ba nhánh của mỗi bài toán dùng chung tập phát triển, các phần chia CV và tập test. Studio giữ các dòng có cùng đặc trưng trong cùng nhóm khi chia. Seed của Studio là 42.

| Nguồn | Bài toán và nhãn dương | Hàng × đặc trưng | Số dương | Test (dương) |
|---|---|---:|---:|---:|
| [Pumpkin Seeds, Köklü và cộng sự](https://www.muratkoklu.com/datasets/) · [Bài báo năm 2021](https://doi.org/10.1007/s10722-021-01226-0) | Phân biệt hai giống hạt bí bằng số đo hình thái, `Class = URGUP_SIVRISI` | 2.500 × 12 | 1.200 | 500 (240) |
| [PC4, OpenML 1049](https://www.openml.org/d/1049) · [Thông tin nguồn](https://www.openml.org/api/v1/json/data/1049) | Phân loại mô-đun phần mềm có lỗi, `c = TRUE` | 1.458 × 37 | 178 | 292 (36) |
| [Taiwanese Bankruptcy Prediction, UCI 572](https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction) | Phân loại doanh nghiệp theo nhãn phá sản, `Bankrupt? = 1` | 6.819 × 95 | 220 | 1.364 (44) |

Pumpkin Seeds và PC4 được chuyển từ ARFF sang CSV, đối chiếu tệp PC4 với MD5 của OpenML. Taiwanese Bankruptcy giữ nguyên CSV của UCI. [Báo cáo 069](../reports/069-feedback-threshold-confirmation.md) từng dùng 4.000 dòng của bộ này để kiểm tra chọn ngưỡng. Khi đánh giá phương pháp mới, thống kê riêng hai bộ còn lại. Phép chia của Studio đánh giá phân loại trên bảng, chưa kiểm tra tổng quát hóa theo thời gian hoặc sang dự án phần mềm khác.

[Tệp nguồn, SHA-256 và mã chia dữ liệu](../scripts/studio_hypothesis_study.py) · [Báo cáo 093](../reports/093-studio-three-datasets.md)
