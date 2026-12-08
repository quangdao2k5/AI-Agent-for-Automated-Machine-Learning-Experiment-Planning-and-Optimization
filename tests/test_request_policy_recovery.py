import copy
import unittest

from scripts.recover_request_policy_v2 import effective_task
from scripts.continue_budget_calibration import bounded_costs


def test_replacement_only_changes_predeclared_identity_not_objective_or_seed():
    original = {'case': {'id': 'train_noisy_0p1', 'target': .82, 'request': 'fixed'}, 'seed': 302}
    saved = copy.deepcopy(original)
    replacement = effective_task(original)
    assert original == saved
    assert replacement['case']['id'].endswith('__infrastructure_replacement1')
    replacement['case']['id'] = original['case']['id']
    assert replacement == original
    assert effective_task({**original, 'seed': 301}) == {**original, 'seed': 301}
    assert effective_task(effective_task(original)) == effective_task(original)


def test_original_unknown_attempt_remains_in_global_budget():
    rows = [{'session': 'old', 'status': 'unknown', 'reserved_usd': .108},
            {'session': 'replacement', 'status': 'response', 'cost_usd': .01, 'upper_cost_usd': .012}]
    assert bounded_costs(rows, conservative=True) == .12
    assert bounded_costs(rows, 'replacement', conservative=True) == .012


class RecoveryTests(unittest.TestCase):
    def test_replacement_scope(self):
        test_replacement_only_changes_predeclared_identity_not_objective_or_seed()

    def test_unknown_charge_is_preserved(self):
        test_original_unknown_attempt_remains_in_global_budget()

    def test_validation_mapping_composes_without_changing_other_tasks(self):
        from scripts.recover_request_policy_validation import effective_task as map_validation, session_path
        request = {'case': {'id': 'validation_moons_maximize', 'target': .9}, 'seed': 901}
        mapped = map_validation(request)
        assert mapped['case']['id'].endswith('__infrastructure_replacement1')
        assert mapped['case']['target'] == request['case']['target']
        assert map_validation(mapped) == mapped
        config = {'model': {'id': 'fixture'}}
        train = {'case': {'id': 'train_noisy_0p1'}, 'seed': 302}
        assert 'train_noisy_0p1__infrastructure_replacement1' in str(session_path(train, config))
        assert 'validation_moons_maximize__infrastructure_replacement1' in str(session_path(request, config))
        assert map_validation({**request, 'seed': 302}) == {**request, 'seed': 302}
