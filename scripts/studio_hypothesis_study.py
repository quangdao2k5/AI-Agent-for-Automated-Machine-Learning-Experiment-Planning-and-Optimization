"""Report 093. Freeze three datasets before running 079, one-edit GPT and the first-edit control."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
from zipfile import ZipFile

import pandas as pd
from scipy.io import arff
from threadpoolctl import threadpool_limits

from scripts import studio_engine as engine, studio_hypothesis as h, studio_web as web
from scripts.check_studio_hypothesis import digest
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from src.storage import write_json_atomic

ROOT = web.DATA / 'assessment093'
EVIDENCE = engine.ROOT / 'reports/evidence'
CASES = {
    'bankruptcy': ('bankruptcy.zip', 'https://archive.ics.uci.edu/static/public/572/taiwanese+bankruptcy+prediction.zip',
                   'c346f5ad2618cb198e7ed8306cf2f31fe3bb2ec60acdbbe1736788d50f269aac',
                   'Bankrupt?', '1', 6819, 95, 220, 0.066),
    'pc4': ('pc4.arff', 'https://openml.org/data/v1/download/53932/pc4.arff',
            'a257bbf9d05df9b6a12675e5a74da2b138c59591f24bc3866c68f8abc67624c1',
            'c', 'TRUE', 1458, 37, 178, 0.066),
    'pumpkin': ('pumpkin.zip', 'https://www.muratkoklu.com/datasets/vtdhnd05.php',
                'b72738d3645c2a5816c8d884502d2a7ba0bd4028a237d31c6cf3e9741059d38e',
                'Class', 'URGUP_SIVRISI', 2500, 12, 1200, 0.036),
}
BRANCHES = (h.VERSION, '079', 'first_valid')


def require(test, message):
    if not test:
        raise ValueError(message)


def dataset(key):
    filename, url, checksum, label, positive, rows, features, positives, cap = CASES[key]
    src = ROOT / 'sources' / filename
    require(sha256(src.read_bytes()).hexdigest() == checksum, 'Source changed: ' + key)
    if key == 'bankruptcy':
        with ZipFile(src) as archive:
            data = archive.read('data.csv')
    else:
        if key == 'pumpkin':
            with ZipFile(src) as archive:
                raw = archive.read('Pumpkin_Seeds_Dataset/Pumpkin_Seeds_Dataset.arff')
        else:
            raw = src.read_bytes()
        frame = pd.DataFrame(arff.loadarff(StringIO(raw.decode('utf-8')))[0])
        frame[label] = frame[label].str.decode('utf-8')
        data = frame.to_csv(index=False).encode()
    require(len(data) <= web.MAX, 'Studio upload size')
    frame = web.upload_frame(data)
    opts = dict(name=key+'.csv', metric='macro_f1', mode='maximize', label=label, positive=positive, exclude=[])
    prepared = engine.prepare(frame, opts)
    X, y, split, folds, _ = prepared
    require(X.shape == (rows, features) and int(y.sum()) == positives, 'Unexpected shape or label')
    dev, test = (list(map(int, split[k+'_indices'])) for k in ('dev','test'))
    partitions = [[[list(map(int,a)), list(map(int,b))] for a,b in rep] for rep in folds]
    require(not set(dev).intersection(test) and len(set(dev+test)) == rows, 'Invalid test split')
    meta = dict(source=url, sha256=checksum, csv_sha256=sha256(data).hexdigest(), rows=rows, features=features,
                positive_rows=positives, test_rows=len(test), positive_test=int(y.iloc[test].sum()),
                options=opts, cap=cap, seed=engine.SEED, partitions_sha256=digest([dev,test,partitions]))
    return meta, prepared, data, next(v for v in frame[label].unique() if v != positive)


def protocol():
    web.configure_live_model()
    return dict(date='2026-12-15', primary='paired difference in final test macro_f1 vs 079 and first_valid',
                weighting='one vote per extra dataset, Phoneme excluded', branches=list(BRANCHES),
                exploratory='CV winner turn, direction of declared signal at fixed cutoff, costs, errors',
                model=engine.POLICY['model']['id'], trials=24, api_attempts_per_branch=[16, 3, 0],
                method_hashes={p.name:sha256(p.read_bytes()).hexdigest() for p in map(Path, (
                    engine.__file__, h.__file__, 'scripts/studio_feedback.py', 'configs/selected_llm_v4.json',
                    'configs/grounded_cost_policy_v4.json', 'configs/experiment_space.json'))},
                cases={key:dataset(key)[0] for key in CASES})


def first_valid(folder, state, messages, schema):
    ctx = json.loads(messages[-1]['content'])
    return dict(move=next(iter(ctx['menu'])), signal='macro_f1', previous_result=ctx['previous_result'],
                update='Đối chứng theo luật', mechanism='Chọn thay đổi đầu tiên còn hợp lệ.')


def run_case(key):
    web.configure_live_model()
    meta, prepared, data, negative = dataset(key)
    home = ROOT / key
    home.mkdir(exist_ok=False)
    upload = uuid4().hex
    with (web.DATA/'uploads'/upload).open('xb') as stream:
        stream.write(data)
    results = {}
    cache = {}
    measure = engine.curve

    def measured(action, X, y, folds):
        # One cache per dataset, same seed, development rows and CV folds. Never cache planning or test.
        require(folds is prepared[3], 'Different CV partitions')
        config = {k:v for k,v in action['config'].items() if k!='experiment_id'}
        identity = digest(config)
        if identity not in cache:
            cache[identity] = measure(action, X, y, folds)
        return deepcopy(cache[identity])

    with threadpool_limits(limits=1), patch.object(engine, 'curve', measured):
        for branch, count in zip(BRANCHES, (16,3,0), strict=True):
            uid = uuid4().hex
            folder = home/uid
            folder.mkdir()
            opts = dict(meta['options'], upload=upload, strategy=branch)
            write_json_atomic(folder/'request.json', opts)
            state = dict(id=uid, name=opts['name'], strategy=branch, goal=prepared[-1], label=opts['label'],
                         agent_model=engine.POLICY['model']['id'] if count else 'first_valid',
                         positive=opts['positive'], rows=meta['rows'], features=meta['features'], trials=[],
                         decisions=[], usage=0., charged=0., calls=0, status='running', export='pending')
            print(key, branch, uid, 'started', flush=True)
            if branch=='079':
                engine.optimize(prepared, folder, state)
            else:
                h.optimize(prepared, folder, state, planner=h.ask if count else first_valid)
            ledger = read_rows(folder/'ledger.jsonl')
            print(key, branch, state['stop_code'], len(state['trials']), 'trials',
                  state['calls'], 'calls', state['charged'], 'USD', flush=True)
            require(state['status']=='done' and len(state['trials'])==24, 'Stopped: '+key+' '+state['stop_code'])
            require(count==len(ledger)==state['calls'] and state['cap']==meta['cap'], 'Check attempts or cap')
            require(all(r['status']=='response' and not r['budget_anomaly'] and r['model']==state['agent_model']
                        for r in ledger), 'Inspect API receipts')
            require(float(spend(ledger,False))==state['usage'] and float(spend(ledger))==state['charged']<=meta['cap'],
                    'Budget mismatch')
            if count:
                web.export_model(prepared, folder, state, negative)
                state['export']='ready'
            else:
                state['export']='unavailable'
            write_json_atomic(folder/'state.json', state)
            results[branch] = uid
            write_json_atomic(home/'runs.json', results)
    print(key, 'distinct CV evaluations', len(cache), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze','live'))
    args=parser.parse_args()
    path = ROOT/'protocol.json'
    expected = protocol()
    if args.action=='freeze':
        with path.open('x') as stream:
            json.dump(expected, stream, ensure_ascii=False, indent=2)
        print(json.dumps(expected['cases'], indent=2))
    else:
        require(json.loads(path.read_text()) == expected, 'Inputs changed after freeze')
        require(all(not (ROOT/k).exists() for k in CASES), 'Run exists, never reissue calls')
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(run_case, CASES))


if __name__ == '__main__':
    main()
