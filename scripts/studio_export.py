"""Produce a self-contained prediction bundle after the search has closed."""
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import joblib

from scripts.studio_engine import metrics
from scripts.studio_predict import scores
from src.llm.integrity import decode_config
from src.pipeline_builder import build_pipeline
from src.registry import get_registry

INSTRUCTIONS = """ML Studio · Dự đoán bằng mô hình đã huấn luyện

Chỉ chạy gói bạn tự tạo và tin cậy. Mã Python và tệp joblib có thể thực thi mã.
Giữ gói riêng tư. Một số mô hình, như KNN, lưu các mẫu huấn luyện.

Giải nén, mở terminal trong thư mục vừa giải nén. Dùng Python 3.11.
Trên macOS hoặc Linux, chạy lần lượt

python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python predict.py du_lieu_moi.csv du_doan.csv

Trên Windows dùng py -3.11 và .venv\\Scripts\\python.exe tương ứng.
Nếu đã có đúng thư viện, chỉ cần python predict.py du_lieu_moi.csv du_doan.csv.
Không cần API key. Không cần chạy lại quá trình tìm kiếm.

Tệp CSV UTF-8 dùng dấu phẩy. Giữ đúng tên cột trong columns.csv. Thứ tự tùy ý,
cột phụ sẽ bị bỏ qua. Không cần cột nhãn. Đặc trưng là số, để trống nếu thiếu.
Mỗi dòng kết quả ứng với một dòng dữ liệu theo thứ tự đầu vào. Tệp đích phải mới.
prediction là nhãn gốc. score là điểm lớp dương. Nhận lớp dương khi score >= cutoff.
Với SVC, score là sigmoid của decision_function, chưa hiệu chỉnh xác suất.
Xem metadata.json để biết lớp dương, ngưỡng, cấu hình và mục tiêu của phiên.
Đọc nhãn như văn bản nếu có số 0 đầu hoặc ký tự đặc biệt.
"""


def export_model(prepared, folder, state, negative):
    import csv
    if state['status'] != 'done':
        raise ValueError('Chỉ xuất mô hình khi hoàn tất.')
    X, y, split, _, goal = prepared
    dev, test = split['dev_indices'], split['test_indices']
    spec = next(t['config'] for t in state['trials'] if t['id'] == state['winner'])
    config = decode_config(spec, get_registry())
    features = list(X.columns)
    pipeline = build_pipeline(config, features, [], random_state=config.seed)
    pipeline.fit(X.iloc[dev], y.iloc[dev])
    cutoff = state['selected']['cutoff']
    with TemporaryDirectory(dir=folder) as tmp:
        tmp = Path(tmp)
        weights = tmp / 'model.joblib'
        joblib.dump(pipeline, weights)
        # Verify the serialized pipeline against the frozen selection. Never tune or retry here.
        pred = scores(joblib.load(weights), X.iloc[test], config.model_id)
        if metrics(y.iloc[test], pred, cutoff) != state['test']:
            raise ValueError('Kết quả mô hình xuất khác số đo của phiên.')
        with weights.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        info = dict(format_version=1, run=state['id'], winner=state['winner'], model_id=config.model_id,
                    goal=goal, config=spec, features=features, label=state['label'], positive=state['positive'],
                    negative=negative, cutoff=cutoff, train_rows=len(dev), model_sha256=digest)
        versions = ''.join(f'{name}=={version(name)}\n' for name in
                           ('numpy', 'pandas', 'scipy', 'joblib', 'scikit-learn', 'threadpoolctl'))
        with (tmp / 'columns.csv').open('w', encoding='utf-8', newline='') as stream:
            csv.writer(stream).writerow(features)
        with ZipFile(tmp / 'model.zip', 'w', compression=ZIP_DEFLATED, compresslevel=3) as archive:
            archive.write(weights, weights.name)
            archive.write(tmp / 'columns.csv', 'columns.csv')
            archive.write(Path(__file__).with_name('studio_predict.py'), 'predict.py')
            archive.writestr('metadata.json', json.dumps(info, ensure_ascii=False, indent=2, allow_nan=False))
            archive.writestr('requirements.txt', versions)
            archive.writestr('README.txt', INSTRUCTIONS)
        (tmp / 'model.zip').replace(folder / 'model.zip')
