#!/usr/bin/env python
"""Run one API-backed Agent pilot; preserve decisions, usage and interrupted runs."""
from __future__ import annotations

import argparse
import math
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data_manager import get_dataset_summary
from src.llm.client import LLMClient
from src.proposer import ProposerFatalError
from src.proposers.llm_agent import LLMAgentProposer
from src.session import run_session
from src.storage import get_best_so_far, write_json_atomic


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="breast_cancer")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--budget", type=int, default=10)
    parser.add_argument('--resume', action='store_true', help='Continue exact same unfinished session')
    parser.add_argument('--pause-after', type=int, default=None, help='Pause after this total number of committed slots')
    parser.add_argument("--model", default=None, help="Uses OPENAI_MODEL from environment/.env when omitted")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--api-timeout", type=float, default=60)
    parser.add_argument("--max-output-tokens", type=int, default=2000)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args()
    if (args.budget < 1 or not 0 <= args.seed < 2**32 or args.max_output_tokens < 1
            or not math.isfinite(args.timeout) or args.timeout <= 0
            or not math.isfinite(args.api_timeout) or args.api_timeout <= 0):
        parser.error("Require positive budget/token limit/timeouts and valid unsigned seed")
    if args.resume and (args.output_dir is None or args.run_id is None):
        parser.error('--resume requires --output-dir and --run-id from the original session')
    if args.pause_after is not None and not 0 < args.pause_after < args.budget:
        parser.error('--pause-after must be positive and less than budget')
    summary = get_dataset_summary(args.dataset, args.seed)
    client = LLMClient(model=args.model, max_tokens=args.max_output_tokens, request_timeout=args.api_timeout)
    proposer = LLMAgentProposer(args.dataset, args.seed, llm_client=client, dataset_summary=summary)
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:8]
    out = args.output_dir or ROOT / "artifacts/week5" / run_id
    if args.resume:
        if not out.is_dir():
            parser.error('Resume output directory does not exist')
    else:
        out.mkdir(parents=True, exist_ok=False)
    print(f"Agent pilot: {args.dataset}, seed={args.seed}, budget={args.budget}, model={client.model}", flush=True)
    try:
        results = run_session(proposer, args.dataset, args.seed, args.budget,
                              run_id=run_id, results_root=out / "sessions", timeout=args.timeout,
                              resume=args.resume, stop_after=args.pause_after)
    except ProposerFatalError as exc:
        print(f"{exc}. Partial audit retained in {out}", file=sys.stderr)
        return 1
    if len(results) < args.budget:
        print(f'Pilot paused at {len(results)}/{args.budget}; use --resume with unchanged settings and paths')
        return 0
    best = get_best_so_far(results)
    payload = {"dataset": args.dataset, "seed": args.seed, "run_id": run_id,
               "budget": args.budget, "n_experiments": len(results),
               "n_success": sum(r.status == "success" for r in results),
               "best_cv_macro_f1": best.mean_cv_macro_f1 if best else None,
               "best_model": best.config.model_id if best else None,
               "llm_settings": client.settings(), "api_usage": proposer.get_usage_summary(),
               "test_score_evaluated": False}
    write_json_atomic(out / "pilot_results.json", payload)
    from scripts.plot_best_so_far import plot_session
    plot_session(args.dataset, args.seed, [proposer.name], str(out / "best_so_far.png"),
                 run_id=run_id, results_root=out / "sessions")
    print(f"Pilot completed: {payload['n_success']}/{len(results)} success; best CV={payload['best_cv_macro_f1']}")
    print(f"Evidence saved to: {out}")
    return 0 if payload["n_success"] == args.budget else 1


if __name__ == "__main__":
    raise SystemExit(main())
