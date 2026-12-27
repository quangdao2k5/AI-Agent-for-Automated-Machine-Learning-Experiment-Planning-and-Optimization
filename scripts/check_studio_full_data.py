"""Offline integration check. Requires local sources from the archived 093 study."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd

from scripts import studio_engine as engine, studio_hypothesis as hypothesis
from scripts import studio_hypothesis_study as study, studio_web as web
from scripts.studio_comparison_protocol import frozen
from scripts.studio_export import export_model


def check_export(prepared, options, negative):
    """Exercise the production upload path with a deterministic offline decision rule."""
    X, y, _, _, goal = prepared
    state = dict(id='check', goal=goal, label=options['label'], positive=options['positive'],
                 strategy=hypothesis.VERSION, status='running', rows=len(y), trials=[], decisions=[],
                 usage=0., charged=0., calls=0)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        web.optimize(prepared, folder, state, planner=study.first_valid)
        assert state['stop_code'] == 'search_complete' and 'test' not in state
        assert len(state['trials']) == 24
        assert state['selected']['values']['macro_f1'] == max(t['values']['macro_f1'] for t in state['trials'])
        export_model(prepared, folder, state, negative)
        with ZipFile(folder/'model.zip') as archive:
            archive.extractall(folder)
        info = json.loads((folder/'metadata.json').read_text())
        assert info['train_rows'] == info['cv_rows'] == len(y)
        # Test serialization, CLI parsing and scoring, not generalization.
        X.iloc[:25].to_csv(folder/'samples.csv', index=False)
        subprocess.run([sys.executable, 'predict.py', 'samples.csv', 'predictions.csv'],
                       cwd=folder, check=True, capture_output=True)
        config = engine.decode_config(info['config'], engine.get_registry())
        direct = engine.fit(config, X, y, np.arange(len(y)), np.arange(25), scores=True)
        saved = pd.read_csv(folder/'predictions.csv')
        np.testing.assert_allclose(saved['score'], direct, rtol=1e-6, atol=1e-9)
        return dict(planner='first_valid (offline)', trials=len(state['trials']), winner=info['winner'],
                    cv_macro_f1=info['cv_metrics']['macro_f1'], train_rows=info['train_rows'],
                    matched_prediction_scores=len(saved))


def check():
    with patch.object(engine.RequestBudgetClient, 'chat', side_effect=AssertionError('Offline only')) as mock:
        assert study.protocol() == json.loads((study.ROOT/'protocol.json').read_text())
        info = dict(frozen_093_matches=True, frozen_079_cases=len(frozen()['cases']), cases=[])
        for key in ('pc4', 'pumpkin', 'bankruptcy'):
            meta, historical, data, negative = study.dataset(key)
            prepared = web.prepare(web.upload_frame(data), meta['options'])
            _, y, _, folds, _ = prepared
            case = dict(dataset=key, rows=len(y), historical_test_rows=len(historical[2]['test_indices']),
                        validation_rows=[[len(va) for _, va in rep] for rep in folds])
            if key == 'pc4':
                case.update(check_export(prepared, meta['options'], negative))
            info['cases'].append(case)
        mock.assert_not_called()
        return dict(**info, api_calls=mock.call_count)


if __name__ == '__main__':
    print(json.dumps(check(), indent=2))
