"""New uploads use full-data CV. Research replay keeps its independent holdout."""
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import joblib
import numpy as np
import pandas as pd
from sklearn.datasets import load_iris

from scripts import studio_engine as engine, studio_training as training, studio_web
from scripts.studio_export import can_export, export_model
from scripts.studio_predict import predict, scores


class UploadTrainingTests(unittest.TestCase):
    def setUp(self):
        self.frame = load_iris(as_frame=True).frame.query('target > 0').reset_index(drop=True)
        self.frame['target'] = self.frame['target'].map({1: 'âm', 2: 'dương'})
        self.opts = dict(label='target', positive='dương', mode='maximize', metric='accuracy')

    def test_repeats_cover_every_row_and_keep_duplicate_features_together(self):
        frame = pd.concat([self.frame, self.frame.iloc[:5]], ignore_index=True)
        frame.loc[100, 'target'] = 'dương'
        X, y, split, folds, _ = studio_web.prepare(frame, self.opts)
        self.assertEqual(split, {'evaluation': 'full_cv'})
        self.assertEqual(len(folds), 3)
        groups = X.groupby(list(X), dropna=False).ngroup().to_numpy()
        for repeat in folds:
            self.assertEqual(len(repeat), 3)
            self.assertEqual(sorted(i for _, va in repeat for i in va), list(range(len(frame))))
            for tr, va in repeat:
                self.assertTrue(set(groups[tr]).isdisjoint(groups[va]))
                self.assertEqual(set(y.iloc[va]), {0, 1})
                self.assertEqual(len(tr) + len(va), len(frame))
        research = engine.prepare(self.frame, self.opts)[2]
        self.assertEqual(len(research['test_indices']), 20)

    def test_insufficient_independent_groups(self):
        frame = self.frame.copy()
        frame['x'] = frame.index % 2
        with self.assertRaisesRegex(ValueError, 'ba phần'):
            studio_web.prepare(frame[['x', 'target']], self.opts)

    def test_easy_target_keeps_best_cv_threshold_without_gpt(self):
        opts = dict(self.opts, mode='target', target=.5)
        prepared = studio_web.prepare(self.frame, opts)
        X, y, _, folds, goal = prepared
        state = dict(goal=goal, strategy='hypothesis-v1', trials=[], decisions=[], rows=len(y))
        with tempfile.TemporaryDirectory() as tmp:
            training.optimize(prepared, Path(tmp), state, planner=self.fail)
        self.assertEqual(state['stop_code'], 'target_met')
        self.assertTrue(can_export(state))
        self.assertEqual(len(state['trials']), 1)
        points = engine.curve(state['trials'][0], X, y, folds)
        self.assertEqual(state['selected'], engine.choose_point(points, goal))
        self.assertEqual(state['baseline'], next(p for p in points if p['cutoff'] == .5)['values'])

    def test_export_matches_full_fit_for_all_eight_families(self):
        prepared = studio_web.prepare(self.frame, self.opts)
        X, y, _, folds, goal = prepared
        meta = engine.base.make_dataset_summary('upload', X, y, list(X), [])
        starts = engine.base.catalogue('upload', engine.SEED, meta)[:8]
        self.assertEqual(len({a['family'] for a in starts}), 8)
        indices = np.arange(len(y))
        for action in starts:
            with self.subTest(family=action['family']), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                selected = engine.choose_point(engine.curve(action, X, y, folds), goal)
                state = dict(id='local', winner=action['id'], trials=[action], status='done',
                             evaluation='full_cv', selected=selected, rows=len(y), cv_rows=len(y),
                             cv_folds=3, cv_repeats=3, **self.opts)
                self.assertFalse(can_export(dict(state, cv_rows=80)))
                export_model(prepared, folder, state, 'âm')
                with ZipFile(folder/'model.zip') as archive:
                    archive.extractall(folder)
                info = json.loads((folder/'metadata.json').read_text())
                self.assertEqual(info['train_rows'], len(y))
                self.assertEqual(info['cv_metrics'], selected['values'])
                self.assertNotIn('test', info)
                model = joblib.load(folder/'model.joblib')
                config = engine.decode_config(action['config'], engine.get_registry())
                expected = engine.fit(config, X, y, indices, indices, scores=True)
                np.testing.assert_allclose(scores(model, X, config.model_id), expected)
                if config.model_id == 'knn':
                    self.assertEqual(model[-1].n_samples_fit_, len(y))
                X.to_csv(folder/'input.csv', index=False)
                predict(folder, folder/'input.csv', folder/'result.csv')
                self.assertEqual(pd.read_csv(folder/'result.csv').prediction.tolist(),
                                 ['dương' if x >= selected['cutoff'] else 'âm' for x in expected])
