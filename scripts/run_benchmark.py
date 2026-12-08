#!/usr/bin/env python
"""Run the frozen five-method matrix; --pilot uses only Breast Cancer, six slots."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import run_matrix, summarize_matrix
from src.proposer import ProposerFatalError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--freeze', type=Path)
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--datasets', nargs='+')
    parser.add_argument('--methods', nargs='+')
    parser.add_argument('--seeds', nargs='+', type=int)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--pause-after', type=int)
    parser.add_argument('--summarize-only', action='store_true')
    args = parser.parse_args()
    if args.summarize_only:
        report = summarize_matrix(args.output_dir)
    else:
        if not args.freeze: parser.error('--freeze is required')
        try:
            report = run_matrix(args.output_dir, args.freeze, pilot=args.pilot, datasets=args.datasets,
                methods=args.methods, seeds=args.seeds, resume=args.resume, pause_after=args.pause_after)
        except (ValueError, ProposerFatalError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
    for row in report['runs']:
        print(f"{row['dataset']}/{row['method']}/{row['seed']}: {row['status']} ({row['completed_slots']} slots), final={row['final_status']}")
    return 1 if any(row['final_status'] in ('error', 'timeout') for row in report['runs']) else 0


if __name__ == '__main__':
    raise SystemExit(main())
