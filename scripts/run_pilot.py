#!/usr/bin/env python
"""Pilot: run Random Search and Optuna TPE on breast_cancer to measure timing."""
from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
import logging
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.proposers.random_search import RandomSearchProposer
from src.proposers.optuna_search import OptunaSearchProposer
from src.session import run_session
from src.storage import get_best_so_far, write_json_atomic

logging.basicConfig(level=logging.WARNING)

DATASET = "breast_cancer"
SEED = 42
BUDGET = 20


def summarize(results, method_name):
    """Print timing and best-so-far at milestones."""
    print(f"\n{'='*60}")
    print(f"  {method_name}  —  {len(results)} experiments")
    print(f"{'='*60}")

    times = [r.elapsed_seconds for r in results]
    print(f"  Total experiment time: {sum(times):.1f}s")
    print(f"  Mean per experiment:   {sum(times)/len(times):.3f}s")
    print(f"  Max single experiment: {max(times):.3f}s")

    # Best-so-far at milestones
    for milestone in (m for m in (5, 10, 20) if m <= len(results)):
        subset = results[:milestone]
        best = get_best_so_far(subset)
        f1 = f"{best.mean_cv_macro_f1:.4f}" if best else "N/A"
        model = best.config.model_id if best else "N/A"
        print(f"  Best@{milestone:2d}: F1={f1}  model={model}")

    # Model distribution
    models = {}
    for r in results:
        m = r.config.model_id if r.config is not None else "proposal_failed"
        models[m] = models.get(m, 0) + 1
    print(f"  Model distribution: {dict(sorted(models.items()))}")

    # Per-experiment detail
    print(f"\n  {'#':>3s}  {'Model':25s}  {'Status':7s}  {'F1':>8s}  {'Time':>6s}")
    best_so_far = None
    for i, r in enumerate(results):
        if r.status == "success" and r.mean_cv_macro_f1 is not None:
            if best_so_far is None or r.mean_cv_macro_f1 > best_so_far:
                best_so_far = r.mean_cv_macro_f1
        f1 = f"{r.mean_cv_macro_f1:.4f}" if r.mean_cv_macro_f1 is not None else "N/A"
        bsf = f"{best_so_far:.4f}" if best_so_far is not None else "N/A"
        print(f"  {i+1:3d}  {(r.config.model_id if r.config is not None else 'proposal_failed'):25s}  {r.status:7s}  {f1:>8s}  {r.elapsed_seconds:5.2f}s  best={bsf}")

    return {
        "method": method_name,
        "n_experiments": len(results),
        "total_time_s": sum(times),
        "mean_time_s": sum(times) / len(times),
        "max_time_s": max(times),
        "best_at_5": get_best_so_far(results[:5]).mean_cv_macro_f1 if len(results) >= 5 and get_best_so_far(results[:5]) else None,
        "best_at_10": get_best_so_far(results[:10]).mean_cv_macro_f1 if len(results) >= 10 and get_best_so_far(results[:10]) else None,
        "best_at_20": get_best_so_far(results[:20]).mean_cv_macro_f1 if len(results) >= 20 and get_best_so_far(results[:20]) else None,
        "model_counts": dict(sorted(models.items())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=DATASET)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--budget", type=int, default=BUDGET)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args()
    if args.budget < 1 or not 0 <= args.seed < 2**32 or not math.isfinite(args.timeout) or args.timeout < 0:
        parser.error("Require budget > 0, seed in [0, 2**32), finite timeout >= 0")
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:8]
    out = args.output_dir or ROOT / "artifacts/pilots" / run_id
    # Never overwrite a previous pilot or silently mix its trials.
    out.mkdir(parents=True, exist_ok=False)
    results_root = out / "sessions"
    pilot_data = {"dataset": args.dataset, "seed": args.seed, "budget": args.budget,
                  "run_id": run_id, "timeout_seconds": args.timeout, "methods": {}}
    for proposer_cls in (RandomSearchProposer, OptunaSearchProposer):
        proposer = proposer_cls(args.dataset, args.seed)
        t0 = time.perf_counter()
        results = run_session(proposer, args.dataset, args.seed, args.budget,
                              run_id=run_id, results_root=results_root, timeout=args.timeout)
        summary = summarize(results, proposer.name)
        summary["wall_time_s"] = time.perf_counter() - t0
        summary["n_success"] = sum(r.status == "success" for r in results)
        summary["milestones"] = {str(n): get_best_so_far(results[:n]).mean_cv_macro_f1
                                  if get_best_so_far(results[:n]) else None
                                  for n in (5, 10, 20) if n <= len(results)}
        pilot_data["methods"][proposer.name] = summary
        if isinstance(proposer, OptunaSearchProposer):
            trials = [{"number": t.number, "state": t.state.name, "params": t.params,
                       "value": t.value, "user_attrs": t.user_attrs} for t in proposer._study.trials]
            write_json_atomic(out / "optuna_trials.json", {"trials": trials})
    write_json_atomic(out / "pilot_results.json", pilot_data)
    from scripts.plot_best_so_far import plot_session
    plot_session(args.dataset, args.seed, ["random_search", "optuna_tpe"],
                 str(out / "pilot_best_so_far.png"), run_id=run_id, results_root=results_root)
    print(f"Pilot evidence: {out}")


if __name__ == "__main__":
    main()
