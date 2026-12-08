"""Tests for the LLM Agent proposer (uses MockLLMClient — no API key needed)."""
import json
import unittest

from src.llm.client import MockLLMClient
from src.llm.parsing import parse_llm_response, _strip_code_fences
from src.llm.prompts import build_system_prompt, build_user_prompt, build_retry_prompt
from src.proposers.llm_agent import LLMAgentProposer, make_dataset_summary
from src.registry import get_registry
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.validator import validate_config


PP = PreprocessingConfig("median", "standard")

# A valid JSON response the mock LLM would return
VALID_RESPONSE = json.dumps({
    "evidence_ids": ["e001"],
    "observation": "LR with C=1 achieved CV F1=0.974, train F1=0.980, gap=+0.006. Low overfitting.",
    "hypothesis": "The dataset is nearly linearly separable. A tree ensemble might capture nonlinear patterns.",
    "action_type": "switch_model",
    "rationale": "RF with defaults can test if ensemble of trees improves over linear baseline.",
    "config": {
        "model_id": "random_forest",
        "hyperparameters": {"n_estimators": 100, "max_depth": 10, "min_samples_leaf": 2, "max_features": "sqrt"},
        "preprocessing": {"numeric_imputation": "median", "numeric_scaling": "standard"},
        "class_weight": None,
    },
    "expected_outcome": "CV F1 >= 0.97 with slightly better balanced accuracy.",
    "conditional_plan": "If RF improves, try tuning n_estimators to 200. If not, try SVC with RBF."
})

VALID_RESPONSE_HGB = json.dumps({
    "evidence_ids": ["e001"],
    "observation": "RF CV F1=0.95.",
    "hypothesis": "Boosting might do better.",
    "action_type": "switch_model",
    "rationale": "HGB is strong on tabular data.",
    "config": {
        "model_id": "hist_gradient_boosting",
        "hyperparameters": {"learning_rate": 0.1, "max_iter": 200, "max_leaf_nodes": 31, "l2_regularization": 0.1},
        "preprocessing": {"numeric_imputation": "median", "numeric_scaling": "standard"},
        "class_weight": None,
    },
    "expected_outcome": "CV F1 > 0.95.",
    "conditional_plan": "Tune learning rate if promising."
})

WRAPPED_RESPONSE = "```json\n" + VALID_RESPONSE + "\n```"

INVALID_JSON = "Sure! Here's my suggestion: { not valid json }"

MISSING_CONFIG = json.dumps({
    "observation": "test",
    "hypothesis": "test",
})


def _make_first_result(dataset="breast_cancer", seed=42) -> ExperimentResult:
    """Create a mock first result (LR default)."""
    return ExperimentResult(
        experiment_id="e001",
        config=ExperimentConfig(
            model_id="logistic_regression",
            hyperparameters={"C": 1.0},
            preprocessing=PP,
            dataset=dataset,
            seed=seed,
        ),
        status="success",
        mean_cv_macro_f1=0.9738,
        std_cv_macro_f1=0.009,
        mean_train_macro_f1=0.9800,
        mean_cv_balanced_accuracy=0.97,
        cv_scores={"macro_f1": [0.97, 0.98, 0.97]},
        train_scores={"macro_f1": [0.98, 0.98, 0.98]},
        confusion_matrices=[[[60, 2], [1, 37]], [[59, 3], [0, 38]], [[61, 1], [2, 36]]],
        elapsed_seconds=0.05,
    )


class TestStripCodeFences(unittest.TestCase):

    def test_no_fences(self):
        self.assertEqual(_strip_code_fences('{"a": 1}'), '{"a": 1}')

    def test_json_fences(self):
        text = '```json\n{"a": 1}\n```'
        self.assertEqual(_strip_code_fences(text), '{"a": 1}')

    def test_plain_fences(self):
        text = '```\n{"a": 1}\n```'
        self.assertEqual(_strip_code_fences(text), '{"a": 1}')

    def test_text_around_fences(self):
        text = 'Here is my proposal:\n```json\n{"a": 1}\n```\nHope that helps!'
        self.assertEqual(_strip_code_fences(text), '{"a": 1}')


