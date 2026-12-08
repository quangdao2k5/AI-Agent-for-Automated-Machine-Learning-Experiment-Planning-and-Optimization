import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sklearn.ensemble import RandomForestClassifier
from scripts import grounded_suite as suite
from scripts.report_grounded_suite import audit_requests


def reference_fixture():
    model = RandomForestClassifier().get_params()
    model.pop('monotonic_cst', None)
    model['max_features'] = 'auto'
    params = {'2': {'strategy': 'mean', 'missing_values': float('nan'), 'add_indicator': False,
                    'fill_value': None, 'copy': True},
              '3': {'copy': True, 'with_mean': True, 'with_std': True}, '4': model,
              '5': {'steps': [{'oml-python:serialized_object': 'component_reference',
                               'value': {'key': key}} for key in ('imputer', 'scaler', 'model')]}}
    flow = {'id': '5', 'name': 'sklearn.pipeline.Pipeline(test)', 'dependencies': 'sklearn==1.0.2',
            'component': [{'identifier': key, 'flow': {'id': str(cid), 'name': name}} for key, cid, name in
                          [('model', 4, 'sklearn.ensemble._forest.RandomForestClassifier'),
                           ('scaler', 3, 'sklearn.preprocessing._data.StandardScaler'),
                           ('imputer', 2, 'sklearn.impute._base.SimpleImputer')]]}
    run = {'flow_id': '5', 'task_id': '12', 'uploader_name': 'fixture',
           'input_data': {'dataset': {'did': '13'}},
           'parameter_setting': [{'component': cid, 'name': k, 'value': json.dumps(v)}
                                 for cid, ps in params.items() for k, v in ps.items()],
           'output_data': {'evaluation': [{'name': 'predictive_accuracy', 'value': '.8'}]}}
    return {'run': run}, {'flow': flow}


class GroundedSuiteTests(unittest.TestCase):
    def test_exported_requests_cannot_leak_solution_or_raise_target(self):
        row = {'data_id': 13, 'seed': 42, 'role': 'calibration', 'baseline_cv': .7, 'witness_cv': .8}
        req = {'request_id': 'test', 'dataset': 'openml_13', 'seed': 42, 'role': 'calibration',
               'baseline_cv': .7, 'target_cv': .8, 'objective': 'reach_target', 'metric': 'mean_cv_macro_f1'}
        ref = [{'request_id': 'test', 'reference': row}]
        audit_requests([req], ref)
        for changes in [{'target_cv': .81}, {'target_cv': .79}, {'seed': 137},
                        {'role': 'validation'}, {'config': {'model_id': 'random_forest'}}]:
            with self.assertRaises(ValueError):
                audit_requests([{**req, **changes}], ref)

    def test_maximize_has_no_invented_threshold_or_global_optimum(self):
        row = {'data_id': 13, 'seed': 42, 'role': 'validation', 'baseline_cv': .8, 'witness_cv': .7}
        req = {'request_id': 'max', 'dataset': 'openml_13', 'seed': 42, 'role': 'validation',
               'baseline_cv': .8, 'objective': 'maximize', 'metric': 'mean_cv_macro_f1'}
        ref = [{'request_id': 'max', 'reference': row, 'reference_cv': .8}]
        audit_requests([req], ref)
        with self.assertRaises(ValueError):
            audit_requests([{**req, 'target_cv': .9}], ref)
        ref[0]['reference_cv'] = .7
        with self.assertRaises(ValueError):
            audit_requests([req], ref)

    def compile(self, run, flow, did=13):
        def read(path):
            return run if path.name == 'run_7.json' else flow
        with patch.object(suite, 'read', side_effect=read):
            return suite.compile_reference(7, did, ['a', 'b'], 42)

    def test_pipeline_step_order_and_equivalent_rf_alias(self):
        run, flow = reference_fixture()
        cfg, source = self.compile(run, flow)
        self.assertEqual(cfg.hyperparameters['max_features'], 'sqrt')
        self.assertEqual(cfg.preprocessing.numeric_scaling, 'standard')
        self.assertEqual(source['published_metric'], 'predictive_accuracy')

    def test_hidden_parameter_outside_registry_rejected(self):
        for parameter, value in [('min_samples_split', 17), ('n_estimators', 500), ('bootstrap', False)]:
            run, flow = reference_fixture()
            for p in run['run']['parameter_setting']:
                if p['component'] == '4' and p['name'] == parameter:
                    p['value'] = json.dumps(value)
            with self.assertRaises(ValueError):
                self.compile(run, flow)

    def test_different_dataset_cannot_borrow_reference(self):
        with self.assertRaisesRegex(ValueError, 'Run/dataset'):
            self.compile(*reference_fixture(), did=99)

    def test_extra_preprocessing_or_different_estimator_is_rejected(self):
        run, flow = reference_fixture()
        flow['flow']['component'][1]['flow']['name'] = 'sklearn.decomposition.PCA'
        with self.assertRaises(ValueError):
            self.compile(run, flow)
        run, flow = reference_fixture()
        steps = next(p for p in run['run']['parameter_setting'] if p['name'] == 'steps')
        values = json.loads(steps['value']);values[0], values[1] = values[1], values[0]
        steps['value'] = json.dumps(values)
        with self.assertRaises(ValueError):
            self.compile(run, flow)

    def test_source_missing_step_is_not_ignored(self):
        run, flow = reference_fixture()
        steps = next(p for p in run['run']['parameter_setting'] if p['name'] == 'steps')
        steps['value'] = json.dumps(json.loads(steps['value'])[1:])
        with self.assertRaisesRegex(ValueError, 'components/steps'):
            self.compile(run, flow)

    def test_arff_integrity_binary_scope_and_nominal_features(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root/'data_13.arff'
            desc = {'data_set_description': {'name': 'fixture', 'default_target_attribute': 'label'}}
            good = '@relation tiny\n@attribute x numeric\n@attribute label {no,yes}\n@data\n1,no\n2,yes\n'
            with patch.object(suite, 'SOURCES', root):
                for text, succeeds in [(good, True),
                      (good.replace('x numeric', 'x {1,2}'), False),
                      (good.replace('{no,yes}', '{no,yes,maybe}')+'3,maybe\n', False)]:
                    path.write_text(text)
                    desc['data_set_description']['md5_checksum'] = hashlib.md5(path.read_bytes()).hexdigest()
                    (root/'data_13.json').write_text(json.dumps(desc))
                    if succeeds:
                        X, y, _, _ = suite.load_numeric_data(13)
                        self.assertEqual(X.shape, (2, 1));self.assertEqual(set(y), {0, 1})
                    else:
                        with self.assertRaises(ValueError):
                            suite.load_numeric_data(13)
                path.write_text(good+'\n')
                with self.assertRaisesRegex(ValueError, 'checksum'):
                    suite.load_numeric_data(13)


if __name__ == '__main__':
    unittest.main()
