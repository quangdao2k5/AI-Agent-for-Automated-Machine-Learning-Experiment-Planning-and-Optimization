"""Development only. Historical 079 and 083 data, never used for confirmation."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scripts import compare_studio_versions as comparison
from scripts import feedback_portfolio as portfolio
from scripts import studio_comparison_protocol as legacy
from scripts.grounded_suite import read, require

OUT = legacy.ROOT/'artifacts/feedback_portfolio_development'


def replay(case):
    name, seed = case['id'].rsplit('_',1)
    if name in legacy.SOURCES:
        X, y, _ = legacy.dataset(name)
        train, labels, folds, split = legacy.partitions(name, int(seed))
        dev, held = split['dev_indices'], split['test_indices']
        old = read(legacy.OUT/'cases'/case['id']/'feedback'/'selection.json')
    else:
        train, labels, folds, _, _ = comparison.legacy_inputs(case)
        X, y, parts, _ = comparison.candidate.bundle(case)
        dev, held = np.sort(np.r_[parts['search'],parts['judge']]), parts['test']
        old = read(comparison.OUT/case['id']/'selection.json')
    actions = {a['id']:a for a in case['actions']}
    archive = OUT / (case['id']+'.npz')
    if archive.exists():
        return
    oof, refit = {}, {}
    for key in old['trial_ids']:
        action = actions[key]
        oof[key] = portfolio.crossfit(action, train, labels, folds)
        require(abs(portfolio.choose(labels,oof[key])['values']['macro_f1'] - old['scores'][key]) < 1e-12,
                'Historical scores could not be reproduced')
        cfg = portfolio.studio.decode_config(action['config'],portfolio.studio.get_registry())
        refit[key] = portfolio.studio.fit(cfg,X,y,dev,held,scores=True)
    np.savez_compressed(archive, ids=list(oof), train=labels.to_numpy(), held=y.iloc[held].to_numpy(),
                        families=[actions[k]['family'] for k in oof], oof=list(oof.values()),
                        refit=list(refit.values()), winner=old['winner'], cutoff=old['product_cutoff'])
    print(case['id'],flush=True)


def screen(archive):
    with np.load(archive,allow_pickle=False) as saved:
        keys = saved['ids'].tolist()
        actions = {k:dict(family=f) for k,f in zip(keys,saved['families'].tolist(),strict=True)}
        labels, y = saved['train'], saved['held']
        oof, refit = [dict(zip(keys,saved[n],strict=True)) for n in ('oof','refit')]
        original = dict(members=[saved['winner'].item()],cutoff=saved['cutoff'].item())
    points = {k:portfolio.choose(labels,p) for k,p in oof.items()}
    best = portfolio.top_families(actions,points)
    ranked = sorted(keys,key=lambda k:points[k]['values']['macro_f1'],reverse=True)
    def pool(ids):
        return portfolio.pooled_point(ids,oof,labels)
    strategies = dict(studio=original,top_three=pool(ranked[:3]),top_five=pool(ranked[:5]),
                      diverse_three=pool(best[:3]),diverse_five=pool(best[:5]),
                      all_families=pool(best),greedy=portfolio.forward_selection(best,oof,labels))
    for n, roster in [('weighted',best[:4]),('weighted_all',best)]:
        weighted = [key for key in roster for _ in range(max(1,round(10*np.exp(30*(points[key]['values']['macro_f1']-points[best[0]]['values']['macro_f1'])))))]
        strategies[n] = pool(weighted)
    return {name:portfolio.studio.metrics(y,portfolio.average(s['members'],refit),s['cutoff'])['macro_f1']
            for name,s in strategies.items()}


def compare():
    from statistics import mean
    from src.storage import write_json_atomic
    cases = {p.stem:screen(p) for p in sorted(OUT.glob('*.npz'))}
    require(len(cases)==18, 'Development replay incomplete')
    summary = {}
    for name in next(iter(cases.values())):
        diffs = [r[name]-r['studio'] for r in cases.values()]
        summary[name] = dict(score=mean(r[name] for r in cases.values()),gain=mean(diffs),
                             wins=sum(x>1e-12 for x in diffs),losses=sum(x< -1e-12 for x in diffs))
    print(summary)
    write_json_atomic(OUT/'screen.json',dict(summary=summary,cases=cases))


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True, parents=True)
    cases = legacy.frozen()['cases'] + comparison.candidate.frozen()['cases']
    with ProcessPoolExecutor(max_workers=5) as workers:
        list(workers.map(replay,cases))
    compare()
