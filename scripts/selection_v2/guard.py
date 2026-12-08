"""Empirically calibrated input estimate, never a provider token-count guarantee."""
from decimal import Decimal
import hashlib
import json
import tiktoken
from src.llm.payload import factor_schema
from src.proposer import ProposerBudgetExhausted, ProposerFatalError
from scripts.grounded_runtime.budget import amount, prior_spend, spend

MODEL = 'gpt-5-mini-2025-08-07'


def serialized_request(messages, schema):
    if not messages or any(not isinstance(m.get('content'), str) for m in messages):
        raise ValueError('Only text chat messages supported')
    return json.dumps({'messages': messages, 'response_format': {
        'type': 'json_schema', 'json_schema': {
            'name': 'experiment_decision', 'strict': True, 'schema': factor_schema(schema)}}},
        ensure_ascii=False, separators=(',', ':'))


def estimate(messages, schema, profile):
    if profile['model'] not in ('gpt-5-mini-2025-08-07','gpt-4.1-mini-2025-04-14','gpt-5.4-nano-2026-03-17') or profile['encoding'] != 'o200k_base':
        raise ValueError('Uncalibrated model or tokenizer')
    if type(profile['overhead_tokens']) is not int or profile['overhead_tokens'] < 0:
        raise ValueError('Invalid calibrated overhead')
    wire = serialized_request(messages, schema)
    n = len(tiktoken.get_encoding(profile['encoding']).encode(wire, disallowed_special=()))
    return {'local_tokens': n, 'input_tokens_reserved': n + profile['overhead_tokens'],
            'request_sha256': hashlib.sha256(wire.encode()).hexdigest()}


def quote(messages, schema, config, profile):
    if config['model']['id'] != profile['model']:
        raise ValueError('Model/profile mismatch')
    if type(config['max_output_tokens']) is not int or config['max_output_tokens'] <= 0:
        raise ValueError('Invalid output limit')
    q = estimate(messages, schema, profile)
    if q['input_tokens_reserved'] > config['model']['context']:
        raise ProposerFatalError('Input exceeds configured envelope')
    q['reserved_usd'] = float((amount(q['input_tokens_reserved']) * amount(config['model']['input']) +
                             amount(config['max_output_tokens']) * amount(config['model']['output'])) / Decimal(1_000_000))
    return q


def admission(root, config, rows, session, case_cap, request_quote):
    if any(r['status'] != 'response' or r.get('budget_anomaly') for r in rows):
        raise ProposerFatalError('Unreconciled or anomalous request; no automatic retry')
    if len(rows) >= config['max_stage_api_attempts']:
        raise ProposerBudgetExhausted('stage_api_attempt_limit')
    reserve = amount(request_quote['reserved_usd'])
    checks = [('case', spend([r for r in rows if r['session'] == session]), amount(case_cap)),
              ('stage', spend(rows), amount(config['stage_cap_usd'])),
              ('shared', prior_spend(root, config) + spend(rows), amount(config['shared_cap_usd']))]
    for label, used, cap in checks:
        if used + reserve > cap:
            raise ProposerBudgetExhausted(label + '_usd_limit')
    return float(reserve)
