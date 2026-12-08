"""Verify archived decisions and aggregate the manual rubric for study 070, offline."""
import json
from collections import Counter
from pathlib import Path
from statistics import mean

from scripts.feedback_rubric_v2 import KEYS, VERSION, sha, validate_review

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'artifacts/feedback_full_session'
RATINGS = ROOT / 'artifacts/feedback_full_session_review/ratings.json'


def read(path):
    return json.loads(path.read_text())


def checked(path, digest):
    if sha(path) != digest:
        raise ValueError(f'Evidence changed: {path}')
    return read(path)


def summarize():
    results = read(SOURCE / 'results.json')
    lock = checked(SOURCE / 'test_lock.json', results['test_lock_sha256'])
    contract = checked(SOURCE / 'contract.json', lock['contract_sha256'])
    ratings = read(RATINGS)
    remaining = set(ratings)
    rows = []
    threshold_counts = {arm: [] for arm in contract['arms']}
    for case in contract['cases']:
        case_id = case['id']
        for arm in contract['arms']:
            folder = SOURCE / 'sessions' / case_id / arm
            fixed = lock['selections'][case_id][arm]
            threshold = checked(folder / 'threshold.json', fixed['decision_sha256']['threshold'])
            threshold_counts[arm].append(len(threshold['schema']['properties']['threshold']['enum']))
        folder = SOURCE / 'sessions' / case_id / 'feedback'
        fixed = lock['selections'][case_id]['feedback']
        search = checked(folder / 'search_lock.json', fixed['search_lock_sha256'])
        for batch, turn in enumerate((8, 16), start=1):
            stage = f'search_after_{turn}'
            file = folder / f'{stage}.json'
            proposal = checked(file, fixed['decision_sha256'][stage])
            context = json.loads(proposal['messages'][-1]['content'])
            allowed = proposal['schema']['properties']['action_id']['enum']
            decision = proposal['accepted']
            row = dict(case=case_id, turn=turn, choices=len(allowed), accepted=bool(decision))
            rows.append(row)
            if not decision:
                continue
            anchor = decision['action_id']
            options = context['measured_anchor_options']
            if anchor not in allowed or search['rounds'][batch]['anchor'] != anchor:
                raise ValueError(f'Executed anchor differs from accepted proposal: {file}')
            pos = next(i for i, opt in enumerate(options) if opt['id'] == anchor)
            best = max(options, key=lambda opt: mean(opt['screen_macro_f1']))
            family = options[pos]['family']
            families = {action['id']: action['family'] for action in case['catalogue']}
            variants = [aid for aid in search['rounds'][batch]['executed'] if families[aid] == family]
            key = f'{case_id}/{turn}'
            remaining.remove(key)
            rating = ratings[key]
            previous = context['previous_plan']
            packet = dict(sample_id=key, context=context, decision=decision, arm='feedback',
                          applicability=dict(feedback='applicable', plan_continuity=(
                              'reviewable' if previous else 'not_observable_no_previous_plan')))
            review = dict(sample_id=key, rubric_version=VERSION, status='reviewed', reviewer='Codex',
                          reviewer_type='ai_assisted', outcomes_visible_to_reviewer=True, scores={}, evidence={},
                          plan_continuity=rating['continuity'], plan_continuity_evidence=rating['F'][1])
            for key_name, abbr in zip(KEYS, ('E','H','A','F','S'), strict=True):
                score, comment = rating[abbr]
                field = 'expectation' if abbr in ('H','A') else 'reason'
                pointer = f'measured_anchor_options.{pos}'
                if abbr == 'F' and previous:
                    pointer = 'previous_plan'
                review['evidence'][key_name] = dict(decision_quote=decision[field], context_pointer=pointer,
                                                    reason=comment)
                review['scores'][key_name] = score
            validate_review(packet, review)
            row.update(anchor=anchor, best_observed=best['id'], anchor_cv=mean(options[pos]['screen_macro_f1']),
                       basis_ids=decision['basis_ids'], variants=variants,
                       best_next_family_cv=max((mean(search['scores'][aid]) for aid in variants), default=None),
                       scores=review['scores'], continuity=rating['continuity'],
                       source=str(file.relative_to(ROOT)))
    if remaining:
        raise ValueError(f'Ratings without an accepted proposal: {remaining}')
    valid = [r for r in rows if r['accepted']]
    return dict(rows=rows, threshold_choice_counts=threshold_counts, means={
        k: mean(r['scores'][k] for r in valid) for k in KEYS
    }, distribution={k:dict(Counter(r['scores'][k] for r in valid)) for k in KEYS},
        continuity=dict(Counter(r['continuity'] for r in valid)))


if __name__ == '__main__':
    print(json.dumps(summarize(), indent=2, ensure_ascii=False))
