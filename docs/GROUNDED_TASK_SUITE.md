# Bộ bài toán có tham chiếu công khai — grounded-suite-v1

**Bộ hiện hành:** đã bổ sung 12 lượt ML và khóa [31 target + 33 maximize, sáu nhóm ở hai phía](GROUNDED_CASE_GROUPS.md). Nội dung dưới giữ số liệu đợt 023; các thiếu sót của phân nhóm cũ được xử lý theo phiên bản mới, chưa có trần USD mới.

**Cập nhật 04/11/2026:** đã hoàn thành **78/78 experiment ML trên 11 dataset**, tạo **28 yêu cầu đạt ngưỡng có lời giải thực đo trên 7 dataset** và **33 yêu cầu maximize**. Không gọi LLM, không chấm test. Đây là bộ xây dựng task, chưa phải kết quả Agent hoặc ngân sách đã xác nhận.

## 1. Bảng kết quả chính

| Dataset / vai trò dự kiến | Mẫu × feature | LR, seed 42 | Tham chiếu tốt nhất, seed 42 | Số target hợp lệ / số witness (3 seed) | Nguồn cấu hình |
| --- | ---: | ---: | ---: | ---: | --- |
| [diabetes](https://www.openml.org/d/37) / hiệu chỉnh | 768 × 8 | 0.731371 | 0.694259 | 0/6 | [run 10592111](https://www.openml.org/search?type=run&id=10592111); [run 10588022](https://www.openml.org/search?type=run&id=10588022) |
| [breast-w](https://www.openml.org/d/15) / hiệu chỉnh | 699 × 9 | 0.964171 | 0.944567 | 0/3 | [run 10592083](https://www.openml.org/search?type=run&id=10592083) |
| [phoneme](https://www.openml.org/d/1489) / hiệu chỉnh | 5,404 × 5 | 0.683973 | 0.879555 | 6/6 | [run 10591999](https://www.openml.org/search?type=run&id=10591999); [run 10593676](https://www.openml.org/search?type=run&id=10593676) |
| [madelon](https://www.openml.org/d/1485) / hiệu chỉnh | 2,600 × 500 | 0.539237 | 0.682070 | 3/3 | [run 10592144](https://www.openml.org/search?type=run&id=10592144) |
| [MagicTelescope](https://www.openml.org/d/1120) / hiệu chỉnh | 19,020 × 10 | 0.756448 | 0.858100 | 6/6 | [run 10592132](https://www.openml.org/search?type=run&id=10592132); [run 10588922](https://www.openml.org/search?type=run&id=10588922) |
| [mozilla4](https://www.openml.org/d/1046) / xác nhận | 15,545 × 5 | 0.830985 | 0.916094 | 3/3 | [run 10592128](https://www.openml.org/search?type=run&id=10592128) |
| [kc2](https://www.openml.org/d/1063) / xác nhận | 522 × 21 | 0.714330 | 0.713702 | 0/3 | [run 10592131](https://www.openml.org/search?type=run&id=10592131) |
| [qsar-biodeg](https://www.openml.org/d/1494) / xác nhận | 1,055 × 41 | 0.859196 | 0.786939 | 0/3 | [run 10592139](https://www.openml.org/search?type=run&id=10592139) |
| [banknote-authentication](https://www.openml.org/d/1462) / xác nhận | 1,372 × 4 | 0.981602 | 0.970544 | 1/3 | [run 10592153](https://www.openml.org/search?type=run&id=10592153) |
| [blood-transfusion-service-center](https://www.openml.org/d/1464) / xác nhận | 748 × 4 | 0.553332 | 0.604324 | 6/6 | [run 10592154](https://www.openml.org/search?type=run&id=10592154); [run 10587952](https://www.openml.org/search?type=run&id=10587952) |
| [APSFailure](https://www.openml.org/d/41138) / xác nhận | 76,000 × 170 | 0.851810 | 0.891890 | 3/3 | [run 10592341](https://www.openml.org/search?type=run&id=10592341) |

Điểm trong bảng là **macro-F1 trung bình của 3 fold development do project đo**, làm tròn 6 chữ số. JSON giữ đầy đủ độ chính xác. Cột số target tính từng cấu hình × seed; không coi đó là số dataset độc lập. Ví dụ banknote chỉ có target cải thiện ở seed 2026, nên seed 42 trong bảng vẫn thấp hơn LR.

[Bảng đầy đủ 45 witness và link từng kết quả](../artifacts/week7/grounded_suite_v1/CATALOG.md) · [61 yêu cầu được xuất](../configs/grounded_requests_v1.json) · [Bằng chứng và cấu hình lời giải](../artifacts/week7/grounded_suite_v1/evidence.json).

**Kết luận từ số đo:** có cấu hình thuộc action space đạt từng target được xuất. Chưa biết Agent có tìm được cấu hình tương đương hoặc tốt hơn trong ngân sách nào. Diabetes, Breast-w, KC2 và QSAR chưa có target cải thiện từ các cấu hình đã kiểm tra; điều này không chứng minh các dataset đó không thể cải thiện bằng model/cấu hình khác.

## 2. Vì sao chọn bộ này, tham khảo từ đâu?

Cách lưu dataset/task, cấu hình, split và kết quả có thể truy vết tham khảo nghiên cứu [Bischl và cộng sự, OpenML Benchmarking Suites, NeurIPS 2021](https://arxiv.org/abs/1708.03731) và [hướng dẫn benchmark OpenML](https://openml.github.io/docs/benchmark/). Bộ 11 dataset là lựa chọn của project theo độ đa dạng và khả năng kiểm chứng pipeline, không phải toàn bộ OpenML-CC18 hay một mẫu chọn ngẫu nhiên đại diện cho mọi bài toán.

Cấu hình và điểm công bố lấy từ các **run cộng đồng OpenML** có ID cụ thể trong bảng. Không gọi các run này là kết quả đã được paper phản biện. Không lấy paper về OpenML để bảo chứng chất lượng từng run. Cơ sở trực tiếp cho target là cấu hình tương thích **được chạy lại và đo thành công** trong giao thức project.

Bộ dữ liệu gồm y tế, đặc trưng âm thanh, phần mềm, hóa học, nhận dạng tiền giấy, mô phỏng vật lý và chẩn đoán công nghiệp. Kích thước từ 522 đến 76.000 mẫu, 4–500 feature. Breast-w có 16 ô thiếu; APS có 1.078.695 ô thiếu và lớp thiểu số khoảng 1,81% trên development seed 42. Các con số này có trong metadata thực đo, không phải nhãn tự gán “dễ/khó”.

Madelon là dữ liệu tổng hợp công khai của NIPS 2003; MAGIC là dữ liệu mô phỏng Monte Carlo, không mô tả cả bộ như dữ liệu tự nhiên. APS xuất phát từ bài toán công nghiệp Scania ([nguồn UCI](https://archive.ics.uci.edu/dataset/421/aps+failure+at+scania+trucks)). Mô tả, tác giả, giấy phép và checksum từng bản OpenML được giữ trong `sources/data_<id>.json`.

Các trường hợp đã sàng lọc nhưng chưa đưa vào bộ chính: EEG là chuỗi đo liên tục; ozone cần giao thức thời gian nếu diễn giải là dự báo; Gina là đặc trưng ảnh đã biến đổi. Pipeline có RF 500 cây, bootstrap=False hoặc tham số ngoài registry bị loại. Dữ liệu nominal chưa có pipeline encoding tương thích đã kiểm chứng cũng không được tự chuyển thành numeric. [Danh sách và lý do](../configs/grounded_suite_v1.json).

## 3. Đã kiểm tra cấu hình như thế nào?

- Đọc thứ tự `steps` thực từ run/flow, kể cả pipeline lồng nhau. Chỉ nhận các thành phần đã đối chiếu; kiểm tra cả preprocessing, tham số cố định và hyperparameter, không chỉ tên model.
- So cấu hình thực thi với registry hiện có. Các witness lần này dùng DT/RF; **không thu hẹp action space tám model của Agent**.
- Với RF nguồn sklearn 1.0.2, `max_features=auto` tương đương `sqrt` theo [tài liệu chính thức](https://scikit-learn.org/1.0/modules/generated/sklearn.ensemble.RandomForestClassifier.html). Seed/n_jobs do hệ thống quản lý; ghi rõ đổi thư viện/folds/metric. Imputer khác `keep_empty_features` chỉ được chấp nhận sau khi kiểm tra không fold train nào có cột thiếu hoàn toàn.
- Kiểm tra MD5 file ARFF khớp OpenML, lưu SHA-256 nguồn/code/config/kết quả. Nhãn nhị phân được ánh xạ cố định sang 0/1; không biến bài multiclass thành binary. Giữ group các dòng có feature giống nhau khi chia tập.
- Chạy LR và witness trên đúng development/folds/seed. Đối chiếu macro-F1 từ confusion matrix và số mẫu mỗi fold. Target cao hơn baseline và bằng đúng điểm witness đã đo; cấu hình lời giải được lưu riêng, không đưa vào request xuất cho Agent.

[Script đo và kiểm chứng](../scripts/grounded_suite.py) · [Audit request và độ phủ](../scripts/report_grounded_suite.py) · [Kết quả audit](../artifacts/week7/grounded_suite_v1/audit.json) · [14 test đạt](../artifacts/week7/grounded_suite_v1/tests.log).

## 4. Hai loại yêu cầu đã tạo

- **Đạt ngưỡng:** 28 request, mỗi target có witness cụ thể trên cùng dataset/split. Hai cấu hình cùng dataset có thể tạo hai ngưỡng khác nhau nếu cả hai đều hơn LR; không tự lấy phần trăm khoảng cách tới 1.
- **Maximize:** 33 request, mỗi dataset × seed có một request tìm tốt nhất trong ngân sách. Không gắn một “điểm tối ưu toàn cục”. Evaluator giữ mốc tốt nhất đã đo giữa LR và các witness, báo khoảng cách tới mốc đó. Trường hợp LR đã đạt mốc được đánh dấu để không dùng làm bằng chứng Agent cải thiện.

Hai loại dùng chung workflow ML đầy đủ. Dataset/seed/metric/goal/baseline/target là phần yêu cầu; run nguồn, model và hyperparameter witness chỉ nằm trong bằng chứng của evaluator. Chưa tích hợp bộ dataset OpenML mới vào runner Agent đóng băng tuần 6; bước này dùng adapter offline riêng.

## 5. Đã tách hiệu chỉnh/xác nhận nhưng chưa đủ sáu nhóm

Vai trò được ghi trước các phép đo local trong [manifest](../configs/grounded_suite_v1.json): 5 dataset dự kiến hiệu chỉnh, 6 dataset dự kiến xác nhận. Không chuyển dataset sang phía khác sau khi thấy kết quả. Các seed cùng dataset giữ cùng vai trò; Breast-w ở phía hiệu chỉnh vì có liên hệ nguồn với Breast Cancer đã dùng phát triển. Đây là phân chia dự kiến cho bước sau, chưa có kết quả xác nhận Agent/ngân sách.

Đối chiếu bộ phân nhóm cũ cho thấy:

- Nhóm cải thiện nhỏ trên dữ liệu B chưa có case ở cả hai phía; nhóm cải thiện nhỏ trên A chưa có ở hiệu chỉnh.
- **12 target khả thi vượt miền pressure ≤0,40 của classifier cũ**, thuộc Phoneme, MAGIC và Mozilla. Giữ nguyên các target này, không hạ điểm để vừa nhóm. Pressure lớn không tự chứng minh bài toán cần nhiều tiền.
- Hiện tất cả feature được chạy đều numeric. B bao gồm missing, nhiều chiều hoặc lệch lớp; chưa có bằng chứng cho dữ liệu categorical. Một số nhóm hiện chỉ có một dataset mỗi phía, chưa đủ để khẳng định khả năng tổng quát.

[Bảng độ phủ theo request và dataset phân biệt](../artifacts/week7/grounded_suite_v1/CATALOG.md#độ-phủ-theo-bộ-phân-nhóm-cũ-chỉ-để-kiểm-tra). Không áp lại trần 0,16/0,24 USD cho bộ này. Chưa chốt classifier mới hoặc mức tiền mới.

## 6. Giới hạn giao thức và bước tiếp theo

OpenML APS gộp 60.000 train và 16.000 test gốc; project chia lại development/test theo giao thức riêng. Vì vậy kết quả này không so trực tiếp với điểm trên test chính thức của challenge. Quy tắc group chỉ xử lý trùng feature, không chứng minh độc lập mọi bệnh nhân/xe/dự án tiềm ẩn. Các dataset và reference CV đã được xem để xây dựng task; không dùng điểm của phía xác nhận để chỉnh prompt hoặc chọn ngân sách.

Đợt này hoàn thành việc mở rộng nguồn, đo witness và tạo yêu cầu. Trước khi gọi LLM cần bổ sung phần độ phủ còn thiếu, rà miền phân nhóm từ các target thực, rồi khóa bộ hiệu chỉnh/xác nhận và tích hợp loader vào phiên bản chạy mới. Sau đó mới đo lại chi phí và benchmark. Không coi 61 request trên 11 dataset là 61 bài toán dữ liệu độc lập.
