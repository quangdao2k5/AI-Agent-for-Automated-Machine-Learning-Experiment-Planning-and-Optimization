"""Durable matched sessions. Resume accepted output without a second API call."""
import json
from pathlib import Path
from scripts.planning_v7_repair.decision import build_request, validate_response
from scripts.grounded_suite import read
from src.storage import write_json_atomic, get_best_so_far
from src.schemas import ExperimentResult
from src.runner import run_experiment
from src.registry import get_registry
from src.llm.integrity import decode_config
from src.llm.client import LLMOutputError
from src.proposer import ProposerBudgetExhausted
from src.validator import validate_config

TERMINAL = ('completed', 'budget_exhausted', 'invalid_output_stop')


def run_llm(session, case, bundle, initial, folder, client, *, executor=run_experiment,
            max_slots=24, recover_cpu=False):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'state.json'
    if path.exists():
        state = read(path)
        if state['session'] != session or state['results'][0] != initial.to_dict():
            raise ValueError('Resume identity mismatch')
    else:
        state = {'session': session, 'results': [initial.to_dict()], 'events': [], 'status': 'running'}
        write_json_atomic(path, state)
    if state['status'] in TERMINAL:
        return state
    registry = get_registry()
    while len(state['results']) < max_slots:
        history = [ExperimentResult.from_dict(r) for r in state['results']]
        turn = len(history) + 1
        prior_plans = [{'experiment_id': e['experiment_id'],
                        **{k:e['decision'][k] for k in ('hypothesis', 'expected_outcome', 'reflection', 'next_plan')}}
                       for e in state['events'] if e['status'] == 'executed']
        attempts = [e for e in state['events'][state.get('event_prefix_count', 0):] if e['turn'] == turn]
        pending = attempts[-1] if attempts and attempts[-1]['status'] in ('response', 'accepted', 'executing') else None
        if attempts and attempts[-1]['status'] == 'requesting':
            raise RuntimeError('Interrupted request: reconcile ledger before retry')
        if pending is None:
            if len(attempts) >= 4:
                state['status'] = 'invalid_output_stop'
                break
            messages, schema, supplied = build_request(history, bundle['metadata'],
                    feedback=session['method'] == 'with_feedback', previous_plans=prior_plans,
                    validation_errors=[e['error'] for e in attempts if 'error' in e])
            pending = {'turn': turn, 'attempt': len(attempts)+1, 'experiment_id': f'turn_{turn:02d}',
                       'messages': messages, 'schema': schema, 'supplied': supplied, 'status': 'requesting'}
            state['events'].append(pending)
            write_json_atomic(path, state)
            try:
                response = client.chat(messages, response_schema=schema)
            except ProposerBudgetExhausted:
                pending['status'] = 'budget_exhausted'
                state['status'] = 'budget_exhausted'
                break
            except LLMOutputError:
                pending.update(status='rejected', error='Incomplete/refused output; no experiment executed')
                write_json_atomic(path, state)
                continue
            # Persist raw response before parsing or starting expensive ML work.
            pending.update(status='response', raw_response=response.text, response_id=response.response_id)
            write_json_atomic(path, state)
        try:
            config, decision, audit = validate_response(pending['raw_response'], pending['schema'],
                    pending['supplied'], history, dataset=f"openml_{case['data_id']}", seed=case['seed'],
                    experiment_id=pending['experiment_id'])
            verdict = validate_config(config, registry, min(len(tr) for tr, _ in bundle['folds']))
            if not verdict.is_valid:
                raise ValueError('; '.join(verdict.errors))
        except (ValueError, TypeError, KeyError) as exc:
            pending.update(status='rejected', error=str(exc))
            write_json_atomic(path, state)
            continue
        if 'config' in pending and decode_config(pending['config'], registry) != config:
            raise ValueError('Stored execution configuration differs from original response')
        if pending['status'] == 'executing' and not recover_cpu:
            raise RuntimeError('Unfinished CPU trial; inspect before --recover-cpu')
        if pending['status'] == 'executing':
            pending['cpu_recoveries'] = pending.get('cpu_recoveries', 0) + 1
        pending.update(config=config.to_dict(), decision=decision, audit=audit, status='executing')
        write_json_atomic(path, state)
        result = executor(config, bundle['X'], bundle['y'], bundle['folds'], list(bundle['X'].columns), [], timeout=120)
        if result.config != config or result.experiment_id != config.experiment_id:
            raise ValueError('Execution/result binding mismatch')
        state['results'].append(result.to_dict())
        pending['status'] = 'executed'
        write_json_atomic(path, state)
        print(session['id'], turn, config.model_id, result.status, result.mean_cv_macro_f1, flush=True)
    if len(state['results']) == max_slots:
        state['status'] = 'completed'
    best = get_best_so_far([ExperimentResult.from_dict(r) for r in state['results']])
    state['best_cv'] = best.mean_cv_macro_f1 if best else None
    write_json_atomic(path, state)
    return state
