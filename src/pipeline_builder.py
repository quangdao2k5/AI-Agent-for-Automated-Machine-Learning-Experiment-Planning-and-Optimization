"""Build an sklearn Pipeline from an ExperimentConfig."""
from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (
    OneHotEncoder,
    RobustScaler,
    StandardScaler,
)

from src.registry import Registry, get_registry
from src.schemas import ExperimentConfig
from src.validator import normalize_config, validate_config


def build_pipeline(
    config: ExperimentConfig,
    numeric_cols: list[str],
    categorical_cols: list[str],
    random_state: int = 42,
    registry: Registry | None = None,
) -> Pipeline:
    """Construct a full sklearn Pipeline from *config*.

    Parameters
    ----------
    config : ExperimentConfig
        Model and preprocessing specification.
    numeric_cols : list[str]
        Names of numeric feature columns.
    categorical_cols : list[str]
        Names of categorical feature columns.
    random_state : int
        System-owned random state for the model estimator.
    registry : Registry, optional
        Registry instance; uses default singleton if not provided.

    Returns
    -------
    Pipeline
        An unfitted sklearn Pipeline ready for cross-validation.
    """
    reg = registry or get_registry()
    validation = validate_config(config, reg)
    if not validation.is_valid:
        raise ValueError("; ".join(validation.errors))
    config = normalize_config(config, reg)
    spec = reg.get_model_spec(config.model_id)

    # ---- Preprocessing ----
    # Numeric branch: imputation → optional scaling
    numeric_steps: list[tuple[str, Any]] = [
        ("imputer", SimpleImputer(strategy=config.preprocessing.numeric_imputation,
                                  keep_empty_features=True)),
    ]
    scaling = config.preprocessing.numeric_scaling
    if scaling == "standard":
        numeric_steps.append(("scaler", StandardScaler()))
    elif scaling == "robust":
        numeric_steps.append(("scaler", RobustScaler()))
    # "none" → no scaler step

    numeric_pipeline = Pipeline(numeric_steps)

    # Categorical branch: imputation → one-hot encoding
    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
        ("encoder", OneHotEncoder(
            handle_unknown="ignore",
            sparse_output=False,
            dtype=np.float64,
        )),
    ])

    # ColumnTransformer — only include branches with columns
    transformers = []
    if numeric_cols:
        transformers.append(("numeric", numeric_pipeline, numeric_cols))
    if categorical_cols:
        transformers.append(("categorical", categorical_pipeline, categorical_cols))

    preprocessor = ColumnTransformer(
        transformers=transformers,
        remainder="drop",
    )

    # ---- Model ----
    model_cls = reg.get_sklearn_class(config.model_id)

    # Merge: fixed params + tunable hyperparameters + class_weight + random_state
    model_params: dict[str, Any] = {}
    model_params.update(spec.fixed_params)
    model_params.update(config.hyperparameters)

    # class_weight
    if config.class_weight is not None and spec.supports_class_weight:
        model_params["class_weight"] = config.class_weight

    # random_state (if model accepts it)
    default_params = model_cls().get_params()
    if "random_state" in default_params:
        model_params["random_state"] = random_state

    model = model_cls(**model_params)

    # ---- Assemble Pipeline ----
    return Pipeline([
        ("preprocessor", preprocessor),
        ("model", model),
    ])
