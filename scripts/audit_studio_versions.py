"""Recount both versions' held-out predictions and actual spending without API calls."""
from math import isclose
from statistics import mean

from scripts import compare_studio_versions as study
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows


def count(labels, probabilities, cutoff):
    confusion = [[0, 0], [0, 0]]
    for label, probability in zip(labels, probabilities, strict=True):
        confusion[label][int(probability >= cutoff)] += 1
    (tn, fp), (fn, tp) = confusion
    errors = fp + fn
    score = mean(2 * correct / (2 * correct + errors) for correct in (tn, tp))
    return dict(confusion=confusion, macro_f1=score)


def run():
    results = study.read(study.OUT / 'results.json')
    seal = study.read(study.OUT / 'selection_lock.json')
    study.require(results['selection_sha'] == study.sha(study.OUT / 'selection_lock.json') and
                  seal['protocol'] == study.sha(study.OUT / 'protocol.json'), 'Broken selection lock')
    study.verify_hashes(study.OUT, seal['files'])
    by_dataset = {}
    audits = []
    for row in results['rows']:
        name, cid = row['dataset'], row['case']
        old_folder = study.OUT / cid
        new_folder = study.candidate.OUT / cid
        old_selection = study.read(old_folder / 'selection.json')
        new_selection = study.read(new_folder / 'feedback/selection.json')
        old_pred = study.read(old_folder / 'test_predictions.json')
        new_pred = study.read(new_folder / 'test_predictions.json')
        winner = new_selection['winner']
        study.require(old_pred['indices'] == new_pred['indices'] and old_pred['labels'] == new_pred['labels']
                      and old_pred['winner'] == old_selection['winner'], 'Predictions do not match the selections')
        seen = by_dataset.setdefault(name, set())
        ids = old_pred['indices']
        study.require(len(set(ids)) == len(ids) and seen.isdisjoint(ids), 'Test observations duplicated')
        seen.update(ids)
        entry = dict(case=cid)
        for version, probabilities, cutoff, folder, pattern in (
            ('old', old_pred['probabilities'], old_selection['product_cutoff'], old_folder, '*.jsonl'),
            ('new', new_pred['probabilities'][winner['id']], winner['cutoff'], new_folder / 'feedback', 'after_*/*.jsonl'),
        ):
            evidence = count(old_pred['labels'], probabilities, cutoff)
            receipts = [r for path in sorted(folder.glob(pattern)) for r in read_rows(path)]
            usage, charged = float(spend(receipts, False)), float(spend(receipts))
            study.require(isclose(evidence['macro_f1'], row[version], abs_tol=1e-12, rel_tol=0) and
                          usage == row[version + '_usage'] and charged == row[version + '_budget'] <= row['cap'],
                          'Score or cost disagrees')
            entry[version] = dict(**evidence, requests=len(receipts), usage=usage, charged=charged)
        audits.append(entry)
    for name, indices in by_dataset.items():
        X, _, _, _ = study.candidate.data.dataset(name)
        study.require(indices == set(range(len(X))), 'Incomplete test coverage')
    gains = {name: mean(a['new']['macro_f1'] - a['old']['macro_f1'] for a in audits
                        if a['case'].rsplit('_', 1)[0] == name) for name in by_dataset}
    summary = results['summary']
    study.require(isclose(mean(gains.values()), summary['mean_gain'], abs_tol=1e-12, rel_tol=0), 'Mean differs')
    study.lock(study.OUT / 'audit.json', dict(results_sha=study.sha(study.OUT / 'results.json'),
               cases=audits, unique_test_rows={n: len(ids) for n, ids in by_dataset.items()},
               delta_excluding_one_dataset={n: mean(v for k, v in gains.items() if k != n) for n in gains}))


if __name__ == '__main__':
    run()
