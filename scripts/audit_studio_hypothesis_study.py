"""Build and independently replay the fixed 093 comparison. No OpenAI access."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from statistics import mean
from zipfile import ZipFile

import numpy as np
from threadpoolctl import threadpool_limits

from scripts import studio_engine as engine
from scripts.check_studio_hypothesis import checks, digest, summary, verify
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from scripts.studio_hypothesis_study import BRANCHES, CASES, EVIDENCE, ROOT, dataset, h, protocol, require
from src.storage import write_json_atomic

REPORT = EVIDENCE / '093-three-datasets.json'
PAIRED = EVIDENCE / '093-paired-test.json'


def read(path):
    return json.loads(path.read_text())


def receipt(key, branch, uid, meta):
    path = ROOT/key/uid
    request = read(path/'request.json')
    state = read(path/'state.json')
    # The control uses the same optimizer as hypothesis-v1 but a different planner.
    optimizer = '079' if branch=='079' else h.VERSION
    require(state['strategy']==optimizer and request['strategy']==branch and state['id']==uid, 'Session mismatch')
    if branch=='first_valid':
        require(state['agent_model']==branch and all(d['plan']['move']==next(iter(d['context']['menu']))
                                                    for d in state['decisions']), 'Unexpected control policy')
    require(all(request[k]==v for k,v in meta['options'].items()), 'Task changed')
    require(state['status']=='done' and state['stop_code']=='search_complete', 'Incomplete')
    rows = read_rows(path/'ledger.jsonl')
    count = {h.VERSION:16, '079':3, 'first_valid':0}[branch]
    require(state['calls']==len(rows)==count and state['test_rows']==meta['test_rows'], 'Unexpected count')
    require(all(r['status']=='response' and not r['budget_anomaly'] and r['session']==uid
                and r['model']==state['agent_model'] and r['finish_reason']=='stop' for r in rows), 'Ledger mismatch')
    require(float(spend(rows,False))==state['usage'] and float(spend(rows))==state['charged']
            <=state['cap']==meta['cap'], 'Budget mismatch')
    out = dict(id=uid, model=state['agent_model'], group=state['group'], calls=count,
               usage=state['usage'], charged=state['charged'], result=summary(state),
               request_sha256=[r['request_quote']['request_sha256'] for r in rows])
    if rows:
        require(state['export']=='ready', 'Missing export')
        with ZipFile(path/'model.zip') as bundle:
            require(bundle.testzip() is None and json.loads(bundle.read('metadata.json'))['run']==uid, 'Wrong archive')
        out['plans'] = [d['plan'] for d in state['decisions']]
        out['usage_by_call'] = [{k:r[k] for k in ('prompt_tokens','completion_tokens','cached_tokens',
                                                  'cost_usd','upper_cost_usd')} for r in rows]
    if branch==h.VERSION:
        out['checks'] = checks(state)
        for i, d in enumerate(state['decisions'],8):
            ctx = d['context']
            prior = state['decisions'][i-9]['outcome'] if i>8 else None
            require(d['after']==ctx['through']==i and ctx['last']['id']==state['trials'][i-1]['id']
                    and ctx['previous_check']==prior and d['planned_ids']==[state['trials'][i]['id']]
                    and ctx['menu'][d['plan']['move']]==[d['parent'],d['parameter'],d['new']], 'Trace mismatch')
    return out, digest(state['trials'][:8])


def collect():
    spec = read(ROOT/'protocol.json')
    require(spec==protocol(), 'Frozen protocol changed')
    runs, warmups = {}, {}
    for key, meta in spec['cases'].items():
        runs[key] = {}
        ids = read(ROOT/key/'runs.json')
        for branch in BRANCHES:
            rec, warm = receipt(key, branch, ids[branch], meta)
            require(warmups.setdefault(key,warm)==warm, 'Different first eight trials')
            require(not rec['calls'] or rec['model']==spec['model'], 'Different LLM')
            runs[key][branch] = rec
    return dict(protocol=spec, warmup_sha256=warmups, runs=runs, comparison=compare(runs))


def compare(runs):
    def test(key, branch):
        return runs[key][branch]['result']['test']['macro_f1']
    def subset(keys):
        scores = {b:mean(test(k,b) for k in keys) for b in BRANCHES}
        paired = {}
        for b in ('079','first_valid'):
            delta = [test(k,h.VERSION)-test(k,b) for k in keys]
            paired[b] = dict(mean_delta=mean(delta), wins=sum(d>0 for d in delta),
                             ties=delta.count(0), losses=sum(d<0 for d in delta))
        return dict(test_means=scores, comparison_vs=paired)
    cases = {}
    for k, group in runs.items():
        checks_ = group[h.VERSION]['checks']
        cases[k] = dict(signals_met=[d['trial'] for d in checks_ if d['outcome']['status']=='met'],
                        new_leaders=[d['trial'] for d in checks_ if d['outcome']['new_leader']],
                        test_delta_vs_079=test(k,h.VERSION)-test(k,'079'),
                        test_delta_vs_rule=test(k,h.VERSION)-test(k,'first_valid'))
    return dict(all_three=subset(list(runs)), excluding_previously_used=subset(['pc4','pumpkin']),
                usage={b:sum(g[b]['usage'] for g in runs.values()) for b in BRANCHES},
                charged={b:sum(g[b]['charged'] for g in runs.values()) for b in BRANCHES}, cases=cases)


def replay(args):
    key, branch, record, warmup, meta = args
    with threadpool_limits(limits=1):
        observed, prepared, _, _ = dataset(key)
        require(observed==meta, 'Data or split changed')
        print(key, branch, 'replaying without cache', flush=True)
        verify(prepared, branch, record, warmup)
        return key, branch


def paired_test(key, runs):
    """Resample paired, frozen test predictions by exact-feature groups, not individual folds."""
    meta, (X,y,split,_,_), _, _ = dataset(key)
    test = split['test_indices']
    actual = y.iloc[test].to_numpy()
    groups = X.iloc[test].groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    group_count = int(groups.max())+1
    predictions, counts = {}, {}
    with threadpool_limits(limits=1):
        for branch in BRANCHES:
            winner = runs[branch]['result']
            cfg = engine.decode_config(winner['config'], engine.get_registry())
            scores = engine.fit(cfg, X, y, split['dev_indices'], test, scores=True)
            require(engine.metrics(actual, scores, winner['cutoff']) == winner['test'], 'Test refit mismatch')
            predictions[branch] = scores >= winner['cutoff']
            # Index 0..3 means TN, FP, FN, TP.
            counts[branch] = np.zeros((group_count,4),dtype=np.int32)
            np.add.at(counts[branch], (groups, 2*actual+predictions[branch]), 1)
    rng = np.random.default_rng(20261215)
    samples = {b:[] for b in BRANCHES}
    for _ in range(40):
        picked = rng.integers(group_count, size=(250,group_count))
        for b in BRANCHES:
            tn,fp,fn,tp = counts[b][picked].sum(axis=1).T
            require(np.all((tp+fn>0)&(tn+fp>0)), 'Empty bootstrap class')
            samples[b].extend(tp/(2*tp+fp+fn)+tn/(2*tn+fp+fn))
    pairs = {}
    for b in ('079', 'first_valid'):
        delta = np.subtract(samples[h.VERSION], samples[b])
        new = predictions[h.VERSION]==actual
        old = predictions[b]==actual
        pairs[b] = dict(corrected=int((new & ~old).sum()), introduced=int((~new & old).sum()),
                        delta_95pct=np.quantile(delta,[.025,.975]).tolist())
    return dict(test_rows=meta['test_rows'], feature_groups=group_count, compared_with=pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('publish','verify','paired'))
    args = parser.parse_args()
    result = collect() if args.mode=='publish' else read(REPORT)
    require(result['protocol']==protocol() and result['comparison']==compare(result['runs']), 'Metadata changed')
    if args.mode=='paired':
        analysis = dict(seed=20261215, resamples=10000, statistic='test Macro-F1 of hypothesis-v1 minus reference',
                        scope='paired test groups, conditional on frozen choices, same split, no retuning',
                        cases={k:paired_test(k, result['runs'][k]) for k in CASES})
        print(json.dumps(analysis, indent=2))
        write_json_atomic(PAIRED, analysis)
        return
    tasks = [(k,b,result['runs'][k][b],result['warmup_sha256'][k],result['protocol']['cases'][k])
             for k in CASES for b in BRANCHES]
    print(json.dumps(result['comparison'],indent=2),flush=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        require(len(list(pool.map(replay, tasks)))==9, 'Partial replay')
    if args.mode=='publish':
        require(not REPORT.exists() or read(REPORT)==result, 'Evidence already exists')
        write_json_atomic(REPORT,result)
    print('Verified all 9 sessions and 216 trials',flush=True)


if __name__ == '__main__':
    main()
