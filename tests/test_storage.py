"""Tests for src.storage."""
import json
import tempfile
import unittest
from pathlib import Path

from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.storage import get_best_so_far, load_results, save_result


PP = PreprocessingConfig("median", "standard")


def _make_result(eid: str, model: str, f1: float | None, status: str = "success"):
    cfg = ExperimentConfig(model, {"C": 1.0}, PP, experiment_id=eid)
    return ExperimentResult(
        experiment_id=eid, config=cfg, status=status,
        mean_cv_macro_f1=f1, elapsed_seconds=0.1,
    )


class TestStorage(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmpdir = Path(temp.name)

    def test_save_load_roundtrip(self):
        r = _make_result("e001", "logistic_regression", 0.95)
        save_result(r, self.tmpdir)
        loaded = load_results(self.tmpdir)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0].experiment_id, "e001")
        self.assertAlmostEqual(loaded[0].mean_cv_macro_f1, 0.95)

    def test_save_multiple(self):
        save_result(_make_result("e001", "logistic_regression", 0.90), self.tmpdir)
        save_result(_make_result("e002", "logistic_regression", 0.95), self.tmpdir)
        loaded = load_results(self.tmpdir)
        self.assertEqual(len(loaded), 2)

    def test_best_so_far_highest(self):
        results = [
            _make_result("e001", "logistic_regression", 0.90),
            _make_result("e002", "logistic_regression", 0.95),
            _make_result("e003", "logistic_regression", 0.92),
        ]
        best = get_best_so_far(results)
        self.assertEqual(best.experiment_id, "e002")

    def test_best_so_far_first_among_ties(self):
        results = [
            _make_result("e001", "logistic_regression", 0.95),
            _make_result("e002", "logistic_regression", 0.95),
        ]
        best = get_best_so_far(results)
        # Protocol says first among ties should win
        self.assertEqual(best.experiment_id, "e001")

    def test_best_so_far_ignores_errors(self):
        results = [
            _make_result("e001", "logistic_regression", None, status="error"),
            _make_result("e002", "logistic_regression", 0.85),
        ]
        best = get_best_so_far(results)
        self.assertEqual(best.experiment_id, "e002")

    def test_best_so_far_empty(self):
        self.assertIsNone(get_best_so_far([]))

    def test_load_empty_dir(self):
        empty = self.tmpdir / "empty"
        loaded = load_results(empty)
        self.assertEqual(loaded, [])

    def test_serialization_roundtrip(self):
        """Ensure to_dict → from_dict preserves all fields."""
        r = _make_result("e001", "logistic_regression", 0.95)
        r.cv_scores = {"macro_f1": [0.94, 0.95, 0.96]}
        r.confusion_matrices = [[[10, 2], [1, 7]]]
        d = r.to_dict()
        r2 = ExperimentResult.from_dict(d)
        self.assertEqual(r2.experiment_id, r.experiment_id)
        self.assertEqual(r2.cv_scores, r.cv_scores)
        self.assertEqual(r2.confusion_matrices, r.confusion_matrices)


if __name__ == "__main__":
    unittest.main()
