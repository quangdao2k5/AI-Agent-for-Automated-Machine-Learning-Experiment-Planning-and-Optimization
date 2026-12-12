"""Two development-only sessions for cost measurement, not the benchmark matrix."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.audit import audit_session
from src.benchmark import make_proposer, estimate_cost
from src.session import run_session
from src.storage import write_json_atomic
from src.versioning import verify_release

OUT = Path(__file__).resolve().parent


def main():
    verify_release(ROOT / 'artifacts/week6/freeze_v1/manifest.json')
    config = json.loads((ROOT / 'configs/benchmark.json').read_text())
    contract = {'purpose': 'cost measurement before budget decision; not main benchmark',
                'dataset': 'breast_cancer', 'seed': 42, 'budget': 20,
                'methods': ['llm_agent', 'llm_no_feedback'], 'settings': config['llm'],
                'pricing': {**config['pricing'], 'checked_on': '2026-10-23'},
                'test_evaluation': False}
    path = OUT / 'probe.json'
    if path.exists() and json.loads(path.read_text()) != contract:
        raise ValueError('Probe contract changed')
    write_json_atomic(path, contract)
    for method in contract['methods']:
        folder = OUT / 'sessions' / contract['dataset'] / method / 'seed_42'
        manifest = json.loads((folder / 'session.json').read_text()) if (folder / 'session.json').exists() else None
        if not manifest or manifest['status'] not in ('completed', 'budget_exhausted'):
            proposer = make_proposer(method, contract['dataset'], 42, config['llm'])
            run_session(proposer, contract['dataset'], 42, 20, results_root=OUT / 'sessions',
                        timeout=120, resume=manifest is not None)
        audit = audit_session(folder)
        write_json_atomic(folder / 'audit.json', audit)
        calls = [json.loads(s) for s in (folder / 'api_calls.jsonl').read_text().splitlines()]
        print(json.dumps({'method': method, 'api_tokens': audit['total_tokens'],
                          'estimated_known_cost_usd': estimate_cost(calls, contract['pricing'])}), flush=True)


if __name__ == '__main__':
    main()
