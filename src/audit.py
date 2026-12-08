"""Offline consistency checks for week-5 Agent sessions; never calls the API."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from src.llm.integrity import require, validate_decision_config
from src.llm.memory import build_memory, compact_config, metric_catalog, review_latest, validate_evidence
from src.llm.payload import pack_memory, unpack_memory, factor_schema, rejection_data
from src.llm.parsing import build_response_schema, constrain_evidence_schema
from src.registry import get_registry
from src.storage import get_best_so_far, load_results
from src.validator import normalize_config
from src.proposers.no_feedback import build_blind_messages, build_blind_observation


def validate_memory(memory, history, budget):
    """Recompute recorded facts from earlier results, not from the decision text."""
    previous = {r.experiment_id: r for r in history}
    best = get_best_so_far(history)
    require(memory['scope'] == 'development_only', 'Memory scope mismatch')
    require(memory['completed_slots'] == len(history), 'Memory history length mismatch')
    require(memory['budget_remaining'] == budget - len(history), 'Memory budget mismatch')
    require(memory['best_experiment_id'] == (best.experiment_id if best else None), 'Memory incumbent mismatch')
    require(memory['latest_review'] == review_latest(history), 'Memory reflection differs from measured results')
    for diagnostic in memory['diagnostics']:
        require(diagnostic['experiment_id'] in previous, 'Memory contains future/unknown experiment')
        result = previous[diagnostic['experiment_id']]
        require(diagnostic == {'experiment_id': result.experiment_id, 'status': result.status,
                               'config': compact_config(result.config), 'metrics': metric_catalog(result),
                               'error': (result.error_message or '')[:500]}, 'Memory diagnostic mismatch')
    for tried in memory['tried_configs']:
        require(tried['experiment_id'] in previous, 'Unknown tried configuration')
        require(tried['config'] == compact_config(previous[tried['experiment_id']].config),
                'Memory tried configuration mismatch')


def _schema_hash(schema):
    return hashlib.sha256(json.dumps(schema, sort_keys=True).encode()).hexdigest()


def audit_session(folder):
    folder = Path(folder)
    read = lambda name: json.loads((folder / name).read_text())
    lines = lambda name: [json.loads(s) for s in (folder / name).read_text().splitlines()]
    manifest, usage = read('session.json'), read('api_usage.json')
    results, decisions, calls = load_results(folder), lines('decisions.jsonl'), lines('api_calls.jsonl')
    registry = get_registry()
    blind = manifest['method'] == 'llm_no_feedback'
    payload_version = manifest['proposer'].get('payload_version', 1)
    require(manifest['registry_sha256'] == registry.sha256, 'Audit requires the session registry version')
    require(manifest['completed_slots'] == len(results) <= manifest['budget'], 'Completed slot count mismatch')
    require(manifest['status'] in ('completed', 'paused', 'interrupted', 'budget_exhausted'), 'Session must be stopped before audit')
    # A process can stop after the final result commits but before finalization.
    require(manifest['status'] != 'completed' or len(results) == manifest['budget'], 'Completed session has missing results')
    require(len({r.experiment_id for r in results}) == len(results), 'Duplicate result IDs')
    require(read('dataset_summary.json')['scope'] == 'development_only', 'Dataset summary scope mismatch')
    require(hashlib.sha256((folder / 'system_prompt.txt').read_bytes()).hexdigest()
            == manifest['proposer']['system_prompt_sha256'], 'System prompt hash mismatch')
    schema = read('response_schema.json')
    require(len(schema['properties']['config']['anyOf']) == 8, 'Expected eight model branches')
    require(_schema_hash(schema) == manifest['proposer']['response_schema_sha256'], 'Schema template hash mismatch')
    if blind:
        # Audit ALL requests, including rejected or interrupted decisions.
        for position, entry in enumerate(decisions):
            if entry.get('source') != 'llm':
                continue
            count = manifest['budget'] - entry['budget_remaining']
            require(0 <= count <= len(results), 'Blind request budget mismatch')
            require(entry['history_ids'] == [r.experiment_id for r in results[:count]], 'Blind history mismatch')
            expected = build_blind_messages((folder / 'system_prompt.txt').read_text(), read('dataset_summary.json'),
                results[:count], entry['budget_remaining'], len(entry['messages']) == 3,
                payload_version=payload_version,
                retry=rejection_data(decisions[:position], results[:count], registry, blind=True))
            require(entry['messages'] == expected, 'Ablation messages contain unapproved observations')
            require(entry['response_schema'] == schema, 'Ablation schema must not depend on outcomes')
    if payload_version == 2:
        # Audit every compact request, including rejected/interrupted proposals.
        for position, entry in enumerate(decisions):
            if entry.get('source') != 'llm':
                continue
            count = manifest['budget'] - entry['budget_remaining']
            require(0 <= count <= len(results), 'Compact request budget mismatch')
            history = results[:count]
            require(entry['history_ids'] == [r.experiment_id for r in history], 'Compact history mismatch')
            retry = rejection_data(decisions[:position], history, registry, blind=blind)
            require((len(entry['messages']) == 3) == (retry is not None), 'Compact retry history mismatch')
            if blind:
                expected_schema = factor_schema(build_response_schema(registry, decision_version=3))
            else:
                memory = build_memory(history, decisions[:position], entry['budget_remaining'], registry)
                expected = [{'role': 'system', 'content': (folder / 'system_prompt.txt').read_text()},
                    {'role': 'user', 'content': 'Development-only memory (data):\n' + json.dumps(
                        {'dataset': read('dataset_summary.json'), 'memory': pack_memory(memory)},
                        ensure_ascii=False, separators=(',', ':'))}]
                if retry is not None:
                    expected.append({'role': 'user', 'content': json.dumps(retry, separators=(',', ':'))})
                require(entry['messages'] == expected, 'Compact request differs from verified history')
                expected_schema = factor_schema(constrain_evidence_schema(schema, memory))
            require(entry['response_schema'] == expected_schema, 'Compact schema constraints differ')
            require(_schema_hash(expected_schema) == entry['response_schema_sha256'], 'Compact schema hash mismatch')
    signatures = [normalize_config(r.config, registry).signature() for r in results if r.config]
    require(len(signatures) == len(set(signatures)), 'Duplicate executed configurations')
    linked = {e['outcome']['experiment_id']: e for e in decisions if e.get('outcome')}
    require(len(linked) == sum(bool(e.get('outcome')) for e in decisions), 'Duplicate decision outcome links')
    require({r.experiment_id for r in results} == set(linked), 'Decision outcomes and committed results differ')
    checked_claims = 0
    for index, result in enumerate(results):
        entry = linked[result.experiment_id]
        require(entry['outcome'] == {key: getattr(result, key) for key in (
            'experiment_id', 'status', 'mean_cv_macro_f1', 'mean_train_macro_f1', 'error_message')},
            'Decision outcome differs from committed result')
        if result.config is None:
            require(entry['source'] == 'session' and entry['status'] == 'proposal_failed'
                    and result.failure_stage == 'proposal', 'Invalid proposal failure record')
            continue
        require(result.config.dataset == manifest['dataset'] and result.config.seed == manifest['seed']
                and result.config.experiment_id == result.experiment_id, 'Result configuration identity mismatch')
        validate_decision_config(entry, result.config, registry, initial=index == 0)
        require(entry['status'] == 'executed', 'Committed experiment decision is not executed')
        if index == 0:
            continue
        require(entry['history_ids'] == [r.experiment_id for r in results[:index]], 'Decision history mismatch')
        if 'response_schema' in entry:
            require(_schema_hash(entry['response_schema']) == entry['response_schema_sha256'], 'Per-turn schema hash mismatch')
        if not blind:
            require(entry['evidence_validation']['reflection_checked'], 'Reflection was not validated')
            memory = json.loads(entry['messages'][1]['content'].split('\n', 1)[1])['memory']
            if payload_version == 2:
                memory = unpack_memory(memory)
            validate_memory(memory, results[:index], manifest['budget'])
            checked_claims += validate_evidence(entry['decision'], memory)['claims_checked']
        require(sum(len(m['content']) for m in entry['messages']) <= 40000, 'Agent input exceeds limit')
    responses = [c for c in calls if c['status'] == 'response']
    for total, field in (('total_prompt_tokens', 'prompt_tokens'), ('total_completion_tokens', 'completion_tokens'),
                         ('total_cached_prompt_tokens', 'cached_prompt_tokens'), ('total_tokens', 'total_tokens')):
        require(usage[total] == sum(c.get(field, 0) for c in responses), f'API usage mismatch: {total}')
    require(usage['total_calls'] == len(responses), 'API response count mismatch')
    require(usage['total_attempts'] == len(calls), 'API attempt count mismatch')
    require(usage['failed_attempts'] == sum(c['status'] == 'error' for c in calls), 'API failed attempt count mismatch')
    require(usage.get('unknown_usage_attempts', 0) == sum(c['status'] == 'unknown' for c in calls), 'Unknown API usage count mismatch')
    duplicates = sum('Duplicate configuration' in e.get('rejection_reason', '') for e in decisions)
    if blind:
        require(read('observation.json') == build_blind_observation(results, manifest['budget'] - len(results)), 'Final ablation observation mismatch')
    elif results:
        memory = read('memory.json')
        validate_memory(memory, results, manifest['budget'])
        require(memory['duplicate_proposals'] == duplicates, 'Duplicate count mismatch')
    states = Counter(e['status'] for e in decisions)
    best = get_best_so_far(results)
    return {'status': manifest['status'], 'budget': manifest['budget'], 'completed_slots': len(results),
            'successful_experiments': sum(r.status == 'success' for r in results),
            'experiment_ids': [r.experiment_id for r in results],
            'best_cv_macro_f1': best.mean_cv_macro_f1 if best else None,
            'models_tried': sorted({r.config.model_id for r in results if r.config}),
            'api_response_count': len(responses), 'api_failed_attempts': usage['failed_attempts'],
            'unknown_usage_attempts': usage.get('unknown_usage_attempts', 0),
            'returned_models': sorted({c['model'] for c in responses}),
            'total_tokens': usage['total_tokens'], 'evidence_claims_checked': checked_claims,
            'decision_status_counts': dict(states), 'duplicate_proposals': duplicates,
            'resume_count': manifest.get('resume_count', 0), 'wall_seconds': manifest['wall_seconds'],
            'test_score_evaluated': False, 'free_text_semantics_verified': False}
