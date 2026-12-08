"""Confirm a 20-slot request budget after calibration, within the same $1 envelope.

This is a prospective small confirmation, not a model comparison or main benchmark.
"""
import copy
import fcntl
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import scripts.run_budget_calibration as cal
from scripts.continue_budget_calibration import bounded_costs, partial
from src.proposer import ProposerFatalError
from src.storage import write_json_atomic


def confirmation_config(original, spent):
    config = copy.deepcopy(original)
    config.update(version='request-confirmation-20-v1', total_cap_usd=min(.10, original['total_cap_usd']-spent),
                  session_cap_usd=.05, max_api_attempts=28)
    if config['total_cap_usd'] < .0216:
        raise ValueError('Insufficient remaining budget for confirmation')
    config['models'] = [s for s in config['models'] if s['id']=='gpt-5-nano-2025-08-07']
    config['cases'] = [c for c in config['cases'] if c['id'] in ('mixed_search', 'high_dim_target')]
    for case in config['cases']: case['slots'] = 20
    return config


def main():
    prior = ROOT / 'artifacts/week7/budget_calibration_v2_20261025'
    out = ROOT / 'artifacts/week7/budget_confirmation_20'
    with (prior / '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old = json.loads((prior / 'contract.json').read_text())
        for name, digest in old['sources'].items():
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
                raise ValueError('Frozen source changed: ' + name)
        summaries = json.loads((prior / 'summary.json').read_text())
        if len(summaries) != 48:
            raise ValueError('Finish the 48-cell calibration first')
        spent = bounded_costs(cal.read_rows(prior / 'ledger.jsonl'), conservative=True)
        config = confirmation_config(old['config'], spent)
        sources = dict(old['sources'])
        sources[str(Path(__file__).relative_to(ROOT))] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        sources['scripts/continue_budget_calibration.py'] = hashlib.sha256((ROOT/'scripts/continue_budget_calibration.py').read_bytes()).hexdigest()
        contract = {'config': config, 'sources': sources, 'prior_conservative_usd': spent,
                    'prior_ledger_sha256': hashlib.sha256((prior/'ledger.jsonl').read_bytes()).hexdigest(),
                    'rationale': 'Prospective check of 0.05 USD per 20-slot request on mixed/missing and high-dimensional cases, both seeds. Model selected after calibration; not an unbiased model comparison.'}
        out.mkdir(parents=True, exist_ok=True)
        if (out/'contract.json').exists():
            if json.loads((out/'contract.json').read_text()) != contract:
                raise ValueError('Confirmation contract changed')
        else: write_json_atomic(out/'contract.json', contract)
        cal.costs = bounded_costs
        reports = []
        for seed in config['seeds']:
            for case in config['cases']:
                spec = config['models'][0]
                folder = out/'sessions'/f"{case['id']}/seed_{seed}/{spec['id']}"
                if (folder/'decisions.jsonl').exists() and not (folder/'summary.json').exists():
                    row = partial(case, seed, spec, out)
                else:
                    try: row = cal.run_one(case, seed, spec, config, out)
                    except ProposerFatalError: row = partial(case, seed, spec, out)
                calls = [r for r in cal.read_rows(out/'ledger.jsonl') if r['session']==row['session']]
                row['usage_incomplete'] = any(r['status']!='response' for r in calls)
                row['conservative_spend_usd'] = bounded_costs(calls, conservative=True)
                write_json_atomic(folder/'summary.json', row)
                reports.append(row)
                write_json_atomic(out/'summary.json', reports)
                upper = spent + bounded_costs(cal.read_rows(out/'ledger.jsonl'), conservative=True) + config['prior_attempt_reserve_usd']
                if upper > 1.: raise ValueError('Overall envelope violated')
                print(json.dumps({'progress':len(reports), 'status':row['status'], 'combined_conservative_usd':upper}), flush=True)

if __name__ == '__main__': main()
