"""Freeze, run, lock, evaluate and independently replay the five-method study."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
import json
from statistics import mean

import numpy as np
import optuna
from optuna.distributions import CategoricalDistribution
from optuna.samplers._tpe.sampler import _split_trials
from sklearn.metrics import f1_score
from sklearn.model_selection import ParameterSampler

from scripts import feedback_full_session as archived
from scripts import studio_engine as studio
from scripts.grounded_runtime.budget import spend
from scripts.grounded_suite import read, require, sha
from scripts.run_budget_calibration import read_rows
from scripts.studio_comparison_protocol import ARMS, OBJECTIVE, OUT, dataset, freeze, frozen, partitions
from scripts.studio_feedback import decision_request, summarize_batch, validate_plan
from scripts.verify_published_targets import split_fingerprint
from src.llm.integrity import decode_config
from src.registry import get_registry
from src.storage import write_json_atomic


def choices_for_batch(actions, tried):
    remaining = [a for a in actions.values() if a['id'] not in tried]
    families = {a['family'] for a in remaining}
    eligible = [aid for aid in tried if actions[aid]['family'] in families]
    return remaining, eligible


def blind_request(eligible, previous):
    context = dict(objective='maximize development macro-F1', eligible=eligible, previous=previous)
    messages = [dict(role='system', content='Chọn cấu hình làm mốc để thử thêm biến thể cùng họ. Bạn chỉ biết ID đã thử. Giải thích ngắn gọn và nêu kỳ vọng.'),
                dict(role='user', content=json.dumps(context, ensure_ascii=False))]
    fields = dict(choice={'type':'string','enum':eligible}, reason={'type':'string'}, expectation={'type':'string'})
    return messages, dict(type='object',properties=fields,required=list(fields),additionalProperties=False)


def proposal(case, folder, stage, choices, facts, feedback, previous, blind, audit):
    if blind:
        messages, schema = blind_request(choices, previous)
    else:
        kind = 'threshold' if stage == 'threshold' else 'search'
        purpose = ('Chọn ngưỡng phân loại cho cấu hình đã chọn' if kind == 'threshold' else
                   'Chọn cấu hình làm mốc để thử biến thể trong nhóm kế tiếp')
        messages, schema = decision_request(OBJECTIVE, kind, choices, facts, feedback, previous, purpose)

    def verify(raw):
        plan = json.loads(raw)
        if blind:
            fields = schema['properties']
            if (not isinstance(plan, dict) or plan.keys() != fields.keys() or plan['choice'] not in choices
                    or any(not isinstance(v,str) or not v.strip() for v in plan.values())):
                raise ValueError('Invalid score-hidden decision')
        else:
            validate_plan(plan, schema, feedback)
        return plan['choice'], plan

    config = dict(model=studio.POLICY['model'], profile=studio.POLICY['input_profile'],
                  output_tokens=700, attempts_per_stage=1)
    result = archived.decide(config, dict(id=case['id'], cap_usd=case['cap']), folder, stage,
                             messages, schema, verify, None, audit)
    return result['accepted']


def tpe_trials(actions, seed, warm, measure):
    # Optuna 4.9's multivariate TPE density and acquisition function. Score every
    # untried (family, variant) in this finite menu instead of drawing duplicates.
    sampler = optuna.samplers.TPESampler(seed=seed, multivariate=True)
    study = optuna.create_study(direction='maximize', sampler=sampler)
    families = list(dict.fromkeys(a['family'] for a in actions.values()))
    def params(aid):
        index = 0 if aid == 'initial_lr' else int(aid.rsplit('_', 1)[1])
        return dict(family=actions[aid]['family'], variant=index)
    params_by_id = {aid:params(aid) for aid in actions}
    require(len({tuple(p.values()) for p in params_by_id.values()}) == len(actions), 'Non-unique TPE coordinates')
    space = dict(family=CategoricalDistribution(families), variant=CategoricalDistribution([0,1,2,3,4]))
    rng = np.random.default_rng(seed)
    remaining = list(actions)
    for turn in range(24):
        if turn < len(warm):
            aid = warm[turn]
        elif turn < 10:
            aid = remaining[int(rng.integers(len(remaining)))]
        else:
            trials = study.get_trials(deepcopy=False)
            good, rest = _split_trials(study, trials, sampler._gamma(len(trials)), False)
            below = sampler._build_parzen_estimator(study, space, good, handle_below=True)
            above = sampler._build_parzen_estimator(study, space, rest, handle_below=False)
            points = {key:np.array([dist.to_internal_repr(params_by_id[a][key]) for a in remaining])
                      for key,dist in space.items()}
            values = sampler._compute_acquisition_func(points, below, above)
            ties = np.flatnonzero(values == np.max(values))
            aid = remaining[int(rng.choice(ties))]
        remaining.remove(aid)
        value = measure(aid)['values']['macro_f1']
        study.add_trial(optuna.trial.create_trial(params=params_by_id[aid], distributions=space, value=value))


def evaluate_arm(case, arm, folder, load_curve, audit):
    actions = {a['id']:a for a in case['actions']}
    trials = []
    measured = {}
    def measure(aid):
        require(aid not in measured, 'Repeated ML configuration')
        point = studio.choose_point(load_curve(aid), OBJECTIVE)
        measured[aid] = point
        trials.append(dict(id=aid, config=actions[aid]['config'], **point))
        return point

    warm = list(actions)[:8]
    decisions = []
    stop = 'complete'
    feedback = None
    previous = None
    if arm == 'tpe':
        tpe_trials(actions, case['seed'], warm, measure)
    else:
        for aid in warm:
            measure(aid)
        if arm == 'random':
            pool = list(actions)[8:]
            for draw in ParameterSampler({'id':pool}, n_iter=16, random_state=case['seed']):
                measure(draw['id'])
        else:
            for turn in (8,16):
                remaining, eligible = choices_for_batch(actions, measured)
                ranked = sorted(eligible, key=lambda a:measured[a]['values']['macro_f1'], reverse=True)
                if arm == 'rule':
                    anchor = ranked[0]
                    plan = {'choice':anchor}
                else:
                    blind = arm == 'blind'
                    feedback = None if blind else summarize_batch(trials, OBJECTIVE, previous)
                    facts = {} if blind else {k:{'cutoff':p['cutoff'], **p['values']} for k,p in measured.items()}
                    plan = proposal(case, folder, f'search_after_{turn}', eligible, facts, feedback,
                                    previous['plan'] if previous else None, blind, audit)
                    if plan is None:
                        stop = f'stopped_after_{turn}'
                        break
                    anchor = plan['choice']
                ordered = eligible if arm == 'blind' else ranked
                batch = studio.next_family_batch(actions, remaining, anchor, ordered)
                previous = dict(after=turn, plan=plan, planned_ids=[a['id'] for a in batch])
                if arm == 'feedback':
                    previous['feedback'] = feedback
                    same_anchor_hidden = studio.next_family_batch(actions, remaining, anchor, eligible)
                    previous['same_anchor_hidden_batch'] = [a['id'] for a in same_anchor_hidden]
                decisions.append(previous)
                for action in batch:
                    measure(action['id'])
                if arm == 'feedback':
                    previous['outcome'] = summarize_batch(trials, OBJECTIVE, previous)['previous_check']
    winner = max(measured, key=lambda aid:measured[aid]['values']['macro_f1'])
    point = measured[winner]
    product_cutoff = point['cutoff']
    if arm == 'feedback' and stop == 'complete':
        feedback = summarize_batch(trials, OBJECTIVE, previous)
        options = studio.threshold_options(load_curve(winner), point, OBJECTIVE)
        plan = proposal(case,folder,'threshold',list(options),{k:p['values'] for k,p in options.items()},
                        feedback, previous['plan'], False, audit)
        if plan is None:
            stop = 'threshold_rejected'
        else:
            product_cutoff = options[plan['choice']]['cutoff']
    receipts = [row for stage in archived.STAGES for row in read_rows(folder/f'{stage}.jsonl')]
    require(float(spend(receipts)) <= case['cap'], 'Per-session cap breached')
    require(len(trials)==24 or stop.startswith('stopped_after'), 'Study budget differs')
    return dict(method=arm, trial_ids=list(measured), scores={k:v['values']['macro_f1'] for k,v in measured.items()},
                winner=winner, cutoff=point['cutoff'], product_cutoff=product_cutoff, stop=stop,
                decisions=decisions, requests=len(receipts),
                usage_usd=float(spend(receipts,False)), budget_usd=float(spend(receipts)))


def run_case(case, audit=False):
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    folder = OUT/'cases'/case['id']
    folder.mkdir(parents=True,exist_ok=True)
    X,y,folds,split = partitions(case['dataset'], case['seed'])
    require(split_fingerprint(split)==case['split_sha'] and split_fingerprint(folds)==case['folds_sha'], 'Split changed')
    actions = {a['id']:a for a in case['actions']}
    cache = {}
    def curve(aid):
        if aid not in cache:
            path = folder/'cv'/f'{aid}.json'
            if not path.exists():
                require(not audit, 'Missing CV evidence')
                write_json_atomic(path, dict(points=studio.curve(actions[aid], X, y, folds)))
            cache[aid] = read(path)['points']
        return cache[aid]
    for arm in ARMS:
        arm_folder = folder/arm
        arm_folder.mkdir(exist_ok=True)
        path = arm_folder/'selection.json'
        result = evaluate_arm(case, arm, arm_folder, curve, audit or path.exists())
        if path.exists():
            require(read(path)==result, 'Selection replay differs')
        else:
            require(not audit, 'Missing selection')
            write_json_atomic(path,result)
    print(case['id'], 'verified' if audit else 'ready', flush=True)


def seal(protocol):
    paths = []
    for case in protocol['cases']:
        folder = OUT/'cases'/case['id']
        for arm in ARMS:
            require((folder/arm/'selection.json').exists(), 'Incomplete matrix')
        paths.extend(folder.rglob('*.json'))
        paths.extend(folder.rglob('*.jsonl'))
    contents = dict(protocol_sha=sha(OUT/'protocol.json'), files={str(p.relative_to(OUT)):sha(p) for p in sorted(paths)})
    path = OUT/'selection_lock.json'
    if path.exists():
        require(read(path)==contents, 'Locked evidence differs')
    else:
        write_json_atomic(path,contents)


def test_case(case):
    X,y,_ = dataset(case['dataset'])
    _,_,_,split = partitions(case['dataset'],case['seed'])
    require(split_fingerprint(split)==case['split_sha'], 'Test partition differs')
    dev, test = split['dev_indices'], split['test_indices']
    actions = {a['id']:a for a in case['actions']}
    folder = OUT/'cases'/case['id']
    scores = {}
    def evaluate(aid, cutoff):
        if aid not in scores:
            config = decode_config(actions[aid]['config'],studio.get_registry())
            scores[aid] = studio.fit(config,X,y,dev,test,scores=True)
            require(np.isfinite(scores[aid]).all(), 'Invalid held-out predictions')
        predictions = scores[aid]
        value = studio.metrics(y.iloc[test], predictions, cutoff)['macro_f1']
        require(abs(value-f1_score(y.iloc[test],predictions>=cutoff,average='macro'))<1e-12, 'Metric mismatch')
        return value
    rows = {}
    for arm in ARMS:
        r = read(folder/arm/'selection.json')
        aid = r['winner']
        rows[arm] = dict(winner=aid, cv=r['scores'][aid], cutoff=r['cutoff'], test=evaluate(aid,r['cutoff']),
                         at_half=evaluate(aid,.5), trials=len(r['trial_ids']), budget_usd=r['budget_usd'],
                         usage_usd=r['usage_usd'], requests=r['requests'], status=r['stop'])
        if arm == 'feedback':
            rows[arm].update(product_cutoff=r['product_cutoff'], product_test=evaluate(aid,r['product_cutoff']),
                             valid_search=len(r['decisions']), same_anchor_changes=sum(
                                 set(d['planned_ids'])!=set(d['same_anchor_hidden_batch']) for d in r['decisions']))
    lr = evaluate('initial_lr',.5)
    evidence = dict(test_rows=test.tolist(), labels=y.iloc[test].tolist(), scores={k:v.tolist() for k,v in scores.items()})
    path = OUT/'test'/f"{case['id']}.json"
    if path.exists():
        require(read(path)==evidence, 'Held-out predictions differ')
    else:
        write_json_atomic(path,evidence)
    return dict(case=case['id'],dataset=case['dataset'],seed=case['seed'],lr=lr,methods=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['freeze','search','seal','test','audit'])
    parser.add_argument('--case')
    args = parser.parse_args()
    with (OUT/'.work.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.phase=='freeze':
            freeze()
            return
        protocol = frozen()
        cases = protocol['cases']
        if args.case:
            require(args.phase=='search', 'Case selection only for development')
            cases = [c for c in cases if c['id']==args.case]
            require(len(cases)==1,'Unknown case')
        if args.phase in ('search','seal','audit'):
            if args.phase=='search':
                require(not (OUT/'selection_lock.json').exists(), 'Selection already locked')
            with ProcessPoolExecutor(max_workers=min(3,len(cases))) as executor:
                results = [executor.submit(run_case,c,args.phase!='search') for c in cases]
                for job in results:
                    job.result()
        if args.phase in ('seal','audit'):
            seal(protocol)
        if args.phase in ('test','audit'):
            require((OUT/'selection_lock.json').exists(), 'All 45 selections must be locked before test')
            lock = read(OUT/'selection_lock.json')
            require(lock['protocol_sha']==sha(OUT/'protocol.json'), 'Protocol changed after selection')
            verify_hashes(OUT,lock['files'])
            rows = [test_case(c) for c in cases]
            output = dict(lock_sha=sha(OUT/'selection_lock.json'), cases=rows,
                          mean_test={arm:mean(r['methods'][arm]['test'] for r in rows) for arm in ARMS})
            path = OUT/'results.json'
            if path.exists():
                require(read(path)==output,'Published results differ')
            else:
                write_json_atomic(path,output)
            print(output['mean_test'],flush=True)


if __name__=='__main__':
    main()
