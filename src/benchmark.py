"""Frozen experiment matrix, resumption, final evaluation and lossless summaries."""
import csv
import fcntl
import hashlib
import json
import statistics
from pathlib import Path

from src.audit import audit_session
from src.final_evaluation import evaluate_final
from src.llm.client import LLMClient
from src.llm.integrity import require
from src.proposers.llm_agent import LLMAgentProposer
from src.proposers.no_feedback import NoFeedbackProposer
from src.proposers.optuna_search import OptunaSearchProposer
from src.proposers.random_search import RandomSearchProposer
from src.proposers.rule_based import RuleBasedProposer
from src.proposers.replay import ReplayProposer
from src.session import run_session
from src.storage import get_best_so_far, load_results, write_json_atomic
from src.versioning import ROOT, verify_release

LOCAL = {'random_search': RandomSearchProposer, 'optuna_tpe': OptunaSearchProposer, 'rule_based': RuleBasedProposer}
TERMINAL = ('completed', 'budget_exhausted')


def make_proposer(method, dataset, seed, settings, client=None):
    if method in LOCAL:
        return ReplayProposer(LOCAL[method](dataset, seed))
    cls = {'llm_agent': LLMAgentProposer, 'llm_no_feedback': NoFeedbackProposer}[method]
    settings = dict(settings)
    payload_version = settings.pop("payload_version", 1)
    return cls(dataset, seed, llm_client=client or LLMClient(**settings), payload_version=payload_version)


def estimate_cost(calls, pricing):
    responses = [c for c in calls if c['status'] == 'response']
    if any(c['model'] != pricing['model'] for c in responses):
        return None
    return sum(((c['prompt_tokens'] - c.get('cached_prompt_tokens', 0)) * pricing['input_per_million_usd']
               + c.get('cached_prompt_tokens', 0) * pricing['cached_input_per_million_usd']
               + c['completion_tokens'] * pricing['output_per_million_usd']) / 1e6 for c in responses)


