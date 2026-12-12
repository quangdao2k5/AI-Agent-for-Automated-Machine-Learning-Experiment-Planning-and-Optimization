"""Read-only cost accounting from recorded API usage; never calls the API."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.audit import audit_session
from src.benchmark import estimate_cost
from src.storage import write_json_atomic
from src.versioning import verify_release

OUT = Path(__file__).resolve().parent


def main():
    verify_release(ROOT / 'artifacts/week6/freeze_v1/manifest.json')
    contract = json.loads((OUT / 'probe.json').read_text())
    rows = []
    for method in contract['methods']:
        folder = OUT / 'sessions' / contract['dataset'] / method / 'seed_42'
        audit = audit_session(folder)
        if audit['status'] != 'completed' or audit['completed_slots'] != 20:
            raise ValueError('Only complete 20-slot sessions support this cost projection')
        usage = json.loads((folder / 'api_usage.json').read_text())
        calls = [json.loads(s) for s in (folder / 'api_calls.jsonl').read_text().splitlines()]
        pricing = contract['pricing']
        known = estimate_cost(calls, pricing)
        input_tokens = usage['total_prompt_tokens']
        cached_tokens = usage['total_cached_prompt_tokens']
        output_tokens = usage['total_completion_tokens']
        # Holding the same measured token volumes, remove all cache savings.
        no_cache = (input_tokens * pricing['input_per_million_usd'] + output_tokens * pricing['output_per_million_usd']) / 1e6
        row = {'method': method, 'completed_ml_slots': audit['completed_slots'],
               'successful_ml_experiments': audit['successful_experiments'],
               'api_responses': usage['total_calls'], 'http_attempts_recorded': usage['total_attempts'],
               'api_errors': usage['failed_attempts'], 'unknown_usage_attempts': usage.get('unknown_usage_attempts', 0),
               'returned_models': audit['returned_models'],
               'input_tokens': input_tokens, 'cached_input_tokens': cached_tokens,
               'uncached_input_tokens': input_tokens - cached_tokens,
               'output_tokens': output_tokens, 'total_tokens': usage['total_tokens'],
               'input_cost_usd': (input_tokens-cached_tokens)*pricing['input_per_million_usd']/1e6,
               'cached_input_cost_usd': cached_tokens*pricing['cached_input_per_million_usd']/1e6,
               'output_cost_usd': output_tokens*pricing['output_per_million_usd']/1e6,
               'estimated_known_cost_usd': known,
               'same_token_volume_without_cache_usd': no_cache,
               'mean_cost_per_response_usd': known/usage['total_calls'],
               'duplicate_proposals': audit['duplicate_proposals'],
               'decision_status_counts': audit['decision_status_counts'],
               'usage_incomplete': any(c['status'] != 'response' for c in calls),
               'api_log_sha256': hashlib.sha256((folder/'api_calls.jsonl').read_bytes()).hexdigest()}
        rows.append(row)
    cost = sum(r['estimated_known_cost_usd'] for r in rows)
    no_cache = sum(r['same_token_volume_without_cache_usd'] for r in rows)
    payload = {'date': '2026-10-23', 'dataset': contract['dataset'], 'seed': 42,
               'model': contract['settings']['model'], 'pricing': contract['pricing'], 'runs': rows,
               'probe_total_usd': cost, 'probe_usage_incomplete': any(r['usage_incomplete'] for r in rows),
               'projection': {'planned_sessions': 45, 'llm_sessions': 18, 'local_baseline_sessions': 27,
                   'runs_per_llm_method': 9,
                   'same_usage_and_cache_as_probe_usd': 9*cost,
                   'same_token_volume_without_cache_usd': 9*no_cache,
                   'twice_observed_token_volume_without_cache_usd': 18*no_cache,
                   'scenarios_are_not_spending_caps': True,
                   'additional_to_cost_probe': True},
               'main_benchmark_started': False, 'test_evaluated': False,
               'notes': ['Usage measured from API responses; USD estimated from dated Standard price, not invoice.',
                         'One development dataset/seed per method; other datasets/retries can change token use.',
                         'Two cost-probe sessions only; do not continue full matrix before user decision.']}
    write_json_atomic(OUT/'cost_summary.json', payload)
    print(json.dumps(payload, indent=2))


if __name__ == '__main__':
    main()
