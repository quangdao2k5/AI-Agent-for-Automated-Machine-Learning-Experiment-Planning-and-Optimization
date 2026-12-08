"""Allocate trials using recorded within-dataset feedback.

Candidate generation is separate. This module can only see candidate
configurations and measurements explicitly returned for already-tried IDs.
"""
from collections import Counter, defaultdict
from math import log, sqrt
from statistics import mean

from scripts.grounded_suite import require

COMMON_FAMILIES = 8


def repeat_scores(folds):
    require(len(folds)==9,'Expected three ordered three-fold repetitions')
    return tuple(mean(folds[i:i+3]) for i in range(0,9,3))


def choose(catalogue, tried, measured=None):
    """Choose one action and expose the evidence behind its allocation.

    Exploration is balanced across model families without measured feedback.
    With feedback, rank each family's best observed result against the current
    leader on identical repetitions and add an exploration allowance.
    """
    remaining = [a for a in catalogue if a['id'] not in tried]
    counts = Counter(x['family'] for x in catalogue if x['id'] in tried)
    families = list(dict.fromkeys(x['family'] for x in remaining))
    require(families,'No candidate remains')
    if measured is None or len(tried)<COMMON_FAMILIES:
        selected = min(remaining,key=lambda x:counts[x['family']])
        return selected,{'rule':'initial_coverage' if len(tried)<COMMON_FAMILIES else 'balanced_allocation',
                         'family_trials':dict(counts),'evidence_ids':[],'ranking':[]}
    require(set(measured)==set(tried),'Measurements must match tried IDs')
    prior = {x['id']:x for x in catalogue if x['id'] in tried}
    successes = [(i,repeat_scores(scores)) for i,scores in measured.items() if scores is not None]
    if not successes:
        return choose(catalogue,tried)
    leader_id,leader = max(successes,key=lambda x:mean(x[1]))
    by_family = defaultdict(list)
    for candidate_id,scores in successes:
        by_family[prior[candidate_id]['family']].append((candidate_id,scores))
    ranking = []
    for family in families:
        best_id,scores = max(by_family.get(family,[(None,(0.,0.,0.))]),key=lambda x:mean(x[1]))
        deltas = [a-b for a,b in zip(scores,leader)]
        # Same unit as macro-F1. Preset 0.02, comparable to two percentage points.
        allowance = .02*sqrt(log(len(tried)+1)/(max(counts[family],1)))
        ranking.append({'family':family,'reference_id':best_id,'paired_deltas':deltas,
                        'exploration_allowance':allowance,'priority':mean(deltas)+allowance})
    ranking.sort(key=lambda x:-x['priority'])
    chosen_family = ranking[0]
    selected = next(x for x in remaining if x['family']==chosen_family['family'])
    return selected,{'rule':'allocate_from_feedback','family_trials':dict(counts),
                     'evidence_ids':list(dict.fromkeys(i for i in (leader_id,chosen_family['reference_id']) if i)),
                     'ranking':ranking}
