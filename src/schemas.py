"""Dataclasses for experiment configuration and results."""
from __future__ import annotations

import uuid
from copy import deepcopy
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class PreprocessingConfig:
    """Preprocessing settings for an experiment pipeline."""

    numeric_imputation: str = "median"  # "mean" | "median"
    numeric_scaling: str = "standard"   # "none" | "standard" | "robust"

    def __post_init__(self):
        if self.numeric_imputation not in ("mean", "median"):
            raise ValueError(
                f"Invalid numeric_imputation: {self.numeric_imputation!r}; "
                "must be 'mean' or 'median'"
            )
        if self.numeric_scaling not in ("none", "standard", "robust"):
            raise ValueError(
                f"Invalid numeric_scaling: {self.numeric_scaling!r}; "
                "must be 'none', 'standard', or 'robust'"
            )


@dataclass(frozen=True)
class ExperimentConfig:
    """Full specification of one experiment to run."""

    model_id: str
    hyperparameters: dict[str, Any]
    preprocessing: PreprocessingConfig
    class_weight: str | None = None     # None or "balanced"
    dataset: str = ""
    seed: int = 42
    experiment_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def __post_init__(self):
        # Do not share mutable parameters with a proposer or its initial config.
        object.__setattr__(self, "hyperparameters", deepcopy(self.hyperparameters))

    def to_dict(self) -> dict:
        d = asdict(self)
        return d

    def signature(self) -> tuple:
        """Hashable signature for duplicate detection.

        Compares model_id, hyperparameters, preprocessing and class_weight.
        Ignores dataset, seed and experiment_id — those are session-level.
        """
        hp = tuple(sorted(self.hyperparameters.items()))
        pp = (self.preprocessing.numeric_imputation, self.preprocessing.numeric_scaling)
        return (self.model_id, hp, pp, self.class_weight)


@dataclass
class ExperimentResult:
    """Outcome of running one experiment."""

    experiment_id: str
    config: ExperimentConfig | None  # None when all proposal attempts failed
    status: str                         # "success" | "error" | "timeout"
    elapsed_seconds: float = 0.0
    # Validation scores per fold
    cv_scores: dict[str, list[float]] | None = None
    # Training scores per fold
    train_scores: dict[str, list[float]] | None = None
    # Aggregates
    mean_cv_macro_f1: float | None = None
    std_cv_macro_f1: float | None = None
    mean_train_macro_f1: float | None = None
    mean_cv_balanced_accuracy: float | None = None
    # Per-fold confusion matrices (list of 2x2 lists)
    confusion_matrices: list[list[list[int]]] | None = None
    error_message: str | None = None
    failure_stage: str | None = None
    execution_seconds: float | None = None
    proposal_seconds: float = 0.0
    turn_elapsed_seconds: float | None = None
    proposal_attempts: list[dict] = field(default_factory=list)
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict:
        d = {
            "experiment_id": self.experiment_id,
            "config": self.config.to_dict() if self.config is not None else None,
            "status": self.status,
            "elapsed_seconds": self.elapsed_seconds,
            "cv_scores": self.cv_scores,
            "train_scores": self.train_scores,
            "mean_cv_macro_f1": self.mean_cv_macro_f1,
            "std_cv_macro_f1": self.std_cv_macro_f1,
            "mean_train_macro_f1": self.mean_train_macro_f1,
            "mean_cv_balanced_accuracy": self.mean_cv_balanced_accuracy,
            "confusion_matrices": self.confusion_matrices,
            "error_message": self.error_message,
            "failure_stage": self.failure_stage,
            "execution_seconds": self.execution_seconds,
            "proposal_seconds": self.proposal_seconds,
            "turn_elapsed_seconds": self.turn_elapsed_seconds,
            "proposal_attempts": self.proposal_attempts,
            "timestamp": self.timestamp,
        }
        return d

    @classmethod
    def from_dict(cls, d: dict) -> ExperimentResult:
        config_d = d["config"]
        if config_d is None:
            return cls(**d)
        pp = PreprocessingConfig(
            numeric_imputation=config_d["preprocessing"]["numeric_imputation"],
            numeric_scaling=config_d["preprocessing"]["numeric_scaling"],
        )
        config = ExperimentConfig(
            model_id=config_d["model_id"],
            hyperparameters=config_d["hyperparameters"],
            preprocessing=pp,
            class_weight=config_d.get("class_weight"),
            dataset=config_d.get("dataset", ""),
            seed=config_d.get("seed", 42),
            experiment_id=config_d.get("experiment_id", ""),
        )
        return cls(
            experiment_id=d["experiment_id"],
            config=config,
            status=d["status"],
            elapsed_seconds=d.get("elapsed_seconds", 0.0),
            cv_scores=d.get("cv_scores"),
            train_scores=d.get("train_scores"),
            mean_cv_macro_f1=d.get("mean_cv_macro_f1"),
            std_cv_macro_f1=d.get("std_cv_macro_f1"),
            mean_train_macro_f1=d.get("mean_train_macro_f1"),
            mean_cv_balanced_accuracy=d.get("mean_cv_balanced_accuracy"),
            confusion_matrices=d.get("confusion_matrices"),
            error_message=d.get("error_message"),
            failure_stage=d.get("failure_stage"),
            execution_seconds=d.get("execution_seconds"),
            proposal_seconds=d.get("proposal_seconds", 0.0),
            turn_elapsed_seconds=d.get("turn_elapsed_seconds"),
            proposal_attempts=d.get("proposal_attempts", []),
            timestamp=d.get("timestamp", ""),
        )


@dataclass
class ValidationResult:
    """Outcome of validating an ExperimentConfig."""

    is_valid: bool
    errors: list[str] = field(default_factory=list)
