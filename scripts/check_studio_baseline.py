"""Compare the published Studio demo with a local rule run. No GPT calls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from sklearn.datasets import load_breast_cancer
from threadpoolctl import threadpool_limits

from scripts import studio_engine as engine
from scripts.studio_five_methods import evaluate_arm
from scripts.studio_web import upload_frame


def compare():
    demo = json.loads((engine.ROOT/'artifacts/studio_release/demo.json').read_text())
    data = load_breast_cancer(as_frame=True)
    frame = data.data.copy()
    frame['diagnosis'] = data.target.map({0:'malignant', 1:'benign'})
    options = dict(label='diagnosis', positive='malignant', metric='macro_f1', mode='maximize')
    X, y, split, folds, _ = engine.prepare(upload_frame(frame.to_csv(index=False).encode()), options)
    dev, test = split['dev_indices'], split['test_indices']
    train, labels = X.iloc[dev].reset_index(drop=True), y.iloc[dev].reset_index(drop=True)
    meta = engine.base.make_dataset_summary('upload', train, labels, list(X), [])
    catalogue = engine.base.catalogue('upload', engine.SEED, meta)
    case = dict(actions=catalogue, seed=engine.SEED, cap=demo['cap'])
    actions = {a['id']:a for a in catalogue}

    def curve(aid):
        return engine.curve(actions[aid], train, labels, folds)

    with TemporaryDirectory() as temp, threadpool_limits(limits=1):
        result = evaluate_arm(case, 'rule', Path(temp), curve, audit=False)
        config = engine.decode_config(actions[result['winner']]['config'], engine.get_registry())
        pred = engine.fit(config, X, y, dev, test, scores=True)
        scores = engine.metrics(y.iloc[test], pred, result['cutoff'])
    return dict(dataset='breast_cancer', method='rule', seed=engine.SEED,
                api_calls=result['requests'], winner=result['winner'], cutoff=result['cutoff'],
                test=scores, demo_test=demo['test'], trial_ids=result['trial_ids'],
                same_order=result['trial_ids'] == [t['id'] for t in demo['trials']],
                same_selection=result['winner']==demo['winner'] and result['cutoff']==demo['selected']['cutoff'])


if __name__ == '__main__':
    print(json.dumps(compare(), ensure_ascii=False, indent=2))
