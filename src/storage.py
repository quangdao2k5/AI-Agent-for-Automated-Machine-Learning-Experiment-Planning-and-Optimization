"""JSONL-based experiment result storage."""
from __future__ import annotations

import json
import math
import os
import re
import tempfile
from pathlib import Path

from src.schemas import ExperimentResult

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"


def get_session_dir(dataset: str, method: str, seed: int, *,
                    run_id: str | None = None, results_root: Path | None = None) -> Path:
    """Return (and create) the directory for a benchmark session."""
    for label in (dataset, method, run_id):
        if label is not None and not re.fullmatch(r"[A-Za-z0-9_-]+", label):
            raise ValueError(f"Invalid storage label: {label!r}")
    d = (results_root or RESULTS_DIR) / dataset / method / f"seed_{seed}"
    if run_id is not None:
        d = d / run_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_json_atomic(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            json.dump(payload, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def save_result(result: ExperimentResult, session_dir: Path) -> Path:
    """Append one result to the session's results.jsonl file."""
    session_dir.mkdir(parents=True, exist_ok=True)
    path = session_dir / "results.jsonl"
    payload = (path.read_text() if path.exists() else '') + json.dumps(
        result.to_dict(), ensure_ascii=False, allow_nan=False) + "\n"
    # Sessions are small; atomic replacement prevents a half-written JSONL row
    # from turning a process interruption into an unresumable history.
    with tempfile.NamedTemporaryFile(mode='w', dir=session_dir, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    return path


def load_results(session_dir: Path) -> list[ExperimentResult]:
    """Read all results from a session directory."""
    path = session_dir / "results.jsonl"
    if not path.exists():
        return []
    results = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            results.append(ExperimentResult.from_dict(json.loads(line)))
    return results


def get_best_so_far(
    results: list[ExperimentResult],
) -> ExperimentResult | None:
    """Return the incumbent: result with highest mean_cv_macro_f1.

    Among ties, the one evaluated first (earliest in list) wins,
    matching the evaluation protocol.
    Only considers results with status "success".
    """
    best: ExperimentResult | None = None
    for r in results:
        if (r.status != "success" or r.mean_cv_macro_f1 is None
                or not math.isfinite(r.mean_cv_macro_f1)):
            continue
        if best is None or r.mean_cv_macro_f1 > best.mean_cv_macro_f1:
            best = r
    return best
