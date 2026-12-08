"""Validate an ExperimentConfig against the registry and action space rules."""
from __future__ import annotations

from dataclasses import replace

from src.registry import Registry, get_registry
from src.schemas import ExperimentConfig, PreprocessingConfig, ValidationResult


def validate_config(
    config: ExperimentConfig,
    registry: Registry | None = None,
    min_train_fold_size: int | None = None,
) -> ValidationResult:
    """Check whether *config* is a valid experiment configuration.

    Parameters
    ----------
    config : ExperimentConfig
        The configuration to validate.
    registry : Registry, optional
        Registry instance; uses default if not provided.
    min_train_fold_size : int, optional
        Smallest training fold size. Used to validate n_neighbors for KNN.

    Returns
    -------
    ValidationResult
        Contains ``is_valid`` and a list of ``errors``.
    """
    reg = registry or get_registry()
    errors: list[str] = []

    if not isinstance(config, ExperimentConfig):
        return ValidationResult(False, ["Expected ExperimentConfig"])
    if type(config.seed) is not int or not 0 <= config.seed < 2**32:
        errors.append("seed must be an integer in [0, 2**32)")
    if not isinstance(config.hyperparameters, dict):
        return ValidationResult(False, errors + ["hyperparameters must be an object"])
    if not isinstance(config.preprocessing, PreprocessingConfig):
        return ValidationResult(False, errors + ["preprocessing must be PreprocessingConfig"])

    # 1. model_id must be in registry
    if config.model_id not in reg.get_model_ids():
        errors.append(f"Unknown model_id: {config.model_id!r}")
        return ValidationResult(is_valid=False, errors=errors)

    spec = reg.get_model_spec(config.model_id)

    # 2. All hyperparameter keys must belong to the model's tunable parameters
    allowed_params = set(spec.parameters.keys())
    for key in config.hyperparameters:
        if key not in allowed_params:
            errors.append(
                f"Unknown parameter {key!r} for model {config.model_id!r}; "
                f"allowed: {sorted(allowed_params)}"
            )

    # 3. Values must be within domain
    for key, value in config.hyperparameters.items():
        if key in spec.parameters:
            domain = spec.parameters[key]
            if not domain.contains(value):
                if domain.choices is not None:
                    errors.append(
                        f"Parameter {key!r}={value!r} not in choices "
                        f"{domain.choices} for model {config.model_id!r}"
                    )
                else:
                    errors.append(
                        f"Parameter {key!r}={value!r} out of range "
                        f"[{domain.low}, {domain.high}] for model {config.model_id!r}"
                    )

    # 4. class_weight must be supported
    if config.class_weight is not None:
        if config.class_weight not in spec.class_weight_options:
            errors.append(
                f"class_weight={config.class_weight!r} not supported by "
                f"{config.model_id!r}; options: {spec.class_weight_options}"
            )

    # 5. Preprocessing validation (already done in PreprocessingConfig.__post_init__
    #    but we double-check against registry options)
    pp_options = reg.get_preprocessing_options()
    imp_opts = pp_options.get("numeric_imputation", [])
    if imp_opts and config.preprocessing.numeric_imputation not in imp_opts:
        errors.append(
            f"Invalid numeric_imputation: {config.preprocessing.numeric_imputation!r}; "
            f"options: {imp_opts}"
        )
    scale_opts = pp_options.get("numeric_scaling", [])
    if scale_opts and config.preprocessing.numeric_scaling not in scale_opts:
        errors.append(
            f"Invalid numeric_scaling: {config.preprocessing.numeric_scaling!r}; "
            f"options: {scale_opts}"
        )

    # 6. KNN n_neighbors constraint
    if config.model_id == "knn" and min_train_fold_size is not None:
        n = config.hyperparameters.get("n_neighbors", spec.defaults["n_neighbors"])
        if type(n) is int and n > min_train_fold_size:
            errors.append(
                f"n_neighbors={n} exceeds smallest train fold size "
                f"({min_train_fold_size})"
            )

    return ValidationResult(is_valid=len(errors) == 0, errors=errors)


def check_duplicate(
    config: ExperimentConfig,
    history: list[ExperimentConfig],
    registry: Registry | None = None,
) -> bool:
    """Return True if config's signature matches any in history."""
    sig = normalize_config(config, registry).signature()
    return any(normalize_config(h, registry).signature() == sig for h in history)


def normalize_config(config: ExperimentConfig, registry: Registry | None = None) -> ExperimentConfig:
    """Expand omitted tunable parameters to the documented registry defaults."""
    reg = registry or get_registry()
    spec = reg.get_model_spec(config.model_id)
    return replace(config, hyperparameters={**spec.defaults, **config.hyperparameters})
