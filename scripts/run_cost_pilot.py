#!/usr/bin/env python
"""Run only the two budgeted development sessions; no held-out test or matrix."""
import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.audit import audit_session
from src.benchmark import make_proposer, estimate_cost
from src.session import run_session
from src.storage import write_json_atomic
from src.versioning import verify_release


def run(output, release, *, resume=False, pause_after=None):
    verify_release(release)
    config = json.loads((ROOT / 'configs/compact_pilot.json').read_text())
    # Fixed development scope; deliberately not a configurable benchmark launcher.
    if (config['dataset'] != 'breast_cancer' or config['methods'] != ['llm_agent', 'llm_no_feedback']
            or config['budget'] != 20 or config['llm']['max_session_cost_usd'] > .05
            or config['test_evaluation'] is not False):
        raise ValueError('Cost pilot exceeds the reviewed scope')
    contract = {**config, 'release_sha256': hashlib.sha256(Path(release).read_bytes()).hexdigest(),
                'total_session_caps_usd': 2 * config['llm']['max_session_cost_usd']}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    with (output / '.pilot.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = output / 'probe.json'
        if path.exists():
            if not resume or json.loads(path.read_text()) != contract:
                raise ValueError('Existing pilot needs --resume with identical settings/release')
        elif resume:
            raise ValueError('No pilot to resume')
        else:
            write_json_atomic(path, contract)
        summary = {}
        for method in config['methods']:
            folder = output / 'sessions' / config['dataset'] / method / f"seed_{config['seed']}"
            manifest_path = folder / 'session.json'
            previous = json.loads(manifest_path.read_text()) if manifest_path.exists() else None
            if (not previous or previous['status'] not in ('completed', 'budget_exhausted')) and not (
                    previous and pause_after and previous['completed_slots'] >= pause_after):
                proposer = make_proposer(method, config['dataset'], config['seed'], config['llm'])
                run_session(proposer, config['dataset'], config['seed'], config['budget'],
                            results_root=output / 'sessions', timeout=config['timeout_seconds'],
                            resume=previous is not None, stop_after=pause_after)
            audit = audit_session(folder)
            write_json_atomic(folder / 'audit.json', audit)
            calls = [json.loads(s) for s in (folder / 'api_calls.jsonl').read_text().splitlines()]
            summary[method] = {**audit, 'estimated_known_cost_usd': estimate_cost(calls, config['pricing']),
                               'usage_incomplete': any(c['status'] != 'response' for c in calls)}
            write_json_atomic(output / 'summary.json', summary)
            print(json.dumps({'method': method, **summary[method]}, ensure_ascii=False), flush=True)
        return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--release', type=Path, required=True)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--pause-after', type=int)
    args = parser.parse_args()
    if args.pause_after is not None and not 0 < args.pause_after < 20:
        parser.error('pause-after must be between 1 and 19')
    run(args.output_dir, args.release, resume=args.resume, pause_after=args.pause_after)


if __name__ == '__main__':
    main()
