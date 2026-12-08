"""Tests for src.data_manager (integration — requires prepared data files)."""
import json
import unittest
from pathlib import Path

import numpy as np

from src.data_manager import load_dataset, create_splits, get_or_create_splits, SPLITS_DIR


class TestLoadDataset(unittest.TestCase):

    def test_breast_cancer_shape(self):
        X, y, groups, meta = load_dataset("breast_cancer")
        self.assertEqual(len(X), 569)
        self.assertEqual(X.shape[1], 30)

    def test_breast_cancer_target_binary(self):
        _, y, _, _ = load_dataset("breast_cancer")
        self.assertEqual(set(y.unique()), {0, 1})

    def test_groups_length(self):
        X, _, groups, _ = load_dataset("breast_cancer")
        self.assertEqual(len(groups), len(X))

    def test_metadata_keys(self):
        _, _, _, meta = load_dataset("breast_cancer")
        for key in ("name", "rows", "features", "numeric_columns",
                     "categorical_columns", "class_counts", "missing_cells"):
            self.assertIn(key, meta)

    def test_breast_cancer_no_categoricals(self):
        _, _, _, meta = load_dataset("breast_cancer")
        self.assertEqual(meta["categorical_columns"], [])

    def test_breast_cancer_no_missing(self):
        _, _, _, meta = load_dataset("breast_cancer")
        self.assertEqual(meta["missing_cells"], 0)

    def test_adult_has_categoricals(self):
        _, _, _, meta = load_dataset("adult")
        self.assertGreater(len(meta["categorical_columns"]), 0)

    def test_unknown_dataset(self):
        with self.assertRaises((FileNotFoundError, KeyError)):
            load_dataset("nonexistent_dataset")


class TestSplits(unittest.TestCase):

    def setUp(self):
        self.X, self.y, self.groups, self.meta = load_dataset("breast_cancer")

    def test_dev_test_no_overlap(self):
        splits = create_splits(self.X, self.y, self.groups, 42)
        dev = set(splits["dev_indices"])
        test = set(splits["test_indices"])
        self.assertEqual(len(dev & test), 0)
        self.assertEqual(len(dev) + len(test), len(self.X))

    def test_groups_no_leak_dev_test(self):
        splits = create_splits(self.X, self.y, self.groups, 42)
        dev_groups = set(self.groups[splits["dev_indices"]])
        test_groups = set(self.groups[splits["test_indices"]])
        self.assertTrue(dev_groups.isdisjoint(test_groups))

    def test_three_cv_folds(self):
        splits = create_splits(self.X, self.y, self.groups, 42)
        self.assertEqual(len(splits["cv_folds"]), 3)

    def test_cv_folds_groups_no_leak(self):
        splits = create_splits(self.X, self.y, self.groups, 42)
        dev_groups = self.groups[splits["dev_indices"]]
        for tr, val in splits["cv_folds"]:
            tr_groups = set(dev_groups[tr])
            val_groups = set(dev_groups[val])
            self.assertTrue(tr_groups.isdisjoint(val_groups))

    def test_deterministic(self):
        s1 = create_splits(self.X, self.y, self.groups, 42)
        s2 = create_splits(self.X, self.y, self.groups, 42)
        np.testing.assert_array_equal(s1["dev_indices"], s2["dev_indices"])
        np.testing.assert_array_equal(s1["test_indices"], s2["test_indices"])

    def test_different_seeds_differ(self):
        s1 = create_splits(self.X, self.y, self.groups, 42)
        s2 = create_splits(self.X, self.y, self.groups, 137)
        self.assertFalse(np.array_equal(s1["dev_indices"], s2["dev_indices"]))


class TestGetOrCreateSplits(unittest.TestCase):

    def test_creates_file(self):
        splits = get_or_create_splits("breast_cancer", 42)
        path = SPLITS_DIR / "breast_cancer_seed42.json"
        self.assertTrue(path.exists())
        self.assertIsNotNone(splits["dev_indices"])

    def test_cached_matches_fresh(self):
        s1 = get_or_create_splits("breast_cancer", 42)
        s2 = get_or_create_splits("breast_cancer", 42)
        np.testing.assert_array_equal(s1["dev_indices"], s2["dev_indices"])


if __name__ == "__main__":
    unittest.main()
