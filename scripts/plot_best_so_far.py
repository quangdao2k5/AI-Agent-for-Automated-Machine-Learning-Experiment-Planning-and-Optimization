#!/usr/bin/env python
"""Plot best-so-far validation macro-F1 curves from session results."""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.storage import load_results, RESULTS_DIR


def compute_best_so_far(results) -> list[float | None]:
    """Compute cumulative best macro-F1 after each experiment."""
    best = None
    curve = []
    for r in results:
        if (r.status == "success" and r.mean_cv_macro_f1 is not None
                and math.isfinite(r.mean_cv_macro_f1)):
            if best is None or r.mean_cv_macro_f1 > best:
                best = r.mean_cv_macro_f1
        curve.append(best)
    return curve


def plot_session(dataset: str, seed: int, methods: list[str] | None = None,
                 output: str | None = None, *, run_id: str | None = None,
                 results_root: Path | None = None):
    """Plot best-so-far curves for one or more methods."""
    if run_id is None:
        raise ValueError("Choose an explicit run_id; legacy logs may contain multiple sessions")
    dataset_dir = (results_root or RESULTS_DIR) / dataset
    if not dataset_dir.exists():
        print(f"No results for dataset {dataset}")
        return

    if methods is None:
        methods = [d.name for d in dataset_dir.iterdir() if d.is_dir()
                   and (d / f"seed_{seed}" / (run_id or "") / "results.jsonl").exists()]

    if not methods:
        print(f"No methods found for {dataset} seed {seed}")
        return

    fig, ax = plt.subplots(figsize=(10, 6))

    for method in sorted(methods):
        session_dir = dataset_dir / method / f"seed_{seed}" / (run_id or "")
        results = load_results(session_dir)
        if not results:
            continue

        curve = compute_best_so_far(results)
        x = list(range(1, len(curve) + 1))
        y = [v if v is not None else float("nan") for v in curve]
        ax.plot(x, y, marker="o", markersize=4, label=method, linewidth=2)

    ax.set_xlabel("Experiment number")
    ax.set_ylabel("Best-so-far CV macro-F1")
    ax.set_title(f"Best-so-far — {dataset} (seed {seed})")
    ax.legend()
    ax.grid(True, alpha=0.3)

    if output is None:
        output = str(ROOT / "artifacts" / f"best_so_far_{dataset}_seed{seed}.png")

    Path(output).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Plot saved to: {output}")


def main():
    parser = argparse.ArgumentParser(description="Plot best-so-far curves")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--methods", nargs="*", default=None,
                        help="Methods to plot (auto-discover if omitted)")
    parser.add_argument("--output", default=None,
                        help="Output path for the plot")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--results-root", type=Path, default=None)
    args = parser.parse_args()
    plot_session(args.dataset, args.seed, args.methods, args.output,
                 run_id=args.run_id, results_root=args.results_root)


if __name__ == "__main__":
    main()