def summarize_matrix(output):
    output = Path(output)
    contract = json.loads((output / 'benchmark.json').read_text())
    rows = []
    for item in contract['matrix']:
        folder = output / item['path']
        row = {**item, 'status': 'missing', 'completed_slots': 0, 'successful_experiments': 0,
               'best_cv_macro_f1': None, 'test_macro_f1': None, 'final_status': None,
               'wall_seconds': None, 'api_tokens': 0, 'estimated_known_api_cost_usd': 0,
               'api_usage_incomplete': False, 'curve': [], 'milestones': {}}
        if (folder / 'session.json').exists():
            manifest = json.loads((folder / 'session.json').read_text())
            results = load_results(folder)
            best = get_best_so_far(results)
            row.update(status=manifest['status'], completed_slots=len(results),
                       successful_experiments=sum(r.status == 'success' for r in results),
                       best_cv_macro_f1=best.mean_cv_macro_f1 if best else None, wall_seconds=manifest.get('wall_seconds'))
            seconds = 0
            for i, result in enumerate(results, 1):
                seconds += result.turn_elapsed_seconds or 0
                incumbent = get_best_so_far(results[:i])
                row['curve'].append({'slot': i, 'best_cv_macro_f1': incumbent.mean_cv_macro_f1 if incumbent else None,
                                     'cumulative_turn_seconds': seconds})
            for milestone in (5, 10, 20):
                if milestone <= contract['budget'] and (len(results) >= milestone or manifest['status'] == 'budget_exhausted'):
                    incumbent = get_best_so_far(results[:milestone])
                    row['milestones'][str(milestone)] = incumbent.mean_cv_macro_f1 if incumbent else None
            if (folder / 'final_evaluation.json').exists():
                final = json.loads((folder / 'final_evaluation.json').read_text())
                row.update(test_macro_f1=final.get('test_macro_f1'), final_status=final['status'])
            if (folder / 'api_usage.json').exists():
                usage = json.loads((folder / 'api_usage.json').read_text())
                calls = [json.loads(s) for s in (folder / 'api_calls.jsonl').read_text().splitlines()]
                row.update(api_tokens=usage['total_tokens'], estimated_known_api_cost_usd=estimate_cost(calls, contract['pricing']),
                           api_usage_incomplete=any(c['status'] != 'response' for c in calls))
        rows.append(row)
    aggregates = []
    for dataset, method in sorted({(r['dataset'], r['method']) for r in rows}):
        group = [r for r in rows if r['dataset'] == dataset and r['method'] == method]
        aggregate = {'dataset': dataset, 'method': method, 'planned_runs': len(group),
                     'terminal_runs': sum(r['status'] in TERMINAL for r in group)}
        for metric in ('best_cv_macro_f1', 'test_macro_f1'):
            values = [r[metric] for r in group if r['status'] in TERMINAL and r[metric] is not None]
            aggregate[metric] = {'n': len(values), 'mean': statistics.mean(values) if values else None,
                                 'sample_std': statistics.stdev(values) if len(values) > 1 else None}
        aggregates.append(aggregate)
    report = {'release_sha256': contract['release_sha256'], 'pilot': contract['pilot'], 'runs': rows, 'aggregates': aggregates}
    write_json_atomic(output / 'summary.json', report)
    fields = [k for k in rows[0] if k not in ('curve', 'milestones')]
    with (output / 'summary.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: row[k] for k in fields} for row in rows)
    return report


def _run_matrix(output, release_path, *, pilot=False, datasets=None, methods=None, seeds=None,
               resume=False, pause_after=None, client_factory=None):
    verify_release(release_path)
    config = json.loads((ROOT / 'configs/benchmark.json').read_text())
    allowed_data = [config['pilot']['dataset']] if pilot else config['datasets']
    allowed_seeds = [config['pilot']['seed']] if pilot else config['seeds']
    datasets, methods, seeds = datasets or allowed_data, methods or config['methods'], seeds or allowed_seeds
    require(set(datasets) <= set(allowed_data) and set(methods) <= set(config['methods']) and set(seeds) <= set(allowed_seeds),
            'Matrix selection outside frozen protocol')
    require(len(datasets) == len(set(datasets)) and len(methods) == len(set(methods)) and len(seeds) == len(set(seeds)), 'Duplicate matrix entries')
    budget = config['pilot']['budget'] if pilot else config['budget']
    require(pause_after is None or type(pause_after) is int and 0 < pause_after < budget, 'Invalid pause point')
    matrix = [{'dataset': d, 'method': m, 'seed': s, 'path': f'sessions/{d}/{m}/seed_{s}'}
              for d in datasets for s in seeds for m in methods]
    contract = {'release_sha256': hashlib.sha256(Path(release_path).read_bytes()).hexdigest(),
                'pilot': pilot, 'budget': budget, 'matrix': matrix, 'pricing': config['pricing'],
                'llm': config['llm'], 'mock': client_factory is not None}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    path = output / 'benchmark.json'
    if path.exists():
        require(resume and json.loads(path.read_text()) == contract, 'Existing matrix requires --resume with the same frozen contract')
    else:
        require(not resume, 'No benchmark to resume')
        write_json_atomic(path, contract)
    try:
        for item in matrix:
            folder = output / item['path']
            manifest_path = folder / 'session.json'
            previous = json.loads(manifest_path.read_text()) if manifest_path.exists() else None
            if not previous or previous['status'] not in TERMINAL:
                # Pause is a committed-slot count, not an additional budget.
                if previous and pause_after and previous.get('completed_slots', 0) >= pause_after:
                    continue
                client = client_factory(item['method']) if client_factory and item['method'] not in LOCAL else None
                proposer = make_proposer(item['method'], item['dataset'], item['seed'], config['llm'], client)
                run_session(proposer, item['dataset'], item['seed'], budget, results_root=output / 'sessions',
                            timeout=config['timeout_seconds'], resume=previous is not None, stop_after=pause_after)
            current = json.loads(manifest_path.read_text())
            if current['status'] in TERMINAL:
                if item['method'] not in LOCAL:
                    write_json_atomic(folder / 'audit.json', audit_session(folder))
                evaluate_final(folder, timeout=config['final_timeout_seconds'])
    finally:
        report = summarize_matrix(output)
    return report


def run_matrix(output, release_path, **kwargs):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    with (output / '.benchmark.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Another process holds this benchmark matrix') from None
        return _run_matrix(output, release_path, **kwargs)
