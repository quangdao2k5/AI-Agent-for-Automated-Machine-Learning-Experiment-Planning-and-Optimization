"""Fixed shortlist: incumbent, initialization, best remaining model family.

No thresholds tuned to held-out results. All selection uses development scores.
"""
from src.storage import get_best_so_far


def shortlist(history, limit=3):
    if limit < 2:
        raise ValueError('Need room for incumbent and initialization')
    successful = [r for r in history if r.status == 'success']
    if not successful:
        raise ValueError('No successful result')
    incumbent = get_best_so_far(successful)
    chosen = [incumbent]
    if history[0].status == 'success' and history[0].config.signature() != incumbent.config.signature():
        chosen.append(history[0])
    remaining = sorted(successful, key=lambda r: -r.mean_cv_macro_f1)
    while len(chosen) < limit:
        signatures = {r.config.signature() for r in chosen}
        families = {r.config.model_id for r in chosen}
        eligible = [r for r in remaining if r.config.signature() not in signatures]
        diverse = [r for r in eligible if r.config.model_id not in families]
        if not eligible:
            break
        chosen.append((diverse or eligible)[0])
    return chosen


def confirmation_winner(candidates, scores):
    """Both repetitions must succeed. Keep old incumbent if none can be confirmed.

    Tie order follows the pre-registered shortlist, with original incumbent first.
    Returns None if confirmation produced no complete candidate, never a fake score.
    """
    eligible = [r for r in candidates if len(scores.get(r.experiment_id, [])) == 2
                and all(x is not None for x in scores[r.experiment_id])]
    if not eligible:
        return None
    return max(eligible, key=lambda r: sum(scores[r.experiment_id])/2)
