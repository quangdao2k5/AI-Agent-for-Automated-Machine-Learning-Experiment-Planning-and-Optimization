"""Offline cap-only sensitivity of HISTORICAL selection; not a v7 benchmark.

Reproduce published v2 prefixes first, then change only monetary caps. Never
substitute nine-fold targets into three-fold histories or call the API.
"""
from pathlib import Path
from collections import Counter
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import rebenchmark_selection_v2 as old
from scripts.grounded_suite import read, sha, require
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.guard import quote
from scripts.grounded_groups import data_profile
from src.schemas import ExperimentResult
from src.registry import get_registry
from src.storage import write_json_atomic

BASE = ROOT / 'artifacts/model_selection_reuse_v4'


def reference_inventory(policy):
    path = ROOT/'artifacts/budget_repair_v4/study/contract.json'
    contract = read(path)
    selected = [r for r in contract['cases'] if r['role'] == 'calibration']
    counts = Counter(t['group'] for r in selected for t in r['targets'])
    counts.update('maximize__'+r['profile'] for r in selected)
    files = ['scripts/planning_v7/decision.py', 'scripts/planning_v7/runner.py',
             'scripts/planning_v7_repair/decision.py', 'scripts/planning_v7_repair/runner.py']
    for name in files:
        require(sha(ROOT/name) == contract['files'][name], 'Current v7 source changed')
    witness_path = ROOT/'artifacts/budget_witness_v3/contract.json'
    require(sha(witness_path) == contract['files'][str(witness_path.relative_to(ROOT))], 'Witness contract changed')
    require(sha(ROOT/'configs/experiment_space.json') == read(witness_path)['files']['configs/experiment_space.json'], 'Registry changed')
    for name, digest in policy['source_sha256'].items():
        require(sha(ROOT/name) == digest, 'Published policy evidence changed: '+name)
    out = {'scope': 'inventory for development screening; NOT independent final validation',
           'reference_model': contract['model']['id'], 'calibration_sessions': len(selected),
           'dataset_ids': sorted({r['data_id'] for r in selected}),
           'seed_ids': sorted({r['seed'] for r in selected}), 'group_objectives': dict(counts),
           'cases': selected, 'new_api_calls': 0,
           'conditions': ['Freeze same v7 prompt/schema/validator/repair, nine folds and 24 slots for all candidates',
                          'Replay per-request admission including rejected/unknown calls; external target stopping',
                          'Same cases, seeds and measured witnesses; never select cases by model outcomes',
                          'Caps were fitted with GPT-5 mini on these data: development selection only',
                          'Reuse ML cache only after data/folds/config/library/protocol receipt checks'],
           'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in
                             [path, witness_path, ROOT/'configs/experiment_space.json',
                              ROOT/'configs/grounded_cost_policy_v4.json', *[ROOT/f for f in files]]}}
    write_json_atomic(BASE/'reference_inventory.json', out)


def replay(calls, events, results, config, profile, case, cap):
    used = known = 0.0
    kept = []
    executed = []
    best = case['request']['baseline_cv']
    stop = None
    for c in calls:
        e = events[c['response_id']]
        q = quote(e['messages'], e['response_schema'], config, profile)
        if used + q['reserved_usd'] > cap + 1e-12:
            stop = {'response_id': c['response_id'], 'prior_usd': used,
                    'request_reservation_usd': q['reserved_usd']}
            break
        kept.append(c['response_id'])
        used += c['upper_cost_usd']
        known += c['cost_usd']
        if e['status'] == 'executed':
            executed.append(e['experiment_id'])
            r = results[e['experiment_id']]
            if r.status == 'success':
                best = max(best, r.mean_cv_macro_f1)
    request = case['request']
    baseline = request['baseline_cv']
    return {'cap_usd': cap, 'calls': len(kept), 'accepted': len(executed),
            'upper_usd': used, 'known_usd': known, 'best_cv': best,
            'target_met': request['objective'] == 'reach_target' and best >= request['target_cv'],
            'relative_gain': max(0, min(1, (best - baseline) / (1 - baseline))),
            'prefix_response_ids': kept, 'stop_before': stop}


