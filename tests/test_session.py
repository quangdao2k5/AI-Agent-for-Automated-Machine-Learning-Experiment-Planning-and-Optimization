"""Tests for src.session (integration — requires prepared data files)."""
import tempfile
import unittest
from pathlib import Path

from src.proposers.random_search import RandomSearchProposer
from src.session import run_session
from src.storage import RESULTS_DIR, load_results


class TestSession(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.results_root = Path(temp.name)

    def test_short_session(self):
        """Run a 5-experiment session and verify results."""
        proposer = RandomSearchProposer("breast_cancer", 42)
        results = run_session(
            proposer=proposer,
            dataset="breast_cancer",
            seed=42,
            budget=5,
            method_name="test_session",
            results_root=self.results_root,
            timeout=0,
        )
        self.assertEqual(len(results), 5)

    def test_first_experiment_is_lr_default(self):
        proposer = RandomSearchProposer("breast_cancer", 42)
        results = run_session(
            proposer=proposer,
            dataset="breast_cancer",
            seed=42,
            budget=2,
            method_name="test_session",
            results_root=self.results_root,
            timeout=0,
        )
        first = results[0]
        self.assertEqual(first.config.model_id, "logistic_regression")
        self.assertEqual(first.config.hyperparameters["C"], 1.0)
        self.assertEqual(first.status, "success")

    def test_results_saved_to_disk(self):
        proposer = RandomSearchProposer("breast_cancer", 42)
        run_session(
            proposer=proposer,
            dataset="breast_cancer",
            seed=42,
            budget=3,
            method_name="test_session",
            results_root=self.results_root,
            timeout=0,
        )
        session_dir = self.results_root / "breast_cancer" / "test_session" / "seed_42"
        loaded = load_results(session_dir)
        self.assertEqual(len(loaded), 3)


if __name__ == "__main__":
    unittest.main()
