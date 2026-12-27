"""Read-only checks for Studio's paired, out-of-fold measurements."""
from math import isfinite


def support(rows):
    """Every CV repeat must contain the same positives and negatives."""
    if not rows or any(type(r[k]) is not int or r[k] < 0
                       for r in rows for k in ('TP', 'TN', 'FP', 'FN')):
        raise ValueError('Invalid counts')
    counts = {(r['TP'] + r['FN'], r['TN'] + r['FP']) for r in rows}
    if len(counts) != 1 or min(next(iter(counts))) <= 0:
        raise ValueError('Inconsistent support')
    return next(iter(counts))


def totals(rows):
    return {k: sum(r[k] for r in rows) for k in ('FP', 'FN')}


def fixed_errors(parent, trial, outcome):
    """Recover the mean FP/FN at the *parent* cutoff, even after retuning.

    Studio counts each development row once per repeat. Denominators are
    constant, so mean recall and accuracy determine integer totals exactly.
    Never substitute the child's retuned counts for this paired comparison.
    """
    try:
        rows = parent['repeats']
        pos, neg = support(rows)
        n = len(rows)
        if (support(trial['repeats']) != (pos, neg) or len(trial['repeats']) != n
                or parent['cutoff'] != outcome['fixed_cutoff'] or len(outcome['paired']) != n):
            return None

        def recover(values):
            recall, accuracy = values['recall'], values['accuracy']
            if any(type(x) not in (float, int) or not isfinite(x) or not 0 <= x <= 1
                   for x in (recall, accuracy)):
                raise ValueError('Invalid CV metrics')
            fn = pos * n * (1 - recall)
            fp = (pos + neg) * n * (1 - accuracy) - fn
            if any(abs(x - round(x)) > 1e-6 or not 0 <= round(x) <= bound * n
                   for x, bound in ((fp, neg), (fn, pos))):
                raise ValueError('Counts cannot be recovered exactly')
            return dict(FP=round(fp), FN=round(fn))

        before = recover(outcome['before'])
        after = recover(outcome['after'])
        if before != totals(rows):
            return None
        if trial['cutoff'] == parent['cutoff'] and after != totals(trial['repeats']):
            return None
        return dict(repeats=n, before={k: v/n for k, v in before.items()},
                    after={k: v/n for k, v in after.items()})
    except (KeyError, TypeError, ValueError, OverflowError):
        # A partial or older record can still display the original metrics.
        return None
