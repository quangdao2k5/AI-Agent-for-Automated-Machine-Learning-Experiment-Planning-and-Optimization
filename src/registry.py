"""Model registry: loads experiment_space.json and provides lookup by model ID."""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

_SKLEARN_CLASSES: dict[str, type] = {
    "LogisticRegression": LogisticRegression,
    "DecisionTreeClassifier": DecisionTreeClassifier,
    "RandomForestClassifier": RandomForestClassifier,
    "ExtraTreesClassifier": ExtraTreesClassifier,
    "HistGradientBoostingClassifier": HistGradientBoostingClassifier,
    "SVC": SVC,
    "KNeighborsClassifier": KNeighborsClassifier,
    "GaussianNB": GaussianNB,
}

ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_SPACE_PATH = ROOT / "configs" / "experiment_space.json"


@dataclass(frozen=True)
class ParameterDomain:
    """Domain specification for a single hyperparameter."""

    name: str
    # For categorical / discrete choices
    choices: list[Any] | None = None
    # For continuous float range
    param_type: str | None = None  # "float"
    low: float | None = None
    high: float | None = None
    log: bool = False

    def contains(self, value: Any) -> bool:
        """Check if *value* is within this domain."""
        if self.choices is not None:
            # bool == 1 and 3.0 == 3 in Python, but sklearn does not treat
            # these types interchangeably (e.g. max_features=1 vs 1.0).
            return any(type(value) is type(choice) and value == choice
                       for choice in self.choices)
        if self.param_type == "float":
            if type(value) not in (int, float):
                return False
            return math.isfinite(value) and self.low <= value <= self.high
        return False


@dataclass(frozen=True)
class ModelSpec:
    """Specification of one model in the registry."""

    model_id: str
    sklearn_class_name: str
    fixed_params: dict[str, Any]
    parameters: dict[str, ParameterDomain]
    defaults: dict[str, Any]
    class_weight_options: list[str | None]  # e.g. [None, "balanced"]

    @property
    def supports_class_weight(self) -> bool:
        return "balanced" in self.class_weight_options


class Registry:
    """Singleton-style model and preprocessing registry."""

    def __init__(self, space_path: Path | str | None = None):
        path = Path(space_path) if space_path else _DEFAULT_SPACE_PATH
        content = path.read_bytes()
        self.sha256 = hashlib.sha256(content).hexdigest()
        raw = json.loads(content)
        self._models: dict[str, ModelSpec] = {}
        for model_id, spec in raw["models"].items():
            params: dict[str, ParameterDomain] = {}
            for pname, pdef in spec["parameters"].items():
                if "choices" in pdef:
                    params[pname] = ParameterDomain(name=pname, choices=pdef["choices"])
                else:
                    params[pname] = ParameterDomain(
                        name=pname,
                        param_type=pdef.get("type", "float"),
                        low=pdef.get("low"),
                        high=pdef.get("high"),
                        log=pdef.get("log", False),
                    )
            # class_weight: convert JSON null to Python None
            cw_options = [
                None if v is None else v for v in spec.get("class_weight", [None])
            ]
            self._models[model_id] = ModelSpec(
                model_id=model_id,
                sklearn_class_name=spec["class"],
                fixed_params=spec.get("fixed", {}),
                parameters=params,
                defaults=spec.get("defaults", {}),
                class_weight_options=cw_options,
            )
        self._preprocessing = raw.get("preprocessing", {})

    # ---- Model queries ----

    def get_model_ids(self) -> list[str]:
        return list(self._models.keys())

    def get_model_spec(self, model_id: str) -> ModelSpec:
        if model_id not in self._models:
            raise KeyError(f"Unknown model_id: {model_id!r}")
        return self._models[model_id]

    def get_sklearn_class(self, model_id: str) -> type:
        spec = self.get_model_spec(model_id)
        cls = _SKLEARN_CLASSES.get(spec.sklearn_class_name)
        if cls is None:
            raise KeyError(
                f"No sklearn class mapping for {spec.sklearn_class_name!r}"
            )
        return cls

    # ---- Preprocessing queries ----

    def get_preprocessing_options(self) -> dict:
        return dict(self._preprocessing)

    def get_numeric_imputation_options(self) -> list[str]:
        return list(self._preprocessing.get("numeric_imputation", []))

    def get_numeric_scaling_options(self) -> list[str]:
        return list(self._preprocessing.get("numeric_scaling", []))


# Module-level convenience instance
_registry: Registry | None = None


def get_registry(space_path: Path | str | None = None) -> Registry:
    """Return a cached Registry instance (create on first call)."""
    global _registry
    if space_path is not None:
        return Registry(space_path)
    if _registry is None:
        _registry = Registry(space_path)
    return _registry
