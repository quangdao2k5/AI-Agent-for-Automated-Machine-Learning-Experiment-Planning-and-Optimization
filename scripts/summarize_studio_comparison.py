"""Compute paired and per-dataset summaries from the locked five-method study."""
from collections import Counter
from itertools import combinations
from statistics import mean, median

from scripts.grounded_suite import read, require, sha
from scripts.studio_comparison_protocol import ARMS, OUT
from src.storage import write_json_atomic


def summarize():
    results = read(OUT/'results.json')
    require(results['lock_sha']==sha(OUT/'selection_lock.json'), 'Result lock mismatch')
    protocol = read(OUT/'protocol.json')
    rows = results['cases']
    require([r['case'] for r in rows]==[c['id'] for c in protocol['cases']], 'Incomplete matrix')
    def average(group):
        means = {arm:mean(r['methods'][arm]['test'] for r in group) for arm in ARMS}
        means.update(lr=mean(r['lr'] for r in group), product=mean(r['methods']['feedback']['product_test'] for r in group))
        return means
    per_dataset = {name:average([r for r in rows if r['dataset']==name]) for name in dict.fromkeys(r['dataset'] for r in rows)}
    scores = average(rows)
    at_half = {arm:mean(r['methods'][arm]['at_half'] for r in rows) for arm in ARMS}
    pairs = {}
    traces = []
    trace_counts = Counter()
    for other in ('blind','rule','random','tpe','lr'):
        deltas = [r['methods']['feedback']['test']-(r['lr'] if other=='lr' else r['methods'][other]['test']) for r in rows]
        pairs[other] = dict(delta=mean(deltas),median=median(deltas),wins=sum(d>1e-12 for d in deltas),
                            ties=sum(abs(d)<=1e-12 for d in deltas),losses=sum(d < -1e-12 for d in deltas))
    for row in rows:
        folder = OUT/'cases'/row['case']
        selections = {arm:read(folder/arm/'selection.json') for arm in ARMS}
        fb = selections['feedback']
        for other in ('blind','rule'):
            trace_counts['same_winner_'+other] += fb['winner']==selections[other]['winner']
            trace_counts['same_trial_set_'+other] += set(fb['trial_ids'])==set(selections[other]['trial_ids'])
        for d in fb['decisions']:
            trace_counts['search_decisions'] += 1
            trace_counts['role_'+d['plan']['choice_role']] += 1
            trace_counts['forecast_'+d['outcome']['status']] += 1
            trace_counts['allocation_changed_same_anchor'] += set(d['planned_ids'])!=set(d['same_anchor_hidden_batch'])
            traces.append(dict(case=row['case'], after=d['after'], leader=d['feedback']['leader']['id'],
                               choice=d['plan']['choice'], role=d['plan']['choice_role'], previous=d['plan']['previous_result'],
                               expected=d['plan']['expected_min_score'], outcome=d['outcome']['status'],
                               best_new=d['outcome']['best_variant'], measured=d['outcome']['measured']))
    entries = [m for r in rows for m in r['methods'].values()]
    llms = [r['methods'][arm] for r in rows for arm in ('blind','feedback')]
    positive_datasets = sum(v['feedback']>v['blind']+1e-12 for v in per_dataset.values())
    pairwise_overlap = {f'{a}_{b}':sum(r['methods'][a]['winner']==r['methods'][b]['winner'] for r in rows)
                        for a,b in combinations(ARMS,2)}
    return dict(results_sha=sha(OUT/'results.json'), dataset_means=per_dataset, means=scores, at_half=at_half,
                feedback_vs=pairs, positive_datasets=positive_datasets,
                score_gate=pairs['blind']['delta']>=.002 and positive_datasets>=2,
                trace_gate=all(r['methods']['feedback']['valid_search']==2 for r in rows),
                traces=dict(trace_counts), events=traces, pairwise_same_winner=pairwise_overlap,
                full_sessions=sum(r['trials']==24 for r in entries), trials=sum(r['trials'] for r in entries),
                status=dict(Counter(r['status'] for r in entries)), requests=sum(r['requests'] for r in llms),
                usage_usd=sum(r['usage_usd'] for r in llms), budget_usd=sum(r['budget_usd'] for r in llms),
                largest_session_usd=max(r['budget_usd'] for r in llms))


if __name__=='__main__':
    summary = summarize()
    write_json_atomic(OUT/'analysis.json',summary)
    for key,value in summary.items():
        if key!='events':
            print(key,value)
