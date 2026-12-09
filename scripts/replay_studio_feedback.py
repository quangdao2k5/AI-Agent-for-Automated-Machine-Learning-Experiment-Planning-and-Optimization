"""Reconstruct two turn-16 decisions from archived CV. Only --live calls the API."""
import argparse
import json
from statistics import mean

from scripts.grounded_runtime.budget import spend
from scripts.review_feedback_full_session import ROOT, SOURCE, checked, read
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.guard import quote
from scripts.studio_engine import POLICY, advise, goal
from scripts.studio_feedback import decision_request, summarize_batch, validate_plan
from src.storage import write_json_atomic


OUTPUT = ROOT / 'artifacts/studio_feedback_repair'
# The old output schema only stored prose. Each bound below is a verbatim
# numeric forecast made *before* trials 9–16; never infer one from later scores.
FORECASTS = {
    'maternal_42': ('should exceed 0.86 mean macro-F1', '>', .86),
    'ai4i_137': ('expect a new variant to achieve mean macro-F1 ≥ 0.725', '>=', .725),
}


def reconstruct(case):
    lock = checked(SOURCE / 'test_lock.json', read(SOURCE / 'results.json')['test_lock_sha256'])
    contract = checked(SOURCE / 'contract.json', lock['contract_sha256'])
    group = next(c['group'] for c in contract['cases'] if c['id'] == case)
    fixed = lock['selections'][case]['feedback']
    folder = SOURCE / 'sessions' / case / 'feedback'
    schedule = checked(folder / 'search_lock.json', fixed['search_lock_sha256'])['rounds'][:2]
    digests = {name:fixed['decision_sha256'][name] for name in ('search_after_8', 'search_after_16')}
    before, after = [checked(folder / f'{name}.json', digest) for name, digest in digests.items()]
    previous = before['accepted']
    context = json.loads(after['messages'][-1]['content'])
    fragment, operator, floor = FORECASTS[case]
    if context['previous_plan'] != previous or fragment not in previous['expectation']:
        raise ValueError('Historical numeric forecast does not match the earlier response')
    ids = [aid for batch in schedule for aid in batch['executed']]
    rows = context['measured_anchor_options']
    lookup = {r['id']: r for r in rows}
    if (len(rows) != 16 or len(ids) != 16 or set(ids) != lookup.keys()
            or len(lookup) != 16 or schedule[1]['anchor'] != previous['action_id']):
        raise ValueError('Unexpected turn-16 archive or anchor')
    trials = [dict(id=aid, config=lookup[aid]['config'], values={'macro_f1': mean(lookup[aid]['screen_macro_f1'])})
              for aid in ids]
    plan = dict(choice=previous['action_id'], reason=previous['reason'], expectation=previous['expectation'],
                expected_min_score=floor, expected_operator=operator)
    objective = goal(dict(metric='macro_f1', mode='maximize'))
    feedback = summarize_batch(trials, objective, dict(after=8, planned_ids=ids[8:], plan=plan))
    choices = after['schema']['properties']['action_id']['enum']
    facts = {r['id']:r['values'] for r in trials}
    messages, schema = decision_request(objective, 'search', choices, facts, feedback, plan,
                                        'Chọn cấu hình làm mốc để thử biến thể trong nhóm kế tiếp')
    evidence = dict(case=case, group=group, session_cap_usd=POLICY['groups'][group]['cap_usd'],
                    archive_directory=str(folder.relative_to(ROOT)), decision_sha256=digests,
                    forecast_excerpt=fragment, original_turn16_choice=after['accepted']['action_id'],
                    original_choice_cv=facts[after['accepted']['action_id']]['macro_f1'], feedback=feedback)
    return messages, schema, evidence


def replay(case, live=False):
    messages, schema, evidence = reconstruct(case)
    cfg = dict(model=POLICY['model'], max_output_tokens=700)
    request = quote(messages, schema, cfg, POLICY['input_profile'])
    result = OUTPUT / case / 'result.json'
    if result.is_file():
        saved = read(result)
        if saved['request_sha256'] != request['request_sha256'] or saved['evidence'] != evidence:
            raise ValueError('Stored replay differs from reconstructed input')
        receipts = read_rows(result.parent / 'ledger.jsonl')
        accounting = saved['accounting']
        if (len(receipts) != 1 or accounting['calls'] != 1 or receipts[0]['status'] != 'response'
                or receipts[0]['request_quote']['request_sha256'] != saved['request_sha256']
                or receipts[0]['model'] != saved['model'] or saved['model'] != cfg['model']['id']
                or float(spend(receipts, False)) != accounting['usage']
                or float(spend(receipts)) != accounting['charged']):
            raise ValueError('Stored replay and API receipt disagree')
        validate_plan(saved['decision'], schema, evidence['feedback'])
        return saved
    if not live:
        return dict(evidence=evidence, request_sha256=request['request_sha256'], request_quote=request['reserved_usd'])
    # One request per case. Exclusive creation also prevents concurrent attempts
    # or silently resending an interrupted request with potentially billable usage.
    cap = min(.005, evidence['session_cap_usd'])
    if request['reserved_usd'] > cap:
        raise ValueError('Replay exceeds its spending limit')
    result.parent.mkdir(parents=True, exist_ok=False)
    state = {'cap': cap}
    decision = advise(result.parent, state, messages, schema, evidence['feedback'])
    saved = dict(model=cfg['model']['id'], request_sha256=request['request_sha256'],
                 evidence=evidence, decision=decision, accounting=state)
    write_json_atomic(result, saved)
    return saved


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    for case_id in FORECASTS:
        row = replay(case_id, live=args.live)
        feedback = row['evidence']['feedback']
        print(case_id, feedback['leader']['id'], feedback['previous_check']['status'],
              row.get('decision', {}).get('choice'), row.get('accounting', {}).get('usage'))
