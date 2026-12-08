"""Abstract base class for experiment proposers."""
from __future__ import annotations

from abc import ABC, abstractmethod

from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.registry import Registry, get_registry

# Shared first experiment for all methods (EVALUATION_PROTOCOL line 42)
INITIAL_CONFIG_KWARGS = dict(
    model_id="logistic_regression",
    hyperparameters={"C": 1.0},
    preprocessing=PreprocessingConfig(
        numeric_imputation="median",
        numeric_scaling="standard",
    ),
    class_weight=None,
)


class ProposerFatalError(RuntimeError):
    """Infrastructure/configuration failure: preserve logs and interrupt the session."""


class ProposerBudgetExhausted(ProposerFatalError):
    """Terminal resource cap: retain the incumbent without fabricating extra trials."""


class Proposer(ABC):
    """Interface that every search method must implement.

    The session runner calls ``propose()`` each turn, passing the history
    of experiments already run and the remaining budget.  The proposer
    returns an :class:`ExperimentConfig` to try next.
    """

    def __init__(self, dataset: str, seed: int, registry: Registry | None = None):
        self.dataset = dataset
        self.seed = seed
        self.registry = registry or get_registry()

    def observe(self, result: ExperimentResult) -> None:
        """Receive one completed slot (no-op for stateless proposers)."""

    def reject(self, config: ExperimentConfig, reason: str) -> None:
        """Close any proposal-specific state before the session retries."""

    def session_metadata(self) -> dict:
        """Public settings only; never include credentials."""
        return {}

    def on_session_start(self, session_dir) -> None:
        """Bind persistent audit files before the first experiment."""

    def on_session_resume(self, session_dir, history) -> None:
        """Restore state explicitly; unsupported methods must not silently reset."""
        raise ValueError(f"Resume is not implemented for {self.name}")

    def on_session_end(self) -> None:
        """Flush audit information, including on interruption."""

    def make_initial_config(self) -> ExperimentConfig:
        """Return the fixed first experiment (LR C=1 defaults)."""
        return ExperimentConfig(
            **INITIAL_CONFIG_KWARGS,
            dataset=self.dataset,
            seed=self.seed,
        )

    @abstractmethod
    def propose(
        self,
        history: list[ExperimentResult],
        budget_remaining: int,
    ) -> ExperimentConfig:
        """Propose the next experiment configuration.

        Parameters
        ----------
        history : list[ExperimentResult]
            All experiments run so far in this session (including errors).
        budget_remaining : int
            Number of experiments left in the budget.

        Returns
        -------
        ExperimentConfig
        """

    @property
    def name(self) -> str:
        return self.__class__.__name__
