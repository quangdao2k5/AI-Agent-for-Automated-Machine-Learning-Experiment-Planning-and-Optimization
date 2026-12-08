"""Sequential search sessions with isolated logs and explicit proposer feedback."""
from __future__ import annotations

import fcntl
import hashlib
import json
import math
import platform
import time
import uuid
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from src.data_manager import get_or_create_splits, load_dataset
from src.proposer import Proposer, ProposerFatalError, ProposerBudgetExhausted
from src.runner import DEFAULT_TIMEOUT, run_experiment
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.storage import get_best_so_far, get_session_dir, save_result, write_json_atomic, load_results
from src.validator import check_duplicate, normalize_config, validate_config

MAX_RETRIES_PER_TURN = 3


def _run_session(
    proposer: Proposer,
    dataset: str,
    seed: int,
    budget: int = 20,
    method_name: str | None = None,
    *,
    run_id: str | None = None,
    results_root: Path | None = None,
    timeout: float | None = None,
    resume: bool = False,
    stop_after: int | None = None,
) -> list[ExperimentResult]:
    """Run one fresh session; refuse to append to an existing session.

    Each budget slot permits at most three proposals. Invalid/duplicate proposals
    are rejected through the proposer hook. Failed ML runs consume one slot and
    never fabricate a score. Use run_id to keep multiple runs of the same seed.
    """
    if type(budget) is not int or budget < 1:
        raise ValueError("budget must be a positive integer")
    if proposer.dataset != dataset or proposer.seed != seed:
        raise ValueError("Proposer dataset/seed differs from the session")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be an integer in [0, 2**32)")
    limit = DEFAULT_TIMEOUT if timeout is None else timeout
    if type(limit) not in (int, float) or not math.isfinite(limit) or limit < 0:
        raise ValueError("timeout must be finite and nonnegative (0 disables it)")
    method = method_name or proposer.name
    session_dir = get_session_dir(dataset, method, seed, run_id=run_id, results_root=results_root)
    manifest_path = session_dir / "session.json"
    if not resume and ((session_dir / "results.jsonl").exists() or manifest_path.exists()):
        raise FileExistsError(f"Session already exists: {session_dir}; choose a new run_id")
    data = load_dataset(dataset)
    X, y, groups, metadata = data
    splits = get_or_create_splits(dataset, seed, loaded_data=data)
    dev = splits["dev_indices"]
    X_dev, y_dev = X.iloc[dev], y.iloc[dev]
    folds = splits["cv_folds"]
    min_fold = min(len(tr) for tr, _ in folds)
    reg = proposer.registry
    split_content = {"dev": dev.tolist(), "test": splits["test_indices"].tolist(),
                     "folds": [[tr.tolist(), va.tolist()] for tr, va in folds]}
    source_root = Path(__file__).resolve().parent
    code_digest = hashlib.sha256()
    for path in sorted(source_root.rglob("*.py")):
        code_digest.update(str(path.relative_to(source_root)).encode())
        code_digest.update(b"\0" + path.read_bytes() + b"\0")
    manifest = {
        "schema_version": 2, "proposer": proposer.session_metadata(), "dataset": dataset, "seed": seed, "method": method,
        "run_id": run_id, "budget": budget, "max_proposal_attempts": MAX_RETRIES_PER_TURN,
        "timeout_seconds": DEFAULT_TIMEOUT if timeout is None else timeout,
        "source_sha256": code_digest.hexdigest(), "worker_threads": 1,
        "prepared_sha256": metadata["prepared_sha256"], "registry_sha256": reg.sha256,
        "splits_sha256": hashlib.sha256(json.dumps(split_content, sort_keys=True).encode()).hexdigest(),
        "versions": {p: version(p) for p in ("scikit-learn", "numpy", "pandas", "optuna", "openai")},
        "python_version": platform.python_version(),
        "started_at": datetime.now(timezone.utc).isoformat(), "status": "running",
    }
    if stop_after is not None and (type(stop_after) is not int or not 0 < stop_after < budget):
        raise ValueError('stop_after must be positive and less than total budget')
    checkpoint_path = session_dir / 'checkpoint.json'
    checkpoint = None
    if resume:
        previous = json.loads(manifest_path.read_text())
        if previous['status'] not in ('paused', 'interrupted', 'running'):
            raise ValueError('Only unfinished sessions can be resumed')
        for key in ('dataset', 'seed', 'method', 'run_id', 'budget', 'timeout_seconds', 'source_sha256',
                    'registry_sha256', 'prepared_sha256', 'splits_sha256', 'versions', 'python_version', 'proposer'):
            if previous.get(key) != manifest[key]:
                raise ValueError(f'Resume contract mismatch: {key}; use a new session after changing settings/code/data')
        history = load_results(session_dir)  # Refuse malformed/truncated JSONL; do not silently lose results.
        if len(history) > budget or len({r.experiment_id for r in history}) != len(history):
            raise ValueError('Invalid committed result count/IDs')
        for r in history:
            if r.config and (r.config.dataset != dataset or r.config.seed != seed or
                             r.config.experiment_id != r.experiment_id):
                raise ValueError('Committed result identity mismatch')
        if stop_after is not None and stop_after <= len(history):
            raise ValueError('stop_after must be after committed results')
        if checkpoint_path.exists():
            checkpoint = json.loads(checkpoint_path.read_text())
            if (type(checkpoint.get('turn')) is not int or not isinstance(checkpoint.get('attempts'), list)
                    or len(checkpoint['attempts']) > MAX_RETRIES_PER_TURN):
                raise ValueError('Malformed checkpoint')
            if checkpoint['turn'] > len(history):
                raise ValueError('Checkpoint is ahead of committed results')
            if checkpoint['turn'] < len(history):
                checkpoint = None  # Result committed before checkpoint cleanup/observe.
            if checkpoint and checkpoint.get('config'):
                payload = dict(checkpoint['config'])
                payload['preprocessing'] = PreprocessingConfig(**payload['preprocessing'])
                pending = ExperimentConfig(**payload)
                if (not validate_config(pending, reg, min_fold).is_valid
                        or check_duplicate(pending, [r.config for r in history if r.config], reg)
                        or pending.dataset != dataset or pending.seed != seed
                        or not checkpoint['attempts'] or checkpoint['attempts'][-1].get('status') != 'accepted'):
                    raise ValueError('Invalid pending checkpoint configuration')
        proposer.on_session_resume(session_dir, history)
        manifest = previous
        manifest['resume_count'] = manifest.get('resume_count', 0) + 1
        manifest.setdefault('resume_events', []).append({'timestamp': datetime.now(timezone.utc).isoformat(),
                                                        'committed_slots': len(history)})
        manifest['status'] = 'running'
        write_json_atomic(manifest_path, manifest)
    else:
        with manifest_path.open('x') as f:
            json.dump(manifest, f, indent=2, allow_nan=False)
        history = []
    config_history = [r.config for r in history if r.config is not None]
    start = time.perf_counter()
    try:
        if not resume:
            proposer.on_session_start(session_dir)
        for turn in range(len(history), budget):
            turn_start = time.perf_counter()
            state = checkpoint if checkpoint and checkpoint['turn'] == turn else {'turn': turn, 'attempts': [], 'config': None}
            attempts = state['attempts']
            config = None
            if state.get('config'):
                payload = dict(state['config'])
                payload['preprocessing'] = PreprocessingConfig(**payload['preprocessing'])
                config = ExperimentConfig(**payload)
                validation = validate_config(config, reg, min_fold)
                if (not validation.is_valid or check_duplicate(config, config_history, reg)
                        or config.dataset != dataset or config.seed != seed):
                    raise ValueError('Invalid pending checkpoint configuration')
            for attempt in range(len(attempts), MAX_RETRIES_PER_TURN) if config is None else []:
                # Reserve a proposal attempt before an external call. A killed
                # in-flight request has unknown usage, but cannot reset retries.
                attempts.append({'attempt': attempt + 1, 'status': 'requesting'})
                state['attempts'] = attempts
                write_json_atomic(checkpoint_path, state)
                try:
                    proposed = proposer.propose(history, budget - turn)
                except ProposerFatalError:
                    raise
                except Exception as exc:
                    attempts[-1] = {"attempt": attempt + 1, "status": "error", "reason": str(exc)}
                    write_json_atomic(checkpoint_path, state)
                    continue
                validation = validate_config(proposed, reg, min_fold)
                reasons = list(validation.errors)
                if validation.is_valid:
                    if proposed.dataset != dataset or proposed.seed != seed:
                        reasons.append("Proposal dataset/seed differs from the session")
                    if check_duplicate(proposed, config_history, reg):
                        reasons.append("Duplicate configuration (including registry defaults)")
                if reasons:
                    reason = "; ".join(reasons)
                    attempts[-1] = {"attempt": attempt + 1, "status": "rejected", "reason": reason}
                    write_json_atomic(checkpoint_path, state)
                    proposer.reject(proposed, reason)
                    continue
                config = normalize_config(proposed, reg)
                attempts[-1] = {"attempt": attempt + 1, "status": "accepted"}
                state['config'] = config.to_dict()
                write_json_atomic(checkpoint_path, state)
                break
            proposal_seconds = time.perf_counter() - turn_start
            if config is None:
                result = ExperimentResult(
                    experiment_id=uuid.uuid4().hex[:12], config=None, status="error",
                    failure_stage="proposal", error_message=f"No valid config after {MAX_RETRIES_PER_TURN} attempts")
            else:
                config_history.append(config)
                result = run_experiment(config, X_dev, y_dev, folds,
                                        metadata["numeric_columns"], metadata["categorical_columns"],
                                        registry=reg, min_train_fold_size=min_fold, timeout=timeout)
            result.proposal_seconds = proposal_seconds
            result.proposal_attempts = attempts
            result.turn_elapsed_seconds = time.perf_counter() - turn_start
            save_result(result, session_dir)
            history.append(result)
            proposer.observe(result)
            checkpoint_path.unlink(missing_ok=True)
            checkpoint = None
            best = get_best_so_far(history)
            score = f"{result.mean_cv_macro_f1:.4f}" if result.mean_cv_macro_f1 is not None else "N/A"
            best_score = f"{best.mean_cv_macro_f1:.4f}" if best is not None else "N/A"
            model = result.config.model_id if result.config is not None else "(proposal failed)"
            print(f"  [{turn + 1:2d}/{budget}] {model:25s} {result.status:7s} F1={score} best={best_score}", flush=True)
            if stop_after is not None and len(history) >= stop_after:
                break
        manifest["status"] = "completed" if len(history) == budget else "paused"
    except ProposerBudgetExhausted as exc:
        manifest['status'] = 'budget_exhausted'
        manifest['stop_reason'] = str(exc)
    except BaseException:
        manifest["status"] = "interrupted"
        raise
    finally:
        manifest["completed_slots"] = len(history)
        manifest["wall_seconds"] = manifest.get("wall_seconds", 0.0) + time.perf_counter() - start
        manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
        write_json_atomic(manifest_path, manifest)
        proposer.on_session_end()
    print(f"Results saved to: {session_dir}")
    return history


def run_session(proposer, dataset, seed, budget=20, method_name=None, *, run_id=None,
                results_root=None, timeout=None, resume=False, stop_after=None):
    """Fresh or exact-contract resumed session, exclusively locked per directory.

    Results are committed before observe; resume reconciles the audit from results.
    Pending ML may be rerun after a hard kill, with the same experiment ID. Only
    committed results count toward budget. API usage interrupted before a response
    is received is unknown; no exactly-once external-call claim is made.
    """
    directory = get_session_dir(dataset, method_name or proposer.name, seed,
                                run_id=run_id, results_root=results_root)
    with (directory / '.session.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Another process holds this session lock') from None
        try:
            return _run_session(proposer, dataset, seed, budget, method_name, run_id=run_id,
                                results_root=results_root, timeout=timeout, resume=resume, stop_after=stop_after)
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
