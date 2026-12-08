"""Check week-1 model specification against installed sklearn, without fitting."""
import json
from pathlib import Path

import sklearn
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
CLASSES = {cls.__name__: cls for cls in (
    LogisticRegression, DecisionTreeClassifier, RandomForestClassifier, ExtraTreesClassifier,
    HistGradientBoostingClassifier, SVC, KNeighborsClassifier, GaussianNB,
)}


def main():
    catalog = json.loads((ROOT / "configs/experiment_space.json").read_text())
    results = {}
    assert len(catalog["models"]) == 8
    for name, spec in catalog["models"].items():
        cls = CLASSES[spec["class"]]
        accepted = cls().get_params()
        assert set(spec["parameters"]) == set(spec["defaults"]), name
        assert not (set(spec["fixed"]) & set(spec["parameters"])), name
        assert (set(spec["fixed"]) | set(spec["parameters"])) <= set(accepted), name
        for parameter, domain in spec["parameters"].items():
            value = spec["defaults"][parameter]
            if "choices" in domain:
                assert value in domain["choices"], (name, parameter)
            else:
                assert domain["low"] <= value <= domain["high"], (name, parameter)
        supports = "class_weight" in accepted
        assert supports == ("balanced" in spec["class_weight"]), name
        configured = cls(**spec["fixed"], **spec["defaults"])
        assert configured is not None
        results[name] = {"constructor_ok": True, "parameter_names_verified": True,
                         "defaults_in_specified_domains": True, "supports_class_weight": supports}
    out = ROOT / "artifacts/week1/catalog_check.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"sklearn": sklearn.__version__, "models": results,
        "scope": "constructor and parameter-name/domain check; not runtime proposal validation or fit"}, indent=2) + "\n")
    print(f"PASS: {len(results)} model specifications checked against sklearn {sklearn.__version__}; no fit performed.")


if __name__ == "__main__":
    main()
