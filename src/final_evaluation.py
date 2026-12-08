"""Select only by development CV, refit on development and evaluate holdout once."""
import fcntl
import hashlib
import json
import multiprocessing as mp
from pathlib import Path
import time

import joblib
from sklearn.metrics import f1_score, balanced_accuracy_score, confusion_matrix
from threadpoolctl import threadpool_limits

from src.data_manager import load_dataset, get_or_create_splits
from src.llm.integrity import require
from src.pipeline_builder import build_pipeline
from src.storage import load_results, get_best_so_far, write_json_atomic
from src.versioning import source_sha256


@threadpool_limits.wrap(limits=1)
def _fit_test(config, X, y, split, meta, model_path):
    pipeline = build_pipeline(config, meta['numeric_columns'], meta['categorical_columns'], random_state=config.seed)
    dev, test = split['dev_indices'], split['test_indices']
    pipeline.fit(X.iloc[dev], y.iloc[dev])
    prediction = pipeline.predict(X.iloc[test])
    joblib.dump(pipeline, model_path)
    return {'status': 'success', 'test_macro_f1': float(f1_score(y.iloc[test], prediction, average='macro')),
            'test_balanced_accuracy': float(balanced_accuracy_score(y.iloc[test], prediction)),
            'test_confusion_matrix': confusion_matrix(y.iloc[test], prediction, labels=[0, 1]).tolist(),
            'development_samples': len(dev), 'test_samples': len(test)}


def _worker(sender, args):
    try:
        sender.send(_fit_test(*args))
    except Exception as exc:
        sender.send({'status': 'error', 'error': f'{type(exc).__name__}: {exc}'})
    finally:
        sender.close()


def evaluate_final(session_dir, *, timeout=120):
    """Idempotent per committed result log; failures retained, never pick a fallback model."""
    folder = Path(session_dir)
    require(type(timeout) in (int, float) and 0 < timeout < float('inf'), 'Invalid final evaluation timeout')
    with (folder / '.session.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Session is still running') from None
        manifest = json.loads((folder / 'session.json').read_text())
        require(manifest['status'] in ('completed', 'budget_exhausted'), 'Search must finish before test evaluation')
        require(manifest['source_sha256'] == source_sha256(), 'Final evaluation source differs from search')
        results = load_results(folder)
        require(manifest['completed_slots'] == len(results), 'Result count mismatch')
        result_bytes = (folder / 'results.jsonl').read_bytes() if (folder / 'results.jsonl').exists() else b''
        fingerprint = hashlib.sha256(result_bytes).hexdigest()
        best = get_best_so_far(results)
        identity = {'results_sha256': fingerprint, 'selected_experiment_id': best.experiment_id if best else None,
                    'source_sha256': manifest['source_sha256'], 'timeout_seconds': timeout,
                    'selection_metric': 'mean_cv_macro_f1', 'selection_uses_test': False}
        final_path = folder / 'final_evaluation.json'
        if final_path.exists():
            saved = json.loads(final_path.read_text())
            require(all(saved.get(k) == v for k, v in identity.items()), 'Final evaluation identity differs')
            if saved['status'] == 'success':
                require((folder / 'model.joblib').exists() and hashlib.sha256((folder / 'model.joblib').read_bytes()).hexdigest()
                        == saved['model_sha256'], 'Saved final model missing or changed')
            return saved
        if best is None:
            payload = {**identity, 'status': 'no_successful_configuration'}
            write_json_atomic(final_path, payload)
            return payload
        require(best.config.dataset == manifest['dataset'] and best.config.seed == manifest['seed'], 'Selected config identity mismatch')
        data = load_dataset(manifest['dataset'])
        X, y, _, meta = data
        split = get_or_create_splits(manifest['dataset'], manifest['seed'], loaded_data=data)
        split_content = {'dev': split['dev_indices'].tolist(), 'test': split['test_indices'].tolist(),
                         'folds': [[tr.tolist(), va.tolist()] for tr, va in split['cv_folds']]}
        require(meta['prepared_sha256'] == manifest['prepared_sha256'] and
                hashlib.sha256(json.dumps(split_content, sort_keys=True).encode()).hexdigest() == manifest['splits_sha256'],
                'Final evaluation data/split differs from search')
        temp_model = folder / 'model.pending.joblib'
        ctx = mp.get_context('spawn')
        receiver, sender = ctx.Pipe(duplex=False)
        process = ctx.Process(target=_worker, args=(sender, (best.config, X, y, split, meta, temp_model)), daemon=True)
        start = time.perf_counter()
        started = False
        try:
            process.start(); started = True; sender.close()
            payload = receiver.recv() if receiver.poll(max(0, timeout - (time.perf_counter() - start))) else {'status': 'timeout'}
        except (EOFError, OSError, RuntimeError) as exc:
            payload = {'status': 'error', 'error': f'{type(exc).__name__}: {exc}'}
        finally:
            receiver.close(); sender.close()
            if started:
                if process.is_alive(): process.terminate()
                process.join(timeout=2)
                if process.is_alive(): process.kill(); process.join()
                process.close()
        payload.update(identity, elapsed_seconds=time.perf_counter() - start,
                       selected_config=best.config.to_dict(), selected_cv_macro_f1=best.mean_cv_macro_f1)
        if payload['status'] == 'success':
            temp_model.replace(folder / 'model.joblib')
            payload['model_sha256'] = hashlib.sha256((folder / 'model.joblib').read_bytes()).hexdigest()
        else:
            temp_model.unlink(missing_ok=True)
        write_json_atomic(final_path, payload)
        return payload
