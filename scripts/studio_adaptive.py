"""Controlled edit search. Keep the 093 evaluator, action space, metric and API guard fixed."""
import json
from statistics import mean

from scripts import studio_engine as engine, studio_hypothesis as h
from scripts.studio_feedback import ranking
from src.llm.integrity import decode_config
from src.proposer import ProposerBudgetExhausted
from src.registry import get_registry
from src.storage import write_json_atomic

VERSION = 'hypothesis-v2'
SYSTEM = """Select one permitted edit to improve the primary development CV metric while satisfying any secondary minimum.
Each menu entry is [parent trial, parameter, old, new]. The last trial is feedback, not necessarily the parent.
history rows: [trial, family, parameter, old, new, primary delta at parent threshold, delta after retuning, new leader].
Use the whole history. Prefer an untried direction to repeating damage. Explore a close challenger when gains stall.
After three consecutive unsuccessful edits to one family the engine rests it for one turn when possible.
Choose a specific error count (FP or FN) you expect to decrease vs the parent at its unchanged threshold.
We check BOTH primary improvement and your error prediction separately. Threshold tuning comes later.
Select one evidence code from the given observations and one move. Give a short Vietnamese hypothesis
about how this edit could help and a tradeoff. No numerical claims, scores, trial names or claims of success.
Keep mechanism under 35 words. The application supplies exact facts and parameter values."""


def shortlist(moves, decisions):
    """Only rest one family if three consecutive edits failed to advance the ranking."""
    recent = decisions[-3:]
    if len(recent) == 3 and len({d['family'] for d in recent}) == 1 and not any(
            d['outcome']['new_leader'] for d in recent):
        family = recent[-1]['family']
        others = {k: m for k, m in moves.items() if m['action']['family'] != family}
        if others:
            return others, family
    return moves, None


def counts(point):
    return {k: mean(r[k] for r in point['repeats']) for k in ('FP', 'FN')}


def evaluate_errors(parent, points, prediction):
    fixed = next(p for p in points if p['cutoff'] == parent['cutoff'])
    before, after = counts(parent), counts(fixed)
    delta = after[prediction] - before[prediction]
    return dict(before=before, after=after, predicted=prediction,
                status='met' if delta < 0 else 'missed' if delta > 0 else 'tied')


def request(trials, decisions, goal, moves, features, resting):
    positions = {t['id']: i for i, t in enumerate(trials, 1)}
    leader = h.best(trials, goal)
    metric = goal['metric']
    parents = {m['parent'] for m in moves.values()}
    anchors = {}
    for t in trials:
        if t['id'] in parents:
            anchors[positions[t['id']]] = dict(
                family=t['config']['model_id'], **h.evidence(t),
                scores=[round(r[metric], 5) for r in t['repeats']])
    observations = {'leader': dict(trial=positions[leader['id']], **h.evidence(leader))}
    if decisions:
        prev = decisions[-1]
        check = prev['outcome']
        observations['last_edit'] = dict(trial=len(trials), parent=positions[prev['parent']],
            cutoff=check['fixed_cutoff'], error_check=check['errors'], primary_result=check['status'],
            primary_delta=round(check['primary_delta'], 6), tuned_delta=round(check['tuned_delta'], 6),
            new_leader=check['new_leader'])
    history = [[d['after']+1, d['family'], d['parameter'], d['old'], d['new'],
                round(d['outcome']['primary_delta'], 6), round(d['outcome']['tuned_delta'], 6),
                d['outcome']['new_leader']] for d in decisions]
    menu = {k: [positions[m['parent']], m['parameter'], m['old'], m['new']] for k, m in moves.items()}
    context = dict(through=len(trials), goal=goal, n_features=features, resting=resting, observations=observations,
                   history=history, anchors=anchors, menu=menu)
    props = dict(move=dict(type='string', enum=list(menu)), basis=dict(type='string', enum=list(observations)),
                 reduce=dict(type='string', enum=['FP', 'FN']), mechanism=dict(type='string'))
    schema = dict(type='object', properties=props, required=list(props), additionalProperties=False)
    return [dict(role='system', content=SYSTEM),
            dict(role='user', content=json.dumps(context, ensure_ascii=False, separators=(',', ':'), allow_nan=False))], schema


