"""Download original UCI files and audit data, without fitting preprocessing."""
from __future__ import annotations

import hashlib
import io
import json
import platform
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PREPARED = ROOT / "data/prepared"
OUT = ROOT / "artifacts/week1"
SOURCES = {
    "breast_cancer": (17, "breast%2Bcancer%2Bwisconsin%2Bdiagnostic", 569, 30),
    "adult": (2, "adult", 48842, 14),
    "credit_default": (350, "default%2Bof%2Bcredit%2Bcard%2Bclients", 30000, 23),
    "spambase": (94, "spambase", 4601, 57),
}
ADULT_COLUMNS = [
    "age", "workclass", "fnlwgt", "education", "education_num", "marital_status",
    "occupation", "relationship", "race", "sex", "capital_gain", "capital_loss",
    "hours_per_week", "native_country", "target",
]
ADULT_CATEGORICAL = [
    "workclass", "education", "marital_status", "occupation", "relationship",
    "race", "sex", "native_country",
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_member(archive: zipfile.ZipFile, suffix: str) -> bytes:
    matches = [name for name in archive.namelist() if name.endswith(suffix)]
    if len(matches) != 1:
        raise ValueError(f"Expected one {suffix} file, found {matches}")
    return archive.read(matches[0])


def load_frame(name: str, archive: zipfile.ZipFile):
    ids = None
    if name == "breast_cancer":
        measures = ["radius", "texture", "perimeter", "area", "smoothness",
                    "compactness", "concavity", "concave_points", "symmetry", "fractal_dimension"]
        columns = ["id", "diagnosis"] + [f"{m}_{s}" for s in ("mean", "se", "worst") for m in measures]
        frame = pd.read_csv(io.BytesIO(read_member(archive, "wdbc.data")), header=None, names=columns)
        ids = frame.pop("id")
        frame["target"] = frame.pop("diagnosis").map({"B": 0, "M": 1})
        categorical, mapping = [], {"B": 0, "M": 1}
    elif name == "adult":
        parts = [pd.read_csv(io.BytesIO(read_member(archive, file)), header=None,
                             names=ADULT_COLUMNS, skipinitialspace=True,
                             comment="|", na_values=["?"])
                 for file in ("adult.data", "adult.test")]
        frame = pd.concat(parts, ignore_index=True)
        for column in ADULT_CATEGORICAL:
            frame[column] = frame[column].astype("string").str.strip()
        frame["target"] = frame["target"].astype("string").str.strip().str.rstrip(".").map({"<=50K": 0, ">50K": 1})
        categorical, mapping = ADULT_CATEGORICAL, {"<=50K": 0, ">50K": 1}
    elif name == "credit_default":
        frame = pd.read_excel(io.BytesIO(read_member(archive, ".xls")), header=1, engine="xlrd")
        frame.columns = [str(column).strip() for column in frame.columns]
        ids = frame.pop("ID")
        target = frame.columns[-1]
        if "default" not in target.lower():
            raise ValueError(f"Unexpected credit target: {target}")
        frame = frame.rename(columns={target: "target"})
        categorical = ["SEX", "EDUCATION", "MARRIAGE"]
        mapping = {"no_default": 0, "default": 1}
    elif name == "spambase":
        names_text = read_member(archive, "spambase.names").decode("utf-8")
        columns = [line.split(":", 1)[0].strip() for line in names_text.splitlines()
                   if ":" in line and not line.lstrip().startswith("|")]
        if len(columns) != 57:
            raise ValueError(f"Unexpected Spambase feature definitions: {len(columns)}")
        frame = pd.read_csv(io.BytesIO(read_member(archive, "spambase.data")), header=None,
                            names=columns + ["target"])
        categorical, mapping = [], {"non_spam": 0, "spam": 1}
    else:
        raise ValueError(name)
    if frame["target"].isna().any() or set(frame["target"].unique()) != {0, 1}:
        raise ValueError(f"Invalid or missing target in {name}")
    frame["target"] = frame["target"].astype("int64")
    return frame, categorical, mapping, ids


def audit_frame(frame: pd.DataFrame, categorical: list[str], ids: pd.Series | None):
    X = frame.drop(columns="target")
    numeric = [column for column in X if column not in categorical]
    if not np.isfinite(X[numeric].to_numpy(dtype=float)[~X[numeric].isna().to_numpy()]).all():
        raise ValueError("Non-finite numeric values other than missing values")
    # Equal observed features are grouped, even when labels differ. They need not
    # represent the same person/email, so keep all rows and report this limitation.
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup()
    counts = frame["target"].value_counts().sort_index()
    group_labels = frame["target"].groupby(groups).nunique()
    profile = {
        "rows": len(frame), "features": X.shape[1],
        "numeric_columns": numeric, "categorical_columns": categorical,
        "class_counts": {str(k): int(v) for k, v in counts.items()},
        "class_percent": {str(k): round(float(v / len(frame) * 100), 4) for k, v in counts.items()},
        "missing_cells": int(X.isna().sum().sum()),
        "rows_with_missing": int(X.isna().any(axis=1).sum()),
        "missing_by_column": {k: int(v) for k, v in X.isna().sum().items() if v},
        "duplicate_xy_rows_beyond_first": int(frame.duplicated().sum()),
        "duplicate_x_rows_beyond_first": int(X.duplicated().sum()),
        "unique_feature_groups": int(groups.nunique()),
        "conflicting_label_feature_groups": int((group_labels > 1).sum()),
        "duplicate_source_ids": None if ids is None else int(ids.duplicated().sum()),
        "categorical_values": {c: sorted(str(v) for v in X[c].dropna().unique()) for c in categorical},
        "numeric_ranges": {c: {"min": float(X[c].min()), "max": float(X[c].max())} for c in numeric},
        "row_policy": "keep_all_rows; split identical-feature groups together; no learned preprocessing",
    }
    return profile, groups


def main():
    for directory in (RAW, PREPARED, OUT):
        directory.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / "data_audit.json"
    old = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"datasets": {}}
    output = {"audited_at_utc": datetime.now(timezone.utc).isoformat(),
              "python": platform.python_version(), "pandas": pd.__version__, "datasets": {}}
    for name, (uci_id, slug, expected_rows, expected_features) in SOURCES.items():
        path = RAW / f"{name}.zip"
        url = f"https://archive.ics.uci.edu/static/public/{uci_id}/{slug}.zip"
        previous = old["datasets"].get(name, {})
        if path.exists():
            blob = path.read_bytes()
            if previous.get("archive_sha256") and sha256(blob) != previous["archive_sha256"]:
                raise ValueError(f"Archive changed since recorded audit: {name}")
            downloaded_at = previous.get("downloaded_at_utc")
        else:
            request = urllib.request.Request(url, headers={"User-Agent": "project3-week1-data-audit/0.1"})
            with urllib.request.urlopen(request, timeout=60) as response:
                blob = response.read()
            if previous.get("archive_sha256") and sha256(blob) != previous["archive_sha256"]:
                raise ValueError(f"Downloaded archive differs from recorded snapshot: {name}")
            with zipfile.ZipFile(io.BytesIO(blob)) as archive:
                if archive.testzip() is not None:
                    raise ValueError(f"Corrupted archive: {name}")
            path.write_bytes(blob)
            downloaded_at = datetime.now(timezone.utc).isoformat()
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            frame, categorical, mapping, ids = load_frame(name, archive)
            members = {member: sha256(archive.read(member)) for member in archive.namelist()
                       if not member.endswith("/")}
        if frame.shape != (expected_rows, expected_features + 1):
            raise ValueError(f"Unexpected shape for {name}: {frame.shape}")
        profile, groups = audit_frame(frame, categorical, ids)
        target_path = PREPARED / f"{name}.csv"
        frame.to_csv(target_path, index=False)
        groups.to_csv(PREPARED / f"{name}_groups.csv", index=False, header=["group"])
        profile.update({"uci_id": uci_id, "source_url": url, "downloaded_at_utc": downloaded_at,
                        "archive_sha256": sha256(blob), "archive_bytes": len(blob),
                        "member_sha256": members, "target_mapping": mapping,
                        "prepared_path": str(target_path.relative_to(ROOT)),
                        "prepared_sha256": sha256(target_path.read_bytes())})
        output["datasets"][name] = profile
        print(f"{name}: rows={profile['rows']} features={profile['features']} "
              f"classes={profile['class_counts']} missing={profile['missing_cells']} "
              f"duplicate_X={profile['duplicate_x_rows_beyond_first']}", flush=True)
    manifest_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
