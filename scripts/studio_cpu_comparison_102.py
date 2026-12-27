"""Add the two CPU search methods from 079 to the three fixed 093 cases, offline.

Run with web/studio/.venv/bin/python -m scripts.studio_cpu_comparison_102.
Requires the three archives identified by scripts.studio_hypothesis_study.
Only the first eight trials, data, splits, evaluation and resource limits are
shared by all methods. Random/TPE use the 40-item catalogue of the batch agent.
"""
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
import json
from statistics import mean
from tempfile import TemporaryDirectory
from pathlib import Path

import numpy as np
import optuna
from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits

from scripts import studio_engine as engine
from scripts.check_studio_hypothesis import digest
from scripts.studio_five_methods import OBJECTIVE, evaluate_arm
from scripts.studio_hypothesis_study import BRANCHES, CASES, EVIDENCE, dataset, require
from src.storage import write_json_atomic

REFERENCE = EVIDENCE / "093-three-datasets.json"
OUTPUT = EVIDENCE / "102-five-methods.json"
ARMS = ("random", "tpe")


def read_reference():
    return json.loads(REFERENCE.read_text())


def select(key):
    ref = read_reference()
    info, (X, y, split, folds, goal), _, _ = dataset(key)
    require(info == ref["protocol"]["cases"][key], f"{key}: split/source changed")
    require(goal == OBJECTIVE and info["seed"] == 42, "Wrong objective or seed")
    dev = split["dev_indices"]
    train = X.iloc[dev].reset_index(drop=True)
    labels = y.iloc[dev].reset_index(drop=True)
    meta = engine.base.make_dataset_summary("upload", train, labels, list(train.columns), [])
    actions = engine.base.catalogue("upload", engine.SEED, meta)
    by_id = {a["id"]: a for a in actions}
    require(len(by_id) == 40, "Unexpected 079 catalogue")
    case = dict(actions=actions, seed=engine.SEED, cap=info["cap"])
    curves = {}

    def load(aid):
        if aid not in curves:
            curves[aid] = engine.curve(by_id[aid], train, labels, folds)
        return curves[aid]

    optuna.logging.set_verbosity(optuna.logging.ERROR)
    with threadpool_limits(limits=1), TemporaryDirectory() as tmp:
        warm = [dict(id=a["id"], config=a["config"], **engine.choose_point(load(a["id"]), goal))
                for a in actions[:8]]
        require(digest(warm) == ref["warmup_sha256"][key], f"{key}: 093 warmup mismatch")
        rows = {}
        for arm in ARMS:
            run = evaluate_arm(case, arm, Path(tmp), load, audit=True)
            ids = run["trial_ids"]
            require(ids[:8] == list(by_id)[:8] and len(set(ids)) == len(ids) == 24, "Invalid trials")
            require(run["stop"] == "complete" and run["requests"] == 0, "Not CPU only")
            winner = run["winner"]
            require(winner == max(ids, key=run["scores"].get), "Unexpected winner")
            rows[arm] = dict(trials=ids, cv=[run["scores"][i] for i in ids],
                             winning_trial=ids.index(winner)+1, config=by_id[winner]["config"],
                             cutoff=run["cutoff"])
            print(key, arm, "locked", winner, flush=True)
    return dict(partitions_sha256=info["partitions_sha256"], warmup_sha256=digest(warm),
                catalogue_sha256=digest(actions), selections=rows)


def score(job):
    key, locked = job
    ref = read_reference()
    info, (X, y, split, _, _), _, _ = dataset(key)
    require(info["partitions_sha256"] == locked["partitions_sha256"], "Split changed")
    dev, test = split["dev_indices"], split["test_indices"]
    results = {}
    with threadpool_limits(limits=1):
        for arm in (*ARMS, *BRANCHES):
            row = (locked["selections"][arm] if arm in ARMS
                   else ref["runs"][key][arm]["result"])
            config = engine.decode_config(row["config"], engine.get_registry())
            pred = engine.fit(config, X, y, dev, test, scores=True)
            metrics = engine.metrics(y.iloc[test], pred, row["cutoff"])
            value = f1_score(y.iloc[test], pred >= row["cutoff"], average="macro")
            require(np.isfinite(pred).all() and abs(value-metrics["macro_f1"]) < 1e-12,
                    "Macro-F1 mismatch")
            if arm in BRANCHES:
                require(row["test"] == metrics and row["trial_count"] == 24,
                        f"{key}/{arm}: 093 test mismatch")
            results[arm] = metrics
    return results


def main():
    keys = list(CASES)
    ref = read_reference()
    with ProcessPoolExecutor(max_workers=3) as pool:
        locked = dict(zip(keys, pool.map(select, keys), strict=True))
        # All six new CV decisions are fixed before scoring on the held-out rows.
        fingerprint = digest(locked)
        scores = dict(zip(keys, pool.map(score, locked.items()), strict=True))
        require(fingerprint == digest(locked), "Selections changed")
    means = {a: mean(scores[k][a]["macro_f1"] for k in keys) for a in (*ARMS, *BRANCHES)}
    result = dict(reference=REFERENCE.name, reference_digest=digest(ref),
                  versions={p: version(p) for p in ("optuna", "scikit-learn", "numpy")},
                  seed=42, trials=24, locked=locked, selection_digest=fingerprint,
                  tests=scores, mean_test_macro_f1=means)
    if OUTPUT.exists():
        require(json.loads(OUTPUT.read_text()) == result, "Different from saved evidence")
    else:
        write_json_atomic(OUTPUT, result)
    print(json.dumps(means, indent=2))


if __name__ == "__main__":
    main()