class TestParseLLMResponse(unittest.TestCase):

    def test_valid_json(self):
        proposal = parse_llm_response(VALID_RESPONSE, "breast_cancer", 42)
        self.assertIsNone(proposal.parse_error)
        self.assertIsNotNone(proposal.config)
        self.assertEqual(proposal.config.model_id, "random_forest")
        self.assertEqual(proposal.observation[:10], "LR with C=")
        self.assertEqual(proposal.action_type, "switch_model")

    def test_wrapped_in_markdown(self):
        proposal = parse_llm_response(WRAPPED_RESPONSE, "breast_cancer", 42)
        self.assertIsNone(proposal.parse_error)
        self.assertIsNotNone(proposal.config)
        self.assertEqual(proposal.config.model_id, "random_forest")

    def test_invalid_json(self):
        proposal = parse_llm_response(INVALID_JSON, "breast_cancer", 42)
        self.assertIsNotNone(proposal.parse_error)
        self.assertIn("Invalid JSON", proposal.parse_error)

    def test_missing_config(self):
        proposal = parse_llm_response(MISSING_CONFIG, "breast_cancer", 42)
        self.assertIsNotNone(proposal.parse_error)
        self.assertIn("Missing 'config'", proposal.parse_error)

    def test_reject_null_class_weight_string(self):
        data = json.loads(VALID_RESPONSE)
        data["config"]["class_weight"] = "null"
        proposal = parse_llm_response(json.dumps(data), "breast_cancer", 42)
        self.assertIsNotNone(proposal.parse_error)


class TestPromptBuilder(unittest.TestCase):

    def test_system_prompt_contains_models(self):
        reg = get_registry()
        prompt = build_system_prompt(reg)
        self.assertIn("logistic_regression", prompt)
        self.assertIn("random_forest", prompt)
        self.assertIn("hist_gradient_boosting", prompt)
        self.assertIn("svc", prompt)
        self.assertIn("JSON", prompt)

    def test_user_prompt_empty_history(self):
        prompt = build_user_prompt([], 20, {"name": "breast_cancer"})
        self.assertIn("20 experiments remaining", prompt)
        self.assertNotIn("Experiment History", prompt)

    def test_user_prompt_with_history(self):
        first = _make_first_result()
        prompt = build_user_prompt([first], 19, {"name": "breast_cancer"})
        self.assertIn("19 experiments remaining", prompt)
        self.assertIn("Experiment History", prompt)
        self.assertIn("logistic_regression", prompt)
        self.assertIn("0.9738", prompt)
        self.assertIn("Confusion matrices", prompt)

    def test_retry_prompt(self):
        prompt = build_retry_prompt("Unknown model_id: 'xgboost'")
        self.assertIn("REJECTED", prompt)
        self.assertIn("xgboost", prompt)


class TestLLMAgentProposer(unittest.TestCase):

    def test_first_proposal_is_lr_default(self):
        mock = MockLLMClient()
        p = LLMAgentProposer("breast_cancer", 42, decision_version=1, llm_client=mock)
        config = p.propose([], 20)
        self.assertEqual(config.model_id, "logistic_regression")
        self.assertEqual(config.hyperparameters["C"], 1.0)

    def test_second_proposal_from_llm(self):
        mock = MockLLMClient([VALID_RESPONSE])
        p = LLMAgentProposer("breast_cancer", 42, decision_version=1, llm_client=mock)
        first = _make_first_result()
        config = p.propose([first], 19)
        self.assertEqual(config.model_id, "random_forest")
        # Verify the config is valid
        reg = get_registry()
        result = validate_config(config, reg)
        self.assertTrue(result.is_valid, f"Invalid: {result.errors}")

    def test_parse_error_raises(self):
        mock = MockLLMClient([INVALID_JSON])
        p = LLMAgentProposer("breast_cancer", 42, decision_version=1, llm_client=mock)
        first = _make_first_result()
        with self.assertRaises(ValueError):
            p.propose([first], 19)

    def test_reject_stores_reason(self):
        mock = MockLLMClient([VALID_RESPONSE])
        p = LLMAgentProposer("breast_cancer", 42, decision_version=1, llm_client=mock)
        dummy_config = ExperimentConfig(
            model_id="logistic_regression", hyperparameters={},
            preprocessing=PP, dataset="breast_cancer", seed=42
        )
        p.reject(dummy_config, "Duplicate configuration")
        self.assertEqual(p._pending_rejection, "Duplicate configuration")

    def test_usage_tracking(self):
        mock = MockLLMClient([VALID_RESPONSE, VALID_RESPONSE_HGB])
        p = LLMAgentProposer("breast_cancer", 42, decision_version=1, llm_client=mock)
        first = _make_first_result()
        p.propose([first], 19)
        usage = p.get_usage_summary()
        self.assertEqual(usage["total_calls"], 1)
        self.assertGreater(usage["total_tokens"], 0)

    def test_name(self):
        mock = MockLLMClient()
        p = LLMAgentProposer("breast_cancer", 42, decision_version=1, llm_client=mock)
        self.assertEqual(p.name, "llm_agent")


class TestMakeDatasetSummary(unittest.TestCase):

    def test_basic_summary(self):
        import pandas as pd
        X = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        y = pd.Series([0, 1, 0])
        summary = make_dataset_summary("test", X, y, ["a"], ["b"])
        self.assertEqual(summary["name"], "test")
        self.assertEqual(summary["n_samples"], 3)
        self.assertEqual(summary["n_numeric"], 1)
        self.assertEqual(summary["n_categorical"], 1)


if __name__ == "__main__":
    unittest.main()
