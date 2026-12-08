import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scripts.attainable_target_gate import check_target, verify_hashes, verified_score
from scripts.verify_published_targets import compare_model_parameters, split_fingerprint


class AttainableTargetTests(unittest.TestCase):
    def test_target_must_be_attainable_and_not_already_met(self):
        check_target(.90, .93, .94)
        check_target(.90, .94, .94)
        for baseline, target, witness in [(.90, .95, .94), (.90, .90, .94),
                                          (.90, float('nan'), .94), (.9, 1.1, 1.1),
                                          (.9, True, .94)]:
            with self.assertRaises(ValueError):
                check_target(baseline, target, witness)

    def test_published_algorithm_cannot_be_silently_changed(self):
        for source, runtime in [({'criterion': 'entropy'}, {'criterion': 'gini'}),
                                ({'n_estimators': 10}, {'n_estimators': 100}),
                                ({'unknown_parameter': 1}, {})]:
            with self.assertRaises(ValueError):
                compare_model_parameters(source, runtime)
        compare_model_parameters({'random_state': None, 'n_jobs': -1, 'n_estimators': 100},
                                 {'random_state': 42, 'n_jobs': 1, 'n_estimators': 100})

    def test_split_hash_handles_arrays_and_detects_changed_fold(self):
        a = {'dev_indices': np.array([0, 1]), 'cv_folds': [[np.array([0]), np.array([1])]]}
        b = {'dev_indices': [0, 1], 'cv_folds': [[[0], [1]]]}
        self.assertEqual(split_fingerprint(a), split_fingerprint(b))
        b['cv_folds'] = [[[1], [0]]]
        self.assertNotEqual(split_fingerprint(a), split_fingerprint(b))

    def test_changed_evidence_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root/'result.json'
            p.write_text('{"score": 0.9}')
            manifest = {'result.json': hashlib.sha256(p.read_bytes()).hexdigest()}
            verify_hashes(root, manifest)
            p.write_text('{"score": 0.99}')
            with self.assertRaises(ValueError):
                verify_hashes(root, manifest)
            with self.assertRaises(ValueError):
                verify_hashes(root, {})

    def test_reported_f1_must_match_confusion_matrices(self):
        # Balanced binary sample: F1=0.8 for each class and hence macro-F1=0.8.
        r = {'experiment_id': 'fixture', 'config': {'model_id': 'decision_tree',
             'hyperparameters': {'max_depth': None, 'min_samples_leaf': 1},
             'preprocessing': {'numeric_imputation': 'mean', 'numeric_scaling': 'none'},
             'class_weight': None, 'dataset': 'spambase', 'seed': 42},
             'status': 'success', 'elapsed_seconds': 1,
             'cv_scores': {'macro_f1': [.8, .8, .8]},
             'mean_cv_macro_f1': float(np.mean([.8, .8, .8])),
             'confusion_matrices': [[[8, 2], [2, 8]]]*3}
        self.assertAlmostEqual(verified_score(r), .8)
        r['cv_scores']['macro_f1'][0] = .99
        with self.assertRaises(ValueError):
            verified_score(r)

    def test_historical_publisher_cannot_remove_suspension(self):
        from scripts import publish_request_caps
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'configs').mkdir()
            (root/'configs/request_budget_policy.json').write_text(json.dumps({
                'status': 'suspended_pending_attainable_target_calibration'}))
            with patch.object(publish_request_caps, 'ROOT', root):
                with self.assertRaisesRegex(RuntimeError, 'cannot reactivate'):
                    publish_request_caps.main()


if __name__ == '__main__':
    unittest.main()
