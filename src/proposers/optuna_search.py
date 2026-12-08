"""Optuna TPE proposer: Tree-structured Parzen Estimator over the action space."""
from __future__ import annotations

import math
from typing import Any

import optuna

from src.proposer import Proposer
from src.registry import Registry
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig

# Number of random startup trials before TPE kicks in
N_STARTUP_TRIALS = 5


class OptunaSearchProposer(Proposer):
    """Use Optuna TPE with conditional search space over model + hyperparameters.

    Follows EVALUATION_PROTOCOL:
    - First experiment is always LR C=1 defaults
    - 5 startup trials (including the fixed first one)
    - No pruning
    - Same action space as Random Search
    - Objective: maximize mean_cv_macro_f1
    """

    def __init__(self, dataset: str, seed: int, registry: Registry | None = None):
        super().__init__(dataset, seed, registry)
        self._reg = self.registry
        self._study = optuna.create_study(
            direction="maximize",
            sampler=optuna.samplers.TPESampler(
                seed=seed,
                n_startup_trials=N_STARTUP_TRIALS,
            ),
        )
        self._started = False
        self._pending_trial = None
        self._pending_config_id = None

    def propose(self, history: list[ExperimentResult], budget_remaining: int) -> ExperimentConfig:
        if self._pending_trial is not None:
            raise RuntimeError("Observe or reject the pending proposal before asking again")
        if not self._started:
            initial = self.make_initial_config()
            params = {"model_id": initial.model_id,
                      "numeric_imputation": initial.preprocessing.numeric_imputation,
                      "numeric_scaling": initial.preprocessing.numeric_scaling,
                      f"{initial.model_id}__class_weight": str(initial.class_weight)}
            spec = self._reg.get_model_spec(initial.model_id)
            for key, value in {**spec.defaults, **initial.hyperparameters}.items():
                params[f"{initial.model_id}__{key}"] = (
                    str(value) if spec.parameters[key].choices is not None else value)
            self._study.enqueue_trial(params)
            self._started = True
        trial = self._study.ask()
        try:
            config = self._suggest_config(trial)
        except Exception:
            self._study.tell(trial, state=optuna.trial.TrialState.FAIL)
            raise
        self._pending_trial = trial
        self._pending_config_id = config.experiment_id
        return config

    def _check_pending(self, config):
        if (self._pending_trial is None or config is None
                or config.experiment_id != self._pending_config_id):
            raise ValueError("Result/rejection does not match the pending Optuna proposal")

    def _clear_pending(self):
        self._pending_trial = None
        self._pending_config_id = None

    def observe(self, result: ExperimentResult) -> None:
        if result.config is None and self._pending_trial is None:
            return  # A turn exhausted its proposal attempts, without an ML run.
        self._check_pending(result.config)
        score = result.mean_cv_macro_f1
        if result.status == "success" and score is not None and math.isfinite(score):
            self._study.tell(self._pending_trial, score)
        else:
            self._pending_trial.set_user_attr("failure", result.error_message or result.status)
            self._study.tell(self._pending_trial, state=optuna.trial.TrialState.FAIL)
        self._clear_pending()

    def reject(self, config: ExperimentConfig, reason: str) -> None:
        self._check_pending(config)
        self._pending_trial.set_user_attr("rejection", reason)
        self._study.tell(self._pending_trial, state=optuna.trial.TrialState.FAIL)
        self._clear_pending()

    def _suggest_config(self, trial: optuna.Trial) -> ExperimentConfig:
        """Use Optuna trial to suggest a full experiment configuration."""
        reg = self._reg

        # Model selection
        model_id = trial.suggest_categorical("model_id", reg.get_model_ids())
        spec = reg.get_model_spec(model_id)

        # Hyperparameters — conditional on model
        hyperparams: dict[str, Any] = {}
        for pname, domain in spec.parameters.items():
            param_name = f"{model_id}__{pname}"
            if domain.choices is not None:
                # Convert all choices to strings for Optuna, then convert back
                str_choices = [str(c) for c in domain.choices]
                chosen_str = trial.suggest_categorical(param_name, str_choices)
                # Convert back to original type
                original = domain.choices[str_choices.index(chosen_str)]
                hyperparams[pname] = original
            elif domain.param_type == "float":
                hyperparams[pname] = trial.suggest_float(
                    param_name,
                    domain.low,
                    domain.high,
                    log=domain.log,
                )

        # Preprocessing
        pp_opts = reg.get_preprocessing_options()
        imputation = trial.suggest_categorical(
            "numeric_imputation",
            pp_opts.get("numeric_imputation", ["median"]),
        )
        scaling = trial.suggest_categorical(
            "numeric_scaling",
            pp_opts.get("numeric_scaling", ["standard"]),
        )

        # Class weight
        cw_options = spec.class_weight_options
        cw_str_options = [str(c) for c in cw_options]
        cw_str = trial.suggest_categorical(
            f"{model_id}__class_weight", cw_str_options
        )
        class_weight = cw_options[cw_str_options.index(cw_str)]

        return ExperimentConfig(
            model_id=model_id,
            hyperparameters=hyperparams,
            preprocessing=PreprocessingConfig(
                numeric_imputation=imputation,
                numeric_scaling=scaling,
            ),
            class_weight=class_weight,
            dataset=self.dataset,
            seed=self.seed,
        )

    def tell_last_result(self, result: ExperimentResult) -> None:
        """Backward-compatible alias for the common proposer feedback hook."""
        self.observe(result)

    @property
    def n_startup_trials(self) -> int:
        return N_STARTUP_TRIALS

    @property
    def name(self) -> str:
        return "optuna_tpe"
