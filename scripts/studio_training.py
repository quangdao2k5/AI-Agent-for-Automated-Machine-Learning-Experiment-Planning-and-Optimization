"""Training on uploaded CSVs. The frozen research runners still evaluate a holdout."""
import json

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from scripts import studio_engine as engine, studio_hypothesis as hypothesis
from scripts.studio_feedback import decision_request, ranking, summarize_batch
from src.data_manager import validate_cv_folds
from src.proposer import ProposerBudgetExhausted
from src.storage import write_json_atomic

FULL_CV = 'full_cv'
CV_SEEDS = (engine.SEED, 731, 991)


def prepare(frame, options):
    """Validate an upload and construct repeated out-of-fold partitions of every row."""
    goal = engine.goal(options)
    label, positive = options['label'], options['positive']
    if (label not in frame or frame[label].str.strip().eq('').any()
            or frame[label].nunique() != 2 or positive not in set(frame[label])):
        raise ValueError('Cột nhãn cần đúng hai lớp có tên và bạn cần chọn lớp dương.')
    excluded = options.get('exclude', [])
    if not isinstance(excluded, list) or not set(excluded) <= set(frame) or label in excluded:
        raise ValueError('Danh sách bỏ cột không hợp lệ.')
    raw = frame.drop(columns=[label, *excluded])
    if raw.shape[1] == 0:
        raise ValueError('Cần ít nhất một đặc trưng để huấn luyện.')
    try:
        X = raw.replace(['', '?', 'NA', 'NaN', 'null'], np.nan).apply(pd.to_numeric, errors='raise').astype(float)
    except ValueError as exc:
        raise ValueError('Đặc trưng phải là số. Hãy bỏ cột văn bản và cột ID.') from exc
    if np.isinf(X.to_numpy()).any() or X.isna().all().any():
        raise ValueError('Có cột chỉ chứa giá trị thiếu hoặc chứa số vô cực.')
    y = frame[label].eq(positive).astype(int)
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    folds = []
    try:
        for seed in CV_SEEDS:
            cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed)
            parts = list(cv.split(X, y, groups))
            validate_cv_folds(parts, len(y), y.to_numpy(), groups)
            folds.append(parts)
    except ValueError as exc:
        raise ValueError('Không thể chia dữ liệu thành ba phần độc lập có đủ hai lớp. '
                         'Hãy bổ sung mẫu có đặc trưng khác nhau cho mỗi lớp.') from exc
    return X, y, dict(evaluation=FULL_CV), folds, goal


def _choose_edit(state, folder, planner, moves, n_features):
    trials = state['trials']
    messages, schema = hypothesis.request(trials, state['decisions'], state['goal'], moves, n_features)
    plan = planner(folder, state, messages, schema)
    hypothesis.check_response(plan, schema)
    move = moves[plan['move']]
    action = move['action']
    event = dict(after=len(trials), stage='hypothesis', plan=plan, signal=plan['signal'],
                 parent=move['parent'], family=action['family'], parameter=move['parameter'],
                 old=move['old'], new=move['new'], planned_ids=[action['id']],
                 context=json.loads(messages[-1]['content']))
    state['decisions'].append(event)
    return action, event


def _batch_decision(state, folder, feedback, stage, choices, facts):
    decisions = state['decisions']
    previous = decisions[-1]['plan'] if decisions else None
    purpose = ('Chọn cấu hình làm mốc để thử biến thể trong nhóm kế tiếp' if stage == 'search'
               else 'Chọn ngưỡng phân loại cho cấu hình đã chọn')
    prompt, schema = decision_request(state['goal'], stage, choices, facts, feedback, previous, purpose)
    plan = engine.advise(folder, state, prompt, schema, feedback)
    decisions.append(dict(after=len(state['trials']), stage=stage, purpose=purpose, plan=plan,
                          feedback=feedback, choices=choices, measurements=facts, evidence=facts[plan['evidence']]))
    return plan['choice']


def _next_batch(state, folder, feedback, catalogue):
    goal = state['goal']
    measured = {t['id']: t for t in state['trials']}
    remaining = [a for a in catalogue.values() if a['id'] not in measured]
    families = {a['family'] for a in remaining}
    eligible = [k for k in measured if catalogue[k]['family'] in families]
    if not eligible:
        return []
    facts = {k: dict(cutoff=t['cutoff'], **t['values']) for k, t in measured.items()}
    anchor = _batch_decision(state, folder, feedback, 'search', eligible, facts)
    order = sorted(eligible, key=lambda k: ranking(measured[k]['values'], goal), reverse=True)
    batch = engine.next_family_batch(catalogue, remaining, anchor, order)
    state['decisions'][-1]['planned_ids'] = [a['id'] for a in batch]
    return batch


