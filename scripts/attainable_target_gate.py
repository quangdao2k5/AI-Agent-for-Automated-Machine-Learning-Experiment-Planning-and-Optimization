"""Export attainable requests from verified witnesses. Offline; never calls an LLM.

Witness solutions remain in evaluator artifacts, outside the exported requests.
This certifies fixed development-CV attainability, not a budget or test score.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import sklearn
from scripts.verify_published_targets import OUT, SOURCES, split_fingerprint
from src.data_manager import load_dataset, get_or_create_splits
from src.schemas import ExperimentResult
from src.storage import write_json_atomic
from src.validator import validate_config


def check_target(baseline, target, witness):
    if not all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1
               for v in (baseline, target, witness)):
        raise ValueError('Scores must be finite values in [0, 1]')
    if target > witness:
        raise ValueError('Target exceeds demonstrated attainable score')
    if target <= baseline:
        raise ValueError('Already achieved by initialization; not an improvement task')


def verify_hashes(root, manifest):
    if not manifest:
        raise ValueError('Missing evidence manifest')
    for relative, expected in manifest.items():
        path = (root / relative).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError('Missing or invalid evidence path: ' + relative)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Evidence changed: ' + relative)


def verified_score(result):
    """Recompute binary macro-F1 from each fold's confusion matrix."""
    if result['status'] != 'success' or not validate_config(ExperimentResult.from_dict(result).config).is_valid:
        raise ValueError('Failed or invalid witness configuration')
    scores = result['cv_scores']['macro_f1']
    matrices = result['confusion_matrices']
    if len(scores) != 3 or len(matrices) != 3:
        raise ValueError('Expected three development folds')
    for cm, score in zip(matrices, scores):
        a = np.asarray(cm)
        if a.shape != (2, 2) or not np.issubdtype(a.dtype, np.integer) or np.any(a < 0):
            raise ValueError('Invalid binary confusion matrix')
        tn, fp, fn, tp = (int(v) for v in a.ravel())
        recomputed = sum(2*n/(2*n+fp+fn) if 2*n+fp+fn else 0.0 for n in (tn, tp))/2
        if not math.isclose(recomputed, score, abs_tol=1e-12, rel_tol=0):
            raise ValueError('Score does not match confusion matrix')
    mean = float(np.mean(scores))
    if not math.isfinite(mean) or mean != result['mean_cv_macro_f1']:
        raise ValueError('Mean macro-F1 mismatch')
    return mean


def build_requests(certificate):
    if (certificate['status'] != 'verified_local_witnesses_not_a_budget_policy'
            or certificate['test_evaluated'] is not False
            or certificate['sklearn_version'] != sklearn.__version__):
        raise ValueError('Incompatible witness protocol/runtime')
    verify_hashes(ROOT, certificate['runtime_source_sha256'])
    verify_hashes(SOURCES, certificate['external_source_sha256'])
    verify_hashes(ROOT, certificate['local_result_sha256'])
    loaded = load_dataset('spambase')
    requests, excluded = [], []
    for row in certificate['rows']:
        if row['dataset'] != 'spambase' or row['test_evaluated'] is not False:
            raise ValueError('Unsupported dataset/protocol')
        split = get_or_create_splits('spambase', row['seed'], loaded_data=loaded)
        if row['data_sha256'] != loaded[3]['prepared_sha256'] or row['split_sha256'] != split_fingerprint(split):
            raise ValueError('Witness data/split mismatch')
        witness = json.loads((ROOT / row['result_file']).read_text())
        baseline_path = OUT / f"baseline_seed_{row['seed']}.json"
        for path in (row['result_file'], str(baseline_path.relative_to(ROOT))):
            if path not in certificate['local_result_sha256']:
                raise ValueError('Result missing from evidence manifest')
        baseline = json.loads(baseline_path.read_text())
        if (witness['config'] != row['witness_config']
                or witness['config']['seed'] != row['seed']
                or witness['config']['dataset'] != row['dataset']
                or baseline['config']['model_id'] != 'logistic_regression'
                or baseline['config']['seed'] != row['seed']):
            raise ValueError('Witness configuration mismatch')
        score, initial = verified_score(witness), verified_score(baseline)
        if row['target_cv'] != score or row['baseline_cv'] != initial:
            raise ValueError('Recorded target/baseline differs from measured score')
        if score <= initial:
            excluded.append({'result_file': row['result_file'], 'reason': 'already_met_by_initial_baseline'})
            continue
        check_target(initial, score, score)
        requests.append({'request_id': f"spambase_target_seed_{row['seed']}",
                         'dataset': 'spambase', 'seed': row['seed'],
                         'objective': 'reach_target', 'metric': 'mean_cv_macro_f1',
                         'baseline_cv': initial, 'target_cv': score})
    if len({r['request_id'] for r in requests}) != len(requests):
        raise ValueError('Multiple witnesses require explicit task selection')
    return requests, excluded


def main():
    path = OUT / 'witnesses.json'
    requests, excluded = build_requests(json.loads(path.read_text()))
    # No model/config/evidence paths appear in the Agent-facing request fields.
    write_json_atomic(ROOT / 'configs/grounded_requests_spambase.json', {
        'status': 'attainability_verified_pending_budget_calibration',
        'protocol': 'fixed_project_development_3fold_macro_f1', 'requests': requests})
    write_json_atomic(OUT / 'request_verification.json', {
        'valid_requests': len(requests), 'excluded': excluded, 'api_calls': 0,
        'test_evaluated': False, 'certificate_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    print(json.dumps({'valid_requests': len(requests), 'excluded': len(excluded), 'api_calls': 0}))


if __name__ == '__main__':
    main()
