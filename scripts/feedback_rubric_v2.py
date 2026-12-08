"""Export outcome-separated v9 review packets and validate human/AI-assisted ratings.

No model-as-judge, API call, or automatic semantic score. Frozen v1 is untouched.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.storage import write_json_atomic

VERSION = 'feedback-rubric-v2'
KEYS = ('grounding', 'hypothesis', 'intent_config', 'feedback', 'search_allocation')
BASE = ROOT / 'artifacts/feedback_v9_probe'
OUT = ROOT / 'artifacts/feedback_rubric_v2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def applicability(context):
    feedback = context.get('experiment_feedback') is not None
    return {'feedback': 'applicable' if feedback else 'not_applicable_blind_arm',
            'plan_continuity': 'reviewable' if feedback and context.get('previous_plans')
                               else 'not_observable_no_previous_plan' if feedback else 'not_applicable_blind_arm'}


def blank_review(packet):
    return {'sample_id': packet['sample_id'], 'rubric_version': VERSION, 'status': 'pending',
            'reviewer': None, 'reviewer_type': None, 'outcomes_visible_to_reviewer': None,
            'scores': {k: None for k in KEYS},
            'evidence': {k: {'decision_quote': '', 'context_pointer': '', 'reason': ''} for k in KEYS},
            'plan_continuity': packet['applicability']['plan_continuity'],
            'plan_continuity_evidence': ''}


def validate_review(packet, review):
    if review['sample_id'] != packet['sample_id'] or review['rubric_version'] != VERSION:
        raise ValueError('Sample/version mismatch')
    if review['status'] != 'reviewed':
        raise ValueError('Pending reviews cannot be scored')
    if not review.get('reviewer') or review.get('reviewer_type') not in ('human', 'ai_assisted'):
        raise ValueError('Declare reviewer')
    if type(review.get('outcomes_visible_to_reviewer')) is not bool:
        raise ValueError('Declare outcome visibility')
    if set(review['scores']) != set(KEYS) or set(review['evidence']) != set(KEYS):
        raise ValueError('Incomplete criteria')
    for key in KEYS:
        score = review['scores'][key]
        excluded = key == 'feedback' and packet['applicability']['feedback'] != 'applicable'
        if excluded:
            if score is not None:
                raise ValueError('Blind arm feedback must be N/A, not zero')
            continue
        if type(score) is not int or score not in (0, 1, 2):
            raise ValueError('Every applicable criterion needs a 0/1/2 score')
        ev = review['evidence'][key]
        if not all(isinstance(ev.get(k), str) and ev[k].strip() for k in ('decision_quote', 'context_pointer', 'reason')):
            raise ValueError('Missing auditable rationale')
        # Quote must occur in a decision string, not in Python-generated audit fields.
        if not any(ev['decision_quote'] in v for v in packet['decision'].values() if isinstance(v, str)):
            raise ValueError('Quote is not in the model decision')
        node = packet['context']
        try:
            for part in ev['context_pointer'].split('.'):
                node = node[int(part)] if isinstance(node, list) else node[part]
        except (KeyError, ValueError, IndexError, TypeError) as exc:
            raise ValueError('Context pointer does not exist') from exc
    continuity = packet['applicability']['plan_continuity']
    if continuity != 'reviewable' and review['plan_continuity'] != continuity:
        raise ValueError('Cannot infer plan continuity without a supplied prior plan')
    if continuity == 'reviewable':
        if review['plan_continuity'] not in ('followed_with_reason', 'revised_with_reason', 'ignored_or_contradicted', 'unclear'):
            raise ValueError('Invalid continuity judgment')
        if not review.get('plan_continuity_evidence', '').strip():
            raise ValueError('Continuity needs evidence')


def summarize(packets, reviews):
    by_id = {p['sample_id']: p for p in packets}
    ids = [r['sample_id'] for r in reviews]
    if len(ids) != len(set(ids)) or set(ids) != set(by_id):
        raise ValueError('All fixed samples required, including pending reviews')
    values = defaultdict(list)
    reviewed = []
    for review in reviews:
        packet = by_id[review['sample_id']]
        if review['status'] == 'pending':
            if any(v is not None for v in review['scores'].values()):
                raise ValueError('Pending review contains scores')
            continue
        validate_review(packet, review)
        reviewed.append(review['sample_id'])
        for key, score in review['scores'].items():
            if score is not None:
                values[packet['arm'], key].append(score)
    pending = sorted(set(by_id) - set(reviewed))
    return {'rubric_version': VERSION, 'sample_count': len(packets), 'reviewed_count': len(reviewed),
            'pending_ids': pending, 'complete': not pending,
            'aggregates': [{'arm': arm, 'criterion': key, 'n': len(v), 'mean_out_of_2': statistics.mean(v)}
                           for (arm, key), v in sorted(values.items())],
            'no_cross_arm_total_with_feedback': True,
            'semantic_correctness_verified_by_this_script': False}


def export():
    result_path = BASE / 'results.json'
    results = json.loads(result_path.read_text())
    packets, outcomes, hashes = [], [], {str(result_path.relative_to(ROOT)): sha(result_path)}
    for task in sorted(results['tasks'], key=lambda t: t['id']):
        path = BASE / 'tasks' / task['id'] / 'decision.json'
        if sha(path) != task['decision_sha256']:
            raise ValueError('Decision hash mismatch')
        record = json.loads(path.read_text())
        # Current v9 is 24 first-response accepted decisions. Fail explicitly if
        # adapting this exporter to a different sample with retries/missing output.
        if record['status'] != 'accepted' or len(record['attempts']) != 1:
            raise ValueError('Exporter requires the frozen first-response v9 sample')
        attempt = record['attempts'][0]
        context = json.loads(attempt['messages'][-1]['content'])
        packet = {'sample_id': task['id'], 'arm': task['arm'], 'scope': 'one_step_fixed_history',
                  'context': context, 'system_prompt': attempt['messages'][0]['content'],
                  'decision': record['decision'], 'executed_config': record['config'],
                  'action_diff': record['audit']['action']['changes'],
                  'applicability': applicability(context), 'source': str(path.relative_to(ROOT)),
                  'source_sha256': sha(path)}
        packets.append(packet)
        outcomes.append({k: task[k] for k in ('id', 'incumbent_cv', 'proposal_cv', 'retained_gain', 'status')})
        hashes[str(path.relative_to(ROOT))] = sha(path)
    OUT.mkdir(parents=True, exist_ok=True)
    # Never overwrite completed ratings when exporting a packet a second time.
    for name, data in [('packets.json', packets), ('outcomes.json', outcomes),
                       ('review_template.json', [blank_review(p) for p in packets])]:
        p = OUT / name
        if p.exists() and json.loads(p.read_text()) != data:
            raise ValueError('Existing export differs; create a new version: ' + name)
        write_json_atomic(p, data)
    manifest = {'version': VERSION, 'selection': 'all 24 frozen v9 decisions; no outcome-based sampling',
                'sources': hashes, 'rubric_sha256': sha(ROOT / 'docs/REASONING_RUBRIC_V2.md'),
                'exporter_sha256': sha(Path(__file__)),
                'packet_sha256': sha(OUT / 'packets.json'),
                'feedback_applicable': sum(p['applicability']['feedback'] == 'applicable' for p in packets),
                'plan_continuity_reviewable': sum(p['applicability']['plan_continuity'] == 'reviewable' for p in packets),
                'scores_generated_automatically': False, 'new_api_calls': 0}
    write_json_atomic(OUT / 'manifest.json', manifest)
    print(json.dumps({k: v for k, v in manifest.items() if k != 'sources'}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reviews', type=Path, help='Validate ratings and write a separate summary; omit to export')
    args = parser.parse_args()
    if args.reviews:
        manifest = json.loads((OUT / 'manifest.json').read_text())
        if sha(OUT / 'packets.json') != manifest['packet_sha256'] or sha(ROOT / 'docs/REASONING_RUBRIC_V2.md') != manifest['rubric_sha256']:
            raise ValueError('Packet/rubric changed after export')
        summary = summarize(json.loads((OUT / 'packets.json').read_text()), json.loads(args.reviews.read_text()))
        summary.update(reviews_path=str(args.reviews), reviews_sha256=sha(args.reviews))
        write_json_atomic(OUT / 'review_summary.json', summary)
        print(json.dumps(summary, indent=2))
    else:
        export()


if __name__ == '__main__':
    main()