def optimize(prepared, folder, state, *, planner):
    """Both web strategies use the same CV results. Only the export step fits all rows."""
    X, y, split, folds, goal = prepared
    if split.get('evaluation') != FULL_CV or goal != state['goal']:
        raise ValueError('Dữ liệu hoặc mục tiêu không khớp với phiên huấn luyện.')
    if state['strategy'] not in ('079', hypothesis.VERSION):
        raise ValueError('Cách lập kế hoạch không hợp lệ.')
    sequential = state['strategy'] == hypothesis.VERSION
    meta = engine.base.make_dataset_summary('upload', X, y, list(X.columns), [])
    profile = engine.data_profile(dict(n_features=X.shape[1], minority_fraction=float(y.value_counts(normalize=True).min()),
                                       missing_fraction=float(X.isna().to_numpy().mean()), has_categorical=False))
    min_train = min(len(tr) for repeat in folds for tr, _ in repeat)
    catalogue = {a['id']: a for a in engine.base.catalogue('upload', engine.SEED, meta)
                 if a['config']['hyperparameters'].get('n_neighbors', 1) <= min_train}
    pending = list(catalogue.values())[:hypothesis.WARMUP]
    trials, decisions = state['trials'], state['decisions']
    state.update(evaluation=FULL_CV, cv_rows=len(y), cv_repeats=len(folds), cv_folds=len(folds[0]))
    curves = {}
    feedback = None

    def save(activity):
        state['activity'] = activity
        write_json_atomic(folder/'state.json', state)

    def hit(point):
        return (goal['mode'] == 'target' and ranking(point['values'], goal)[0]
                and point['values'][goal['metric']] >= goal['target'])

    code = None
    while len(trials) < hypothesis.MAX_TRIALS:
        event = None
        if not pending:
            save(f'GPT chọn hướng sau lượt {len(trials)}')
            try:
                if sequential:
                    moves = hypothesis.menu(trials, goal, meta, min_train)
                    if moves:
                        action, event = _choose_edit(state, folder, planner, moves, X.shape[1])
                        pending = [action]
                else:
                    pending = _next_batch(state, folder, feedback, catalogue)
            except ProposerBudgetExhausted:
                code = 'budget_exhausted'
                break
            except Exception as exc:
                state['proposal_error'] = type(exc).__name__
                code = 'proposal_error'
                break
            if not pending:
                code = 'no_candidates'
                break
        action = pending.pop(0)
        save(f'Đo cấu hình {len(trials)+1} · {action["id"]}')
        try:
            points = engine.curve(action, X, y, folds)
        except ValueError:
            if not trials:
                raise
            code = 'evaluation_error'
            break
        point = engine.choose_point(points, goal)
        if not trials:
            baseline = next(p for p in points if p['cutoff'] == .5)
            group = engine.group_key(profile, goal, baseline['values'][goal['metric']])
            state.update(baseline=baseline['values'], group=group, cap=engine.POLICY['groups'][group]['cap_usd'])
        trial = dict(id=action['id'], config=action['config'], **point)
        if event:
            parent = next(t for t in trials if t['id'] == event['parent'])
            check = hypothesis.compare(parent, trial, points, event['signal'], goal)
            check['new_leader'] = ranking(point['values'], goal) > ranking(hypothesis.best(trials, goal)['values'], goal)
            event['outcome'] = check
        trials.append(trial)
        if not sequential:
            curves[action['id']] = points
            if not pending or hit(point):
                previous = decisions[-1] if decisions else None
                feedback = summarize_batch(trials, goal, previous)
                if previous:
                    previous['outcome'] = feedback['previous_check']
        if hit(point):
            code = 'target_met'
            break

    winner = hypothesis.best(trials, goal)
    chosen = {k: winner[k] for k in ('cutoff', 'values', 'repeats')}
    if not sequential and code is None:
        # Keep 079's final decision within the best CV rank for production.
        options = {str(p['cutoff']): p for p in curves[winner['id']]
                   if ranking(p['values'], goal) == ranking(chosen['values'], goal)}
        save('Chọn ngưỡng phân loại cho cấu hình đã chọn')
        try:
            key = _batch_decision(state, folder, feedback, 'threshold', list(options),
                                  {k: p['values'] for k, p in options.items()})
            chosen = options[key]
        except ProposerBudgetExhausted:
            code = 'budget_exhausted'
        except Exception as exc:
            state['proposal_error'] = type(exc).__name__
            code = 'proposal_error'
    code = code or ('search_complete' if goal['mode'] == 'maximize' else 'target_unmet')
    stops = dict(search_complete='Đã đo đủ 24 cấu hình.', target_met='Đạt mục tiêu và các điều kiện trên CV.',
                 target_unmet='Đã đo đủ 24 cấu hình, chưa đạt mục tiêu CV.',
                 no_candidates='Không còn thay đổi hợp lệ.', budget_exhausted='Dừng trước lần gọi vượt trần API.',
                 evaluation_error='Dừng do lỗi đo cấu hình.', proposal_error='Dừng do lỗi đề xuất hoặc kết nối GPT.')
    status = 'budget_exhausted' if code == 'budget_exhausted' else 'error' if code.endswith('_error') else 'done'
    state.update(winner=winner['id'], selected=chosen, feasible=bool(ranking(chosen['values'], goal)[0]),
                 stop_code=code, stop=stops[code], status=status)
    save(stops[code] if status == 'error' else 'Huấn luyện lại trên toàn bộ dữ liệu')