def optimize(prepared, folder, state, *, planner=h.ask):
    X, y, split, folds, goal = prepared
    dev = split['dev_indices']
    train, labels = X.iloc[dev].reset_index(drop=True), y.iloc[dev].reset_index(drop=True)
    meta = engine.base.make_dataset_summary('upload', train, labels, list(train.columns), [])
    profile = engine.data_profile(dict(n_features=train.shape[1], minority_fraction=float(labels.value_counts(normalize=True).min()),
                                       missing_fraction=float(train.isna().to_numpy().mean()), has_categorical=False))
    min_train = min(len(tr) for repeat in folds for tr, _ in repeat)
    warm = [a for a in engine.base.catalogue('upload', engine.SEED, meta)
            if a['config']['hyperparameters'].get('n_neighbors', 1) <= min_train][:h.WARMUP]
    trials, decisions = state['trials'], state['decisions']
    state['strategy'] = VERSION

    def save():
        write_json_atomic(folder/'state.json', state)

    def hit(point):
        return (goal['mode']=='target' and ranking(point['values'],goal)[0]
                and point['values'][goal['metric']]>=goal['target'])

    code = 'search_complete' if goal['mode']=='maximize' else 'target_unmet'
    for i in range(h.MAX_TRIALS):
        event = None
        if i < h.WARMUP:
            action = warm[i]
        else:
            moves, resting = shortlist(h.menu(trials, goal, meta, min_train), decisions)
            if not moves:
                code = 'no_candidates'
                break
            messages, schema = request(trials, decisions, goal, moves, train.shape[1], resting)
            state['activity'] = f'GPT chọn giả thuyết cho lượt {i+1}'
            save()
            try:
                plan = planner(folder, state, messages, schema)
                h.check_response(plan, schema)
            except ProposerBudgetExhausted:
                code = 'budget_exhausted'
                break
            except Exception as exc:
                state['proposal_error'] = type(exc).__name__
                code = 'proposal_error'
                break
            move = moves[plan['move']]
            action = move['action']
            parent = next(t for t in trials if t['id'] == move['parent'])
            event = dict(after=i, stage='hypothesis', plan=plan, signal=goal['metric'],
                         parent=parent['id'], family=action['family'], parameter=move['parameter'],
                         old=move['old'], new=move['new'], planned_ids=[action['id']],
                         context=json.loads(messages[-1]['content']))
            decisions.append(event)
        state['activity'] = f"Đo cấu hình {i+1} · {action['id']}"
        save()
        try:
            points = engine.curve(action, train, labels, folds)
        except ValueError:
            if not trials:
                raise
            code = 'evaluation_error'
            break
        point = engine.choose_point(points, goal)
        if not trials:
            default = next(p for p in points if p['cutoff']==.5)
            group = engine.group_key(profile, goal, default['values'][goal['metric']])
            state.update(group=group, cap=engine.POLICY['groups'][group]['cap_usd'], baseline=default['values'])
            if hit(default):
                point = default
        trial = dict(id=action['id'], config=action['config'], **point)
        if event:
            outcome = h.compare(parent, trial, points, goal['metric'], goal)
            outcome['new_leader'] = ranking(point['values'], goal) > ranking(h.best(trials, goal)['values'], goal)
            outcome['errors'] = evaluate_errors(parent, points, plan['reduce'])
            event['outcome'] = outcome
        trials.append(trial)
        save()
        if hit(point):
            code = 'target_met'
            break
    winner = h.best(trials, goal)
    stops = dict(search_complete='Đã đo đủ 24 cấu hình.', target_met='Đạt mục tiêu và các điều kiện trên CV.',
                 target_unmet='Đã đo đủ 24 cấu hình, chưa đạt mục tiêu CV.',
                 no_candidates='Không còn thay đổi hợp lệ.', budget_exhausted='Dừng trước lần gọi vượt trần API.',
                 evaluation_error='Dừng do lỗi đo cấu hình.', proposal_error='Dừng do lỗi đề xuất hoặc kết nối GPT.')
    chosen = {k:winner[k] for k in ('cutoff','values','repeats')}
    state.update(winner=winner['id'], selected=chosen, feasible=bool(ranking(chosen['values'], goal)[0]),
                 stop_code=code, stop=stops[code], activity='Khóa lựa chọn và đánh giá test')
    save()
    test = split['test_indices']
    prediction = engine.fit(decode_config(winner['config'], get_registry()), X,y,dev,test,scores=True)
    status = 'budget_exhausted' if code=='budget_exhausted' else 'error' if code.endswith('_error') else 'done'
    state.update(test=engine.metrics(y.iloc[test],prediction,chosen['cutoff']), test_rows=len(test), status=status,
                 activity='Đã hoàn tất' if status=='done' else state['stop'])
    save()
