import unittest

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score

from scripts.feedback_threshold_guard import both_f1, guard


class ThresholdEvidenceTests(unittest.TestCase):
    def test_counts_and_explanation_follow_observations(self):
        y = np.array([0, 0, 1, 1] * 10)
        p = np.tile([.20, .52, .54, .8], 10)
        decision = guard(y, [p, p], np.arange(len(y)), '0.55')
        row = decision['evidence'][0]
        self.assertEqual(row['changes'], {'TN': 10, 'FP': -10, 'FN': 10, 'TP': -10})
        self.assertIn('TP -10', decision['explanation'][0])
        self.assertAlmostEqual(row['macro_f1_delta'], f1_score(y, p >= .55, average='macro') -
                               f1_score(y, p >= .5, average='macro'))
        self.assertEqual(decision['applied'], '0.50')

    def test_requires_both_repeats_and_preserves_groups(self):
        y = np.tile([0, 1], 12)
        p = np.tile([.2, .45], 12)
        groups = np.repeat(np.arange(12), 2)
        self.assertEqual(guard(y, [p, p], groups, '0.40')['applied'], '0.40')
        already_perfect = np.tile([.2, .8], 12)
        mixed = guard(y, [p, already_perfect], groups, '0.40')
        self.assertEqual(mixed['applied'], '0.50')
        # Every sampled group contains exactly one member of each class.
        self.assertAlmostEqual(mixed['evidence'][0]['bootstrap_q05'], 2 / 3)

    def test_macro_f1_matches_sklearn_for_single_class_draws(self):
        for truth, pred in [([1, 1], [1, 1]), ([0, 0], [1, 1]), ([0, 1, 0], [1, 1, 0])]:
            counts = confusion_matrix(truth, pred, labels=[0, 1]).reshape(1, 4)
            self.assertAlmostEqual(both_f1(counts)[0], f1_score(truth, pred, labels=[0, 1],
                                                                average='macro', zero_division=0))
