"""Replay the two December demo runs offline, including full-data training and prediction.

Run from the repository root with
web/studio/.venv/bin/python -m scripts.check_studio_live_demo
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from scripts import studio_engine as engine, studio_web as web
from scripts.studio_export import export_model
from scripts.studio_hypothesis import VERSION, best

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'docs/defense/bao-ve/du-lieu-demo'
EVIDENCE = ROOT / 'reports/evidence/104-live-demo.json'


def check_bundle(archive, X, y, state):
    """Use only a trusted bundle generated here or downloaded from our own run."""
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        with ZipFile(archive) as bundle:
            bundle.extractall(folder)
        info = json.loads((folder / 'metadata.json').read_text())
        assert info['winner'] == state['winner']
        assert info['train_rows'] == info['cv_rows'] == len(X)
        assert info['cutoff'] == state['selected']['cutoff']
        assert info['features'] == list(X.columns)
        assert info['positive'] == state['positive']
        # These rows exercise the exported CLI, not independent performance.
        idx = np.arange(25)
        X.iloc[idx].to_csv(folder / 'rows.csv', index=False)
        subprocess.run([sys.executable, 'predict.py', 'rows.csv', 'scored.csv'],
                       cwd=folder, check=True, capture_output=True)
        saved = pd.read_csv(folder / 'scored.csv', dtype={'prediction': str})
        config = engine.decode_config(info['config'], engine.get_registry())
        direct = engine.fit(config, X, y, np.arange(len(y)), idx, scores=True)
        np.testing.assert_allclose(saved['score'], direct, rtol=1e-6, atol=1e-9)
        expected = np.where(direct >= info['cutoff'], info['positive'], info['negative'])
        np.testing.assert_array_equal(saved['prediction'], expected)
        return len(saved)


def check(case):
    data = (DATA / case['name']).read_bytes()
    assert hashlib.sha256(data).hexdigest() == case['sha256']
    frame = web.upload_frame(data)
    label, positive = case['label'], case['positive']
    negative, = set(frame[label].astype(str)) - {positive}
    opts = dict(case['goal'], label=label, positive=positive, exclude=[])
    prepared = web.prepare(frame, opts)
    X, y, _, folds, goal = prepared
    assert (len(X), X.shape[1], int(y.sum())) == (case['rows'], case['features'], case['positive_count'])
    assert len(folds) == 3 and all(len(rep) == 3 for rep in folds)
    assert VERSION == case['strategy']
    state = dict(id='replay', label=label, positive=positive, status='running', goal=goal,
                 strategy=VERSION, rows=len(X), decisions=[], trials=[], calls=0, charged=0., usage=0.)

    def planner(folder, current, messages, schema):
        # The normal web loop checks each recorded move against the newly built menu.
        return case['steps'][len(current['trials'])]['plan']

    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        web.optimize(prepared, folder, state, planner=planner)
        assert state['stop_code'] == 'search_complete' and 'test' not in state
        assert len(state['trials']) == len(case['steps']) == 24
        assert len(state['decisions']) == 16
        assert best(state['trials'][:8], goal)['id'] == case['warmup_best']
        assert state['winner'] == case['winner'] and state['feasible']
        for i, (trial, ref) in enumerate(zip(state['trials'], case['steps'])):
            assert trial['id'] == ref['id'] and trial['cutoff'] == ref['cutoff']
            for metric, value in ref['values'].items():
                np.testing.assert_allclose(trial['values'][metric], value, rtol=0, atol=1e-9)
            if i >= 8:
                decision = state['decisions'][i - 8]
                for field in ('parent', 'parameter', 'old', 'new'):
                    assert decision[field] == ref[field]
                np.testing.assert_allclose(decision['outcome']['primary_delta'], ref['fixed_delta'],
                                           rtol=0, atol=1e-9)
        export_model(prepared, folder, state, negative)
        n = check_bundle(folder / 'model.zip', X, y, state)
        return dict(dataset=case['name'], winner=state['winner'], trials=24, predictions_checked=n)


def main():
    with patch.object(engine.RequestBudgetClient, 'chat', side_effect=AssertionError('Offline only')) as mock:
        with threadpool_limits(1):
            cases = json.loads(EVIDENCE.read_text())['runs']
            assert len(cases) == 2
            checks = [check(case) for case in cases]
        mock.assert_not_called()
        print(json.dumps(dict(verified=checks, api_calls=mock.call_count), indent=2))


if __name__ == '__main__':
    main()