def main():
    plan, _, specs = old.inputs()  # validates frozen original source archive
    profiles = read(old.BASE / 'profiles.json')
    previous = read(old.BASE / 'analysis.json')
    policy = read(ROOT / 'configs/grounded_cost_policy_v4.json')
    partition = read(ROOT / policy['partition_path'])
    sources = {}
    def bind(path):
        sources[str(path.relative_to(ROOT))] = sha(path)
    for path in (old.BASE/'analysis.json', old.BASE/'profiles.json', old.BASE/'ledger.jsonl',
                 ROOT/'configs/grounded_cost_policy_v4.json', ROOT/policy['partition_path'],
                 ROOT/'configs/model_selection_v1.json', ROOT/'scripts/selection_v2/guard.py', Path(__file__).resolve()):
        bind(path)
    rows = []
    audited_calls = audited_actions = 0
    seen = set()
    for prior in previous['cases']:
        model, cid = prior['model'], prior['case_id']
        original_folder, calls = old.sources(model, cid, plan)
        ledger_path = ROOT/plan['reference_dir']/'ledger.jsonl' if model == 'reference' else old.OLD/'ledger.jsonl'
        bind(ledger_path)
        folder = ROOT/prior['folder']
        if folder != original_folder:
            calls += [r for r in read_rows(old.BASE/'ledger.jsonl') if r['session'] == model+':'+cid]
        entries = read_rows(folder/'decisions.jsonl')
        results = {r['experiment_id']: ExperimentResult.from_dict(r) for r in read_rows(folder/'results.jsonl')}
        contract = read(folder/'session.json')['contract']
        case = contract['case']
        require(sha(folder/'results.jsonl') == read(folder/'committed.json')['sha256'], 'Uncommitted ML results')
        for name in ('decisions.jsonl', 'results.jsonl', 'committed.json', 'session.json', 'summary.json'):
            bind(folder/name)
        profile_group = data_profile(case['metadata'])
        req = case['request']
        expected = 'maximize' if req['objective'] == 'maximize' else ('target_lower_gap' if
            (req['target_cv']-req['baseline_cv'])/(1-req['baseline_cv']) <= partition['boundaries'][profile_group]
            else 'target_higher_gap')
        require(case['group'] == expected+'__'+profile_group, 'Historical group mismatch')
        require(all(len(r.cv_scores['macro_f1']) == 3 for r in results.values() if r.status == 'success'), 'Unexpected fold count')
        events = {e['response_id']: e for e in entries if e.get('response_id')}
        cfg = {**plan['execution'], 'model': specs[model]}
        for c in calls:
            require(c['status'] == 'response' and not c.get('budget_anomaly'), 'Unknown usage or anomaly')
            require(c['response_id'] not in seen, 'Duplicate response')
            seen.add(c['response_id'])
            e = events[c['response_id']]
            require(e['budget_remaining'] == 24-len(e['history_ids']), 'Budget context changed')
            q = quote(e['messages'], e['response_schema'], cfg, profiles[model])
            require(c['prompt_tokens'] == e['prompt_tokens'] <= q['input_tokens_reserved'], 'Input estimate exceeded')
            require(c['completion_tokens'] <= cfg['max_output_tokens'], 'Output limit exceeded')
            spec = specs[model]
            u = (c['prompt_tokens']*spec['input'] + c['completion_tokens']*spec['output'])/1e6
            k = u-c['cached_tokens']*(spec['input']-spec['cached'])/1e6
            require(abs(u-c['upper_cost_usd']) < 1e-12 and abs(k-c['cost_usd']) < 1e-12, 'Cost mismatch')
            if e['status'] == 'executed':
                old.runtime.validate_bound_decision(e, results[e['experiment_id']].config, get_registry())
                memory = old.decision.build_memory([results[i] for i in e['history_ids']], entries[:entries.index(e)], e['budget_remaining'], get_registry())
                require(memory == json.loads(e['messages'][1]['content'].split('\n', 1)[1])['memory'], 'Memory mismatch')
                require(old.decision.validate_evidence(e['decision'], memory) == e['evidence_validation'], 'Evidence mismatch')
                audited_actions += 1
            audited_calls += 1
        reproduced = replay(calls, events, results, cfg, profiles[model], case, prior['cap_usd'])
        for key in ('calls', 'accepted', 'target_met', 'prefix_response_ids'):
            require(reproduced[key] == prior[key], 'Cannot reproduce historical v2 '+key)
        for key in ('upper_usd', 'known_usd', 'best_cv', 'relative_gain'):
            require(abs(reproduced[key]-prior[key]) < 1e-12, 'Cannot reproduce historical v2 '+key)
        now = replay(calls, events, results, cfg, profiles[model], case, policy['groups'][case['group']]['cap_usd'])
        rows.append({'model': model, 'case_id': cid, 'group': case['group'], 'objective': req['objective'],
                     'source_folder': prior['folder'], 'original_runtime': contract['settings']['prompt_version'],
                     'available_calls': len(calls), 'original_terminal': read(folder/'summary.json')['status'],
                     'v2_calls': prior['calls'], 'v2_target_met': prior['target_met'],
                     'v2_prefix_cost_exceeds_v4_cap': prior['upper_usd'] > now['cap_usd']+1e-12,
                     'prefix_change': 'same' if now['calls'] == prior['calls'] else 'shorter' if now['calls'] < prior['calls'] else 'longer',
                     'historical_trace_exhausted_before_new_guard': not now['stop_before'] and read(folder/'summary.json')['status'] == 'budget_exhausted',
                     **now})
    ranking = []
    for model in specs:
        rs = [r for r in rows if r['model'] == model]
        t = sum(r['target_met'] for r in rs)
        responses = sum(r['calls'] for r in rs)
        accepted = sum(r['accepted'] for r in rs)
        points = {'T': 50*t/4, 'G': 30*sum(r['relative_gain'] for r in rs if r['objective'] == 'maximize')/2,
                  'V': 20*accepted/responses if responses else 0}
        ranking.append({'model': model, 'target_hits': t, 'responses': responses, 'accepted': accepted,
                        'points': points, 'total': sum(points.values())})
    ranking.sort(key=lambda r: -r['total'])
    output = {'date': '2026-11-28', 'scope': 'cap-only sensitivity on old 3-fold agent; NOT model selection under v7/9-fold',
              'api_calls_new': 0, 'ml_fits_new': 0, 'v2_reproduced_pairs': len(rows),
              'calls_audited': audited_calls, 'executed_actions_audited': audited_actions,
              'changes': {k: sum(r['prefix_change'] == k for r in rows) for k in ('same', 'shorter', 'longer')},
              'old_cost_exceeds_new_cap': sum(r['v2_prefix_cost_exceeds_v4_cap'] for r in rows),
              'cases': rows, 'diagnostic_only_ranking': ranking, 'source_sha256': sources}
    write_json_atomic(BASE/'analysis.json', output)
    reference_inventory(policy)
    print(json.dumps({k: v for k, v in output.items() if k not in ('cases','source_sha256')}, indent=2))


if __name__ == '__main__':
    main()
