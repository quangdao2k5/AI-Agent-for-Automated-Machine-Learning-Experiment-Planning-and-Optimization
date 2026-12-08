"""Random Search proposer: uniform sampling over the full action space."""
from __future__ import annotations

import math
import random

from src.proposer import Proposer
from src.registry import Registry, get_registry
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig


class RandomSearchProposer(Proposer):
    """Sample uniformly from the joint model × hyperparameter × preprocessing space.

    Follows EVALUATION_PROTOCOL:
    - First experiment is always LR C=1 defaults
    - Model chosen uniformly from 8 models
    - Categorical params: uniform over choices
    - Float params: log-uniform when domain declares log=True
    - Preprocessing: uniform over options
    - class_weight: uniform over model's options
    """

    def __init__(self, dataset: str, seed: int, registry: Registry | None = None):
        super().__init__(dataset, seed, registry)
        self._rng = random.Random(seed)
        self._reg = self.registry

    def propose(
        self,
        history: list[ExperimentResult],
        budget_remaining: int,
    ) -> ExperimentConfig:
        # First experiment is fixed
        if len(history) == 0:
            return self.make_initial_config()

        # Sample model uniformly
        model_id = self._rng.choice(self._reg.get_model_ids())
        spec = self._reg.get_model_spec(model_id)

        # Sample hyperparameters
        hyperparams = {}
        for pname, domain in spec.parameters.items():
            if domain.choices is not None:
                hyperparams[pname] = self._rng.choice(domain.choices)
            elif domain.param_type == "float":
                if domain.log:
                    # Log-uniform sampling
                    log_low = math.log(domain.low)
                    log_high = math.log(domain.high)
                    hyperparams[pname] = math.exp(
                        self._rng.uniform(log_low, log_high)
                    )
                else:
                    hyperparams[pname] = self._rng.uniform(domain.low, domain.high)

        # Sample preprocessing
        pp_opts = self._reg.get_preprocessing_options()
        imputation = self._rng.choice(pp_opts.get("numeric_imputation", ["median"]))
        scaling = self._rng.choice(pp_opts.get("numeric_scaling", ["standard"]))

        # Sample class_weight
        class_weight = self._rng.choice(spec.class_weight_options)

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

    @property
    def name(self) -> str:
        return "random_search"
