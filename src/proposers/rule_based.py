"""Fixed feedback rules; thresholds and fallback are frozen before benchmark."""
from dataclasses import replace
import random

from src.proposer import Proposer
from src.proposers.random_search import RandomSearchProposer
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.storage import get_best_so_far
from src.validator import check_duplicate, normalize_config

MODEL_ORDER = ('logistic_regression', 'svc', 'random_forest', 'extra_trees',
               'hist_gradient_boosting', 'knn', 'gaussian_nb', 'decision_tree')


class RuleBasedProposer(Proposer):
    def __init__(self, dataset, seed, registry=None):
        super().__init__(dataset, seed, registry)
        self._rejected = []
        self.last_rule = None

    @property
    def name(self):
        return 'rule_based'

    def session_metadata(self):
        return {'rules_version': 'week6-v1', 'overfit_gap': 0.05, 'recall_gap': 0.15,
                'stagnation_slots': 3, 'model_order': list(MODEL_ORDER)}

    def reject(self, config, reason):
        self._rejected.append(config)

    def observe(self, result):
        self._rejected = []

    def propose(self, history, budget_remaining):
        if not history:
            self.last_rule = 'shared_initial'
            return self.make_initial_config()
        tried = [r.config for r in history if r.config] + self._rejected
        best = get_best_so_far(history)
        candidates = []
        stagnant = len(history) >= 4 and get_best_so_far(history[:-3]) == best
        failed = history[-1].status != 'success'
        if best and not failed and not stagnant:
            config = normalize_config(best.config, self.registry)
            hp = dict(config.hyperparameters)
            gap = (best.mean_train_macro_f1 or 0) - best.mean_cv_macro_f1
            if gap > 0.05:
                if config.model_id in ('logistic_regression', 'svc'):
                    hp['C'] = max(self.registry.get_model_spec(config.model_id).parameters['C'].low, hp['C'] / 3)
                elif config.model_id in ('decision_tree', 'random_forest', 'extra_trees'):
                    hp['min_samples_leaf'] = next((v for v in [1, 2, 5, 10, 20] if v > hp['min_samples_leaf']), 20)
                elif config.model_id == 'hist_gradient_boosting':
                    hp['l2_regularization'] = next((v for v in [0, 0.1, 1, 10] if v > hp['l2_regularization']), 10)
                elif config.model_id == 'knn':
                    hp['n_neighbors'] = next((v for v in [3, 5, 11, 21, 31] if v > hp['n_neighbors']), 31)
                else:
                    hp['var_smoothing'] = min(1e-6, hp['var_smoothing'] * 10)
                candidates.append(('reduce_overfit', replace(config, hyperparameters=hp)))
            cms = best.confusion_matrices or []
            if cms:
                tn, fp, fn, tp = (sum(cm[i][j] for cm in cms) for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)))
                recall_gap = abs(tn / max(1, tn + fp) - tp / max(1, tp + fn))
                if recall_gap > 0.15 and 'balanced' in self.registry.get_model_spec(config.model_id).class_weight_options:
                    candidates.append(('balance_class_recall', replace(config, class_weight='balanced')))
            if gap <= 0.05 and config.model_id in ('logistic_regression', 'svc'):
                upper = self.registry.get_model_spec(config.model_id).parameters['C'].high
                candidates.append(('increase_capacity', replace(config, hyperparameters={**config.hyperparameters, 'C': min(upper, config.hyperparameters['C'] * 3)})))
        seen = {c.model_id for c in tried}
        for model in MODEL_ORDER:
            if model not in seen:
                candidates.append(('explore_after_failure' if failed else 'explore_after_stagnation' if stagnant else 'explore_family',
                    ExperimentConfig(model, dict(self.registry.get_model_spec(model).defaults),
                                     PreprocessingConfig('median', 'standard'), dataset=self.dataset, seed=self.seed)))
        import uuid
        for reason, config in candidates:
            if not check_duplicate(config, tried, self.registry):
                self.last_rule = reason
                return replace(config, experiment_id=uuid.uuid4().hex[:12])
        # Deterministic escape when rule candidates have already been evaluated.
        fallback = RandomSearchProposer(self.dataset, self.seed, self.registry)
        fallback._rng = random.Random(self.seed + 1009 * len(history) + len(self._rejected))
        for _ in range(100):
            config = fallback.propose(history, budget_remaining)
            if not check_duplicate(config, tried, self.registry):
                self.last_rule = 'seeded_exploration_fallback'
                return config
        raise ValueError('No unused rule candidate found')
