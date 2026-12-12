"""Offline audit of 079, based on the 36 frozen Studio runs in study 085."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import mean

from scripts.studio_feedback import validate_plan

ROOT = Path(__file__).resolve().parents[1] / 'artifacts'
SOURCE = ROOT / 'feedback_stack_validation'
OUTPUT = ROOT / 'studio_review_079'


def check(condition, label):
    if not condition:
        raise ValueError(label)


def frozen(path, digest):
    data = (SOURCE / path).read_bytes()
    check(hashlib.sha256(data).hexdigest() == digest, f'Changed receipt: {path}')
    return json.loads(data)


def review(case, files, rating):
    name = case['id']
    def load(file):
        path = f'{name}/{file}'
        return frozen(path, files[path])
    studio = load('studio/selection.json')
    rule = load('rule/selection.json')
    ids = studio['trial_ids']
    families = {a['id']: a['family'] for a in case['actions']}
    check(studio['stop'] == 'complete' and len(set(ids)) == len(ids) == 24
          and studio['requests'] == 3 and studio['budget_usd'] <= case['cap'], name)
    previous = previous_check = None
    search = []
    for index, stage in enumerate(('search_after_8', 'search_after_16', 'threshold')):
        after = 8 * (index + 1)
        record = load(f'studio/{stage}.json')
        context = json.loads(record['messages'][-1]['content'])
        facts, feedback = context['measurements'], context['feedback']
        plan = validate_plan(record['accepted'], record['schema'], feedback)
        check(len(record['attempts']) == 1 and json.loads(record['attempts'][0]['raw']) == plan, name)
        check(context['previous'] == previous and feedback['previous_check'] == previous_check
              and feedback['through_trial'] == after and plan['evidence'] in facts, name)
        if stage == 'threshold':
            check(float(plan['choice']) == studio['product_cutoff'], name)
            break
        d = studio['decisions'][index]
        check(d['after'] == after and d['plan'] == plan and d['feedback'] == feedback, name)
        check(set(facts) == set(ids[:after]) and all(facts[k]['macro_f1'] == studio['scores'][k] for k in facts), name)
        top = max(studio['scores'][k] for k in facts)
        check(set(feedback['leader_ids']) == {k for k in facts if studio['scores'][k] == top}, name)
        batch = ids[after:after+8]
        family = families[plan['choice']]
        variants = [k for k in batch if families[k] == family]
        best = max(variants, key=studio['scores'].get)
        actual = studio['scores'][best]
        status = 'met' if actual >= plan['expected_min_score'] else 'missed'
        o = d['outcome']
        check(batch == d['planned_ids'] and variants == o['tested_variants'] and o['family'] == family
              and status == o['status'] and o['best_variant']['id'] == best
              and o['best_variant']['values']['macro_f1'] == actual, name)
        search.append(dict(after=after, family=family, choice=plan['choice'], role=plan['choice_role'],
                           evidence=plan['evidence'], floor=plan['expected_min_score'], best_variant=best,
                           actual=actual, status=status))
        previous, previous_check = plan, o
    grades, comment = rating
    check(len(grades) == 5 and set(grades) <= set('012') and comment.strip(), name)
    return dict(case=name, dataset=case['dataset'], decisions=search, changed=search[0]['family']!=search[1]['family'],
                threshold_choices=len(facts), threshold=plan['choice'], matches_rule=all(
                    studio[k] == rule[k] for k in ('trial_ids', 'winner', 'product_cutoff')),
                review_at_16=dict(scores=dict(zip('EHAFS', map(int, grades))), comment=comment,
                                  reason=previous['reason'], expectation=previous['expectation'],
                                  evidence_file=f'{name}/studio/search_after_16.json'))


def report():
    lock = json.loads((SOURCE/'selection_lock.json').read_bytes())
    protocol = frozen('protocol.json', lock['protocol'])
    ratings = json.loads((OUTPUT/'ratings.json').read_bytes())
    cases = protocol['cases']
    check(set(ratings) == {c['id'] for c in cases} and len(cases) == len(ratings) == 36, 'Incomplete reviews')
    rows = [review(c, lock['files'], ratings[c['id']]) for c in cases]
    by_dataset = {}
    for dataset in sorted({r['dataset'] for r in rows}):
        subset = [r for r in rows if r['dataset'] == dataset]
        check(len(subset) == 3, dataset)
        by_dataset[dataset] = {k:mean(r['review_at_16']['scores'][k] for r in subset) for k in 'EHAFS'}
    summary = dict(sessions=len(rows), model=protocol['model']['id'], verified_calls=len(rows)*3,
        met_by_stage=[sum(r['decisions'][j]['status']=='met' for r in rows) for j in range(2)],
        leader=sum(d['role']=='leader' for r in rows for d in r['decisions']),
        forced_threshold=sum(r['threshold_choices']==1 for r in rows),
        same_as_rule=sum(r['matches_rule'] for r in rows),
        transitions=dict(Counter(r['decisions'][0]['status']+('_changed' if r['changed'] else '_kept') for r in rows)),
        F_counts=dict(Counter(str(r['review_at_16']['scores']['F']) for r in rows)),
        means={k:mean(v[k] for v in by_dataset.values()) for k in 'EHAFS'})
    return dict(rubric='079-v3', review_type='AI-assisted retrospective', outcomes_visible_to_reviewer=True,
                summary=summary, means_by_dataset=by_dataset, cases=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = report()
    path = OUTPUT/'review.json'
    if args.write:
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    else:
        check(json.loads(path.read_bytes()) == result, 'Stored review differs from audit')
    print(json.dumps(result['summary'], indent=2))
