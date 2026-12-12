import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from sklearn.datasets import load_iris

from scripts import studio_engine as engine
from scripts.studio_export import export_model
from scripts.studio_predict import predict, read_features
from scripts.studio_web import read


class ExportTests(unittest.TestCase):
    def test_roundtrip_all_families_at_custom_cutoff(self):
        frame = load_iris(as_frame=True).frame.query('target > 0').reset_index(drop=True)
        frame['target'] = frame['target'].map({1: 'âm', 2: 'dương'})
        opts = dict(label='target', positive='dương', mode='maximize', metric='accuracy')
        prepared = engine.prepare(frame, opts)
        X, y, split, _, _ = prepared
        dev, test = split['dev_indices'], split['test_indices']
        meta = engine.base.make_dataset_summary('upload', X.iloc[dev], y.iloc[dev], list(X), [])
        starts = engine.base.catalogue('upload', engine.SEED, meta)[:8]
        self.assertEqual(len({a['family'] for a in starts}), 8)
        for action in starts:
            with self.subTest(action=action['id']), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                config = engine.decode_config(action['config'], engine.get_registry())
                predicted = engine.fit(config, X, y, dev, test, scores=True)
                state = dict(id='test', winner=action['id'], trials=[action], status='done', selected={'cutoff': .65},
                             test=engine.metrics(y.iloc[test], predicted, .65), **opts)
                export_model(prepared, folder, state, 'âm')
                with ZipFile(folder/'model.zip') as archive:
                    self.assertEqual(set(archive.namelist()), {'model.joblib', 'metadata.json', 'predict.py',
                                     'requirements.txt', 'README.txt', 'columns.csv'})
                    archive.extractall(folder)
                source, dest = folder/'new.csv', folder/'out.csv'
                X.iloc[test, ::-1].assign(extra='ignored').to_csv(source, index=False)
                predict(folder, source, dest)
                self.assertEqual(pd.read_csv(dest).prediction.tolist(),
                                 ['dương' if v >= .65 else 'âm' for v in predicted])
                with self.assertRaises(FileExistsError):
                    predict(folder, source, dest)
                (folder/'model.joblib').write_bytes(b'invalid')
                with self.assertRaisesRegex(ValueError, 'khác phiên'):
                    predict(folder, source, dest)

    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'input.csv'
            for csv in ('z\n1', 'x,x\n1,2', 'x\n1,2', 'x\ninf', 'x\n', 'x\nabc'):
                path.write_text(csv)
                with self.assertRaises(ValueError):
                    read_features(path, ['x'])
            path.write_text('x\n?\n1\n')
            self.assertTrue(pd.isna(read_features(path, ['x']).iloc[0,0]))

    def test_export_interruption_does_not_lose_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)/'state.json'
            state.write_text(json.dumps(dict(status='done', test={'accuracy': .7}, export='pending')))
            self.assertEqual(read(state)['status'], 'running')
            self.assertEqual(read(state, startup=True)['export'], 'failed')
            self.assertEqual(read(state)['test']['accuracy'], .7)
            self.assertEqual(read(state)['status'], 'done')
