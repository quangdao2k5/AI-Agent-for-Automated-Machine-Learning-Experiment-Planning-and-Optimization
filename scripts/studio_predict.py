"""Offline prediction CLI, copied into each ML Studio export as predict.py."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.special import expit


def scores(model, frame, model_id):
    if list(model.classes_) != [0, 1]:
        raise ValueError('Thứ tự hai lớp khác với Studio.')
    values = (expit(model.decision_function(frame)) if model_id == 'svc'
              else model.predict_proba(frame)[:, 1])
    if not np.isfinite(values).all():
        raise ValueError('Mô hình trả điểm không hữu hạn.')
    return values


def read_features(path, features):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        header = next((row for row in reader if row), [])
        if len(header) != len(set(header)) or not all(c.strip() for c in header):
            raise ValueError('Tên cột bị trùng hoặc trống.')
        missing = [c for c in features if c not in header]
        if missing:
            raise ValueError('Thiếu cột ' + ', '.join(missing))
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f'Sai số cột ở dòng {reader.line_num}.')
            rows.append(row)
    if not rows:
        raise ValueError('CSV cần ít nhất một dòng dữ liệu.')
    raw = pd.DataFrame(rows, columns=header)[features]
    data = raw.replace(['', '?', 'NA', 'NaN', 'null'], np.nan).apply(pd.to_numeric).astype(float)
    if np.isinf(data.to_numpy()).any():
        raise ValueError('Đặc trưng có giá trị vô cực.')
    return data


def predict(directory, source, destination):
    info = json.loads((directory / 'metadata.json').read_text(encoding='utf-8'))
    frame = read_features(source, info['features'])
    weights = directory / 'model.joblib'
    with weights.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != info['model_sha256']:
            raise ValueError('Tệp mô hình bị hỏng hoặc khác phiên.')
        stream.seek(0)
        # joblib may execute code. Only load a bundle that you generated and trust.
        model = joblib.load(stream)
    values = scores(model, frame, info['model_id'])
    labels = np.where(values >= info['cutoff'], info['positive'], info['negative'])
    result = pd.DataFrame({'prediction': labels, 'score': values})
    with destination.open('x', encoding='utf-8', newline='') as out:
        result.to_csv(out, index=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Chỉ dùng gói mô hình tin cậy do bạn tự tạo.')
    parser.add_argument('csv', type=Path)
    parser.add_argument('output', type=Path, help='Tên tệp mới để lưu dự đoán')
    args = parser.parse_args()
    try:
        predict(Path(__file__).resolve().parent, args.csv, args.output)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
